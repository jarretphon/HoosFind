"""Small explicit SQL adapter. SQL uses ? parameters, never interpolation."""

import sqlite3
from contextlib import contextmanager
from urllib.parse import parse_qs, unquote, urlsplit

import click
import mysql.connector
from flask import current_app, g
from flask.cli import with_appcontext


class DatabaseUnavailable(Exception):
    pass


ERRORS = (sqlite3.Error, mysql.connector.Error)
INTEGRITY_ERRORS = (sqlite3.IntegrityError, mysql.connector.IntegrityError)


def get_db():
    if "db" not in g:
        try:
            if current_app.config["DATABASE_MODE"] == "demo":
                conn = sqlite3.connect(
                    current_app.config["DEMO_DATABASE"],
                    timeout=15,
                    isolation_level=None,
                )
                conn.row_factory = sqlite3.Row
                conn.execute("PRAGMA foreign_keys = ON")
            else:
                url = urlsplit(current_app.config["DATABASE_URL"])
                if url.scheme != "mysql" or not url.hostname or not url.path.strip("/"):
                    raise DatabaseUnavailable(
                        "Set DATABASE_URL to a mysql:// connection URL."
                    )
                options = {
                    "host": url.hostname,
                    "port": url.port or 3306,
                    "user": unquote(url.username or ""),
                    "password": unquote(url.password or ""),
                    "database": unquote(url.path.lstrip("/")),
                    "autocommit": True,
                    "connection_timeout": 5,
                    "charset": "utf8mb4",
                }
                ca = parse_qs(url.query).get("ssl_ca", [None])[0]
                if ca:
                    options.update(
                        ssl_ca=ca, ssl_verify_cert=True, ssl_verify_identity=True
                    )
                conn = mysql.connector.connect(**options)
            g.db = conn
        except (ValueError, *ERRORS) as exc:
            raise DatabaseUnavailable("Database connection unavailable.") from exc
    return g.db


def run(sql, params=(), fetch=None):
    conn = get_db()
    if current_app.config["DATABASE_MODE"] == "demo":
        cursor = conn.execute(sql, params)
    else:
        cursor = conn.cursor(dictionary=True, buffered=True)
        cursor.execute(sql.replace("?", "%s"), tuple(params))
    try:
        if fetch == "one":
            row = cursor.fetchone()
            return dict(row) if row is not None else None
        if fetch == "all":
            return [dict(row) for row in cursor.fetchall()]
        return cursor.lastrowid, cursor.rowcount
    finally:
        cursor.close()


def one(sql, params=()):
    return run(sql, params, "one")


def all_rows(sql, params=()):
    return run(sql, params, "all")


@contextmanager
def transaction():
    conn = get_db()
    if current_app.config["DATABASE_MODE"] == "demo":
        conn.execute("BEGIN IMMEDIATE")
    else:
        conn.start_transaction()
    try:
        yield
        conn.commit()
    except Exception:
        conn.rollback()
        raise


def lock_report(item_id):
    suffix = " FOR UPDATE" if current_app.config["DATABASE_MODE"] == "mysql" else ""
    return one("SELECT * FROM item_report WHERE itemID = ?" + suffix, (item_id,))


def close_db(_error=None):
    conn = g.pop("db", None)
    if conn is not None:
        conn.close()


def tables():
    if current_app.config["DATABASE_MODE"] == "demo":
        return all_rows(
            "SELECT name FROM sqlite_master WHERE type='table' AND name NOT LIKE 'sqlite_%'"
        )
    return all_rows("SHOW TABLES")


def execute_script(path):
    """Support mysql client DELIMITER statements without sending them to the server."""
    delimiter = ";"
    pending = ""
    for line in path.read_text().splitlines():
        if line.strip().startswith("--") or not line.strip():
            continue
        if line.strip().upper().startswith("DELIMITER "):
            delimiter = line.strip().split()[1]
            continue
        pending += line + "\n"
        if pending.rstrip().endswith(delimiter):
            run(pending.rstrip()[: -len(delimiter)])
            pending = ""
    if pending.strip():
        raise RuntimeError("Incomplete SQL script")


def initialize():
    if tables():
        raise click.ClickException("Database is not empty; initialization refused.")
    filename = (
        "schema.sqlite.sql"
        if current_app.config["DATABASE_MODE"] == "demo"
        else "schema.sql"
    )
    from pathlib import Path

    execute_script(Path(current_app.root_path).parent / "database" / filename)


@click.command("init-db")
@with_appcontext
def init_command():
    """Create tables in an empty database. Never resets existing tables."""
    try:
        initialize()
    except (DatabaseUnavailable, *ERRORS) as exc:
        raise click.ClickException(
            "Cannot initialize database. Check connection settings and server permissions."
        ) from exc
    click.echo("Database initialized. Run flask --app app seed-db next.")


@click.command("seed-db")
@with_appcontext
def seed_command():
    """Add synthetic records to an initialized, empty database."""
    from .seed import seed

    try:
        seed()
    except (DatabaseUnavailable, *ERRORS) as exc:
        raise click.ClickException(
            "Cannot seed database. Initialize it and check connection settings."
        ) from exc
    click.echo("Demo records seeded. Sign in: alex@virginia.edu / HoosFind2026!")


@click.command("reset-demo")
@click.confirmation_option(prompt="Reset all demo records and uploaded demo photos?")
@with_appcontext
def reset_demo_command():
    """Reset only the configured local SQLite demo database."""
    import shutil
    from pathlib import Path

    if current_app.config["DATABASE_MODE"] != "demo":
        raise click.ClickException(
            "reset-demo is only available in demo mode; MySQL was not touched."
        )
    upload = Path(current_app.config["UPLOAD_FOLDER"])
    # Only this mode's managed upload directory is eligible for removal.
    if upload.name != "demo" or upload.parent.name != "uploads":
        raise click.ClickException("Unexpected demo upload directory; reset refused.")
    close_db()
    Path(current_app.config["DEMO_DATABASE"]).unlink(missing_ok=True)
    if upload.exists():
        shutil.rmtree(upload)
    upload.mkdir(parents=True, exist_ok=True)
    initialize()
    from .seed import seed

    seed()
    click.echo("Demo reset. Sample accounts restored.")


def init_app(app):
    app.teardown_appcontext(close_db)
    for command in (init_command, seed_command, reset_demo_command):
        app.cli.add_command(command)
