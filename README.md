# HoosFind

A campus platform for **found items and ownership claims**, built with Flask,
Jinja, explicit SQL, and the project's navy/orange UI designs.

Finders post reports. Potential owners submit identifying details, and report
creators accept or reject claims. A report is **Matched** if it has an accepted
claim, otherwise **Open**. There is no separate report status, lost-report type,
or physical handoff tracking.

## Start the local demo

Run these commands from this repository directory (`HoosFind/`):

```sh
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
.venv/bin/python -m flask --app app init-db
.venv/bin/python -m flask --app app seed-db
.venv/bin/python -m flask --app app run --port 5001
```

Open [http://127.0.0.1:5001](http://127.0.0.1:5001).
The demo database has already been initialized and seeded in the implementation
workspace. There, just run the last command. On a fresh clone, run all commands.
`init-db` refuses an existing schema and `seed-db` refuses existing records.

Demo mode is the default and needs no database server or credentials. It stores
records in `instance/hoosfind-demo.sqlite`, uploads in `instance/uploads/demo/`,
and a generated session secret in `instance/.demo-secret`. These are ignored
by Git. Changes and sessions survive application restarts.

The sample dataset has 10 accounts, 25 reports, five categories, five locations
(two buildings and three outdoor areas), multiple categories/photos, and claims
in each status. Sample images are local category illustrations, not photographs
of the specific reported items. Upload your own photos to try the gallery.

## Demo accounts and walkthrough

All seeded accounts use password **`HoosFind2026!`**.

| Email | Useful scenario |
| --- | --- |
| `alex@virginia.edu` | Creator of report #1 (Black laptop), with competing claims to review |
| `maya@virginia.edu` | Pending ownership claim on Alex's laptop |
| `jordan@virginia.edu` | Second pending claim on the same laptop |
| `casey@virginia.edu` | Empty dashboard; create a report or submit a new claim |

Other sample accounts are `priya`, `daniel`, `emma`, `noah`, `sam`, and `riley`,
each at `@virginia.edu`, using the same password.

1. Browse without logging in; combine keyword, category, location, date, and
   status filters. Sort by date and page through results.
2. Log in as Maya and view **Submitted claims**. Log out, then log in as Alex.
3. Open report #1 and select **Review claims**. Accept Maya's claim: it becomes
   Accepted, Jordan's pending claim becomes Rejected, and the report is Matched.
4. Switch back to Maya or Jordan and check the decision on their dashboards.
5. As Casey, create a report with multiple categories/photos, edit it, remove a
   photo, and delete the report using its confirmation page.
6. As any user, edit name/phone numbers under **Profile**. Submit a pending claim
   on an Open report, then withdraw it from **Submitted claims**.

To restore the sample records and remove uploaded demo photos:

```sh
.venv/bin/python -m flask --app app reset-demo
```

This command asks for confirmation and refuses to run in MySQL mode. Stop the
local server before resetting. Reset does not touch MySQL data, shared sample
illustrations, or MySQL uploads.

## Implemented behavior

- UVA-only registration (`@virginia.edu`), unique normalized emails, hashed
  passwords, login, POST logout, and private name/multiple-phone editing.
- Public report list and details; creator-only create/edit/delete and image
  removal. Every report has one existing location and at least one category.
- Up to five JPEG/PNG/WebP uploads per report, at most 5 MB each and 25 megapixels;
  30 MB request limit. Images are verified, resized to fit 2400×2400, and saved
  as generated JPEG filenames. New files are removed if persistence fails;
  obsolete files are removed after commit. Cleanup failures log filenames for
  manual retry; filesystem cleanup and database commit cannot be one transaction.
- Literal title/description search; combined category/location/date/status
  filters; 12 reports per page with deterministic newest/oldest ordering.
- Private claim messages: only the claimant and report creator can read them.
  No self-claims, duplicate claims, or claims on Matched reports. Only report
  creators can decide pending claims. Acceptance rejects other pending claims
  atomically. Decisions are final. Claimants may withdraw pending claims and
  submit again; rejected/accepted claims cannot be withdrawn or resubmitted.
- Dashboard counts and tabs for reports, submitted claims, and received claims.
- CSRF protection on changes, server-side authorization, bound SQL parameters,
  safe login redirects, escaped output, and database-unavailable pages.

Email verification, password recovery, email/account deletion, contact sharing,
notifications, messaging, reference-data administration, and lost-report creation
are outside this version. Phone/email details do not appear on public listings.

## Connect MySQL later

Target **MySQL 8.4 / InnoDB**. Create a new, empty database such as `hoosfind`
using `utf8mb4`, and a database user with permissions for tables, indexes,
constraints, and creating/executing stored routines. Provisioning the server
is separate from the application. Use a separate restricted runtime user after
initialization if deploying.

Copy `.env.example` to `.env`, then fill in:

```dotenv
DATABASE_MODE=mysql
SECRET_KEY=replace-with-a-generated-private-secret
DATABASE_URL=mysql://username:password@127.0.0.1:3306/hoosfind
SESSION_COOKIE_SECURE=false
```

Generate a secret using:

```sh
.venv/bin/python -c "import secrets; print(secrets.token_hex(32))"
```

URL-encode special characters in connection credentials. For a remote server
requiring a CA certificate, append `?ssl_ca=/absolute/path/to/ca.pem`; the adapter
then verifies the certificate and server identity. Use
`SESSION_COOKIE_SECURE=true` when serving over HTTPS.

Initialize, optionally seed, and run using the same CLI commands as the demo.
MySQL seeding also creates known demo accounts, so use it only for development.
Restart the server after changing configuration. Shell environment variables
take precedence over `.env`.

The app never resets or initializes a schema during startup. If MySQL is
unavailable, it returns HTTP 503; it does not fall back to SQLite. Demo records
are not automatically migrated to MySQL. Upload directories are separated by
mode.

## Database design and code layout

The relational design follows Milestone 2: `user_account`, `user_phone`,
`category`, `location`, `building`, `outdoors`, `item_report`, `images`,
`belongsTo`, and `claim`. The agreed workflow changes the report meaning to
**found item**, without adding a report-type column.

MySQL enforces a nonempty title with `CHECK`, a unique generated accepted-item
key, and a unique user/report claim pair. `decide_claim` locks the report and
claim before changing statuses. The SQLite equivalent uses a partial unique
index and serialized write transactions. At least one category and exactly one
location subtype are application invariants; seeded reference data satisfies
both. Delete cascades follow the milestone's foreign keys.

```text
app/
  __init__.py, config.py       Factory, environment configuration, error pages
  db.py, security.py          SQL adapter, CLI, transactions, sessions, CSRF
  seed.py                     Shared transactional synthetic-data generator
  auth/                       Account/profile routes, queries, transaction services
  items/                      Reports/search routes, queries, upload services
  claims/                     Private claims, decisions, transactions
  dashboard/                  Personal summaries and tabs
  templates/                  Feature templates and shared macros
  static/                     CSS, progressive JavaScript, local illustrations
database/
  schema.sql                  MySQL tables, constraints, indexes, stored procedure
  schema.sqlite.sql           SQLite equivalent for the demo
  seed.sql                    Entry-point notes; secure seeding lives in Python
  migrations/                 Reserved for future schema evolution
instance/                     Ignored runtime databases, secrets, uploads
tests/                        Shared database and feature behavior tests
```

`/` redirects to `/items/`. Feature routes are under `/auth/`, `/items/`,
`/claims/`, and `/dashboard/`. Form submissions use POST with CSRF tokens;
successful submissions redirect. Both database modes use the same controllers,
validation, services, and templates, with database-specific SQL isolated at
connection/schema and claim-decision boundaries. There is no frontend build step.

### Where application logic belongs

| Module | Responsibility |
| --- | --- |
| `routes.py` | Read and validate request inputs; handle sessions, templates, flashes, redirects, and HTTP responses |
| `queries.py` | Own feature SQL and procedure calls; bind parameters and return database results; do not commit or decide permissions |
| `services.py` | Apply business rules and coordinate transactions, row locking, and file cleanup through query functions |
| `db.py` | Provide connections, SQL execution, transactions, and database setup commands |

For example, saving a profile calls `auth.services.update_profile`, which wraps
the name update and phone replacement query functions in one transaction. If any
phone insert fails, both the name and phone changes roll back. Shared session
lookup uses `auth.queries.by_id`, and report/claim screens reuse the same claim
lookup instead of duplicating SQL in their routes. The MySQL decision procedure
owns its own transaction; its query wrapper must not be called inside another.
Database initialization and the development seeder remain database utilities
with their own SQL, outside the application feature layers.

## Tests

```sh
.venv/bin/python -m pytest -q
```

The default suite creates isolated temporary SQLite databases; it does not alter
the working demo. Tests cover registration, sessions, permissions, phone editing,
report/image CRUD, validation, upload rollback, cascades, combined filtering,
pagination, private claims, concurrent claim acceptance, dashboard counts,
persistence, reset safety, and unavailable databases.

Run the same suite against a **dedicated empty** MySQL test database when the
server is ready:

```sh
export HOOSFIND_TEST_MYSQL_URL='mysql://test_user:password@127.0.0.1:3306/hoosfind_test_local'
.venv/bin/python -m pytest -q
unset HOOSFIND_TEST_MYSQL_URL
```

The database name must start with `hoosfind_test_`. The suite refuses a nonempty
schema, creates tables/routines, and drops the tables/routine it created after
each test. Do not run parallel test workers against the same schema. SQLite
checks application behavior; it cannot validate MySQL's stored-procedure syntax,
permissions, or locking. Those require this separate MySQL run.

Flask's development server is for local development. Deployment configuration
and public hosting are not included.
