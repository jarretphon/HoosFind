"""Transactional report persistence and managed upload cleanup."""

import tempfile
import uuid
import warnings
from datetime import date
from pathlib import Path

from flask import abort, current_app
from PIL import Image, ImageOps, UnidentifiedImageError

from ..db import transaction
from ..security import text_field
from . import queries


def get_report(item_id, owner_id=None):
    """Shared report lookup used by report and claim routes."""
    report = queries.get(item_id)
    if report is None:
        abort(404, "This report no longer exists.")
    if owner_id is not None and report["userID"] != owner_id:
        abort(403, "Only the report creator can perform this action.")
    return report


def validate(form):
    values = {
        "title": text_field(form, "title", "Title", 150),
        "description": text_field(form, "description", "Description", 15000),
    }
    try:
        found_date = date.fromisoformat(form.get("reportDate", ""))
    except ValueError:
        raise ValueError("Choose a valid date found.") from None
    if found_date > date.today():
        raise ValueError("Date found cannot be in the future.")
    values["reportDate"] = found_date.isoformat()
    try:
        values["locationID"] = int(form.get("locationID", ""))
        values["categoryIDs"] = sorted(set(int(v) for v in form.getlist("categoryIDs")))
    except (ValueError, TypeError):
        raise ValueError("Select a location and at least one category.") from None
    if not values["categoryIDs"] or not queries.location_exists(values["locationID"]):
        raise ValueError("Select a location and at least one category.")
    if len(values["categoryIDs"]) > 100:
        raise ValueError("Too many categories selected.")
    if len(queries.existing_categories(values["categoryIDs"])) != len(values["categoryIDs"]):
        raise ValueError("One of the selected categories does not exist.")
    if queries.location_subtype_count(values["locationID"]) != 1:
        raise ValueError(
            "This location is not configured correctly; select another location."
        )
    return values


def prepare_uploads(files, staging):
    prepared = []
    files = [f for f in files if f.filename]
    if len(files) > 5:
        raise ValueError("A report can contain at most five images.")
    for uploaded in files:
        data = uploaded.stream.read(5 * 1024 * 1024 + 1)
        if len(data) > 5 * 1024 * 1024:
            raise ValueError("Each image must be 5 MB or smaller.")
        import io

        try:
            with warnings.catch_warnings():
                warnings.simplefilter("error", Image.DecompressionBombWarning)
                with Image.open(io.BytesIO(data)) as image:
                    if (
                        image.format not in {"JPEG", "PNG", "WEBP"}
                        or image.width * image.height > 25_000_000
                    ):
                        raise ValueError(
                            "Use JPEG, PNG, or WebP images up to 25 megapixels."
                        )
                    image.verify()
                with Image.open(io.BytesIO(data)) as image:
                    clean = ImageOps.exif_transpose(image).convert("RGB")
                    clean.thumbnail((2400, 2400))
                    filename = uuid.uuid4().hex + ".jpg"
                    clean.save(Path(staging) / filename, "JPEG", quality=88)
                    prepared.append(filename)
        except (
            UnidentifiedImageError,
            OSError,
            Image.DecompressionBombError,
            Image.DecompressionBombWarning,
        ):
            raise ValueError(
                "One of the files is not a valid JPEG, PNG, or WebP image."
            ) from None
    return prepared


def remove_files(urls):
    root = Path(current_app.config["UPLOAD_FOLDER"])
    for url in urls:
        if not url.startswith("/uploads/"):
            continue  # Committed sample illustrations are shared and never removed.
        filename = url.removeprefix("/uploads/")
        if Path(filename).name != filename:
            continue
        try:
            (root / filename).unlink(missing_ok=True)
        except OSError:
            current_app.logger.warning("Upload cleanup pending for %s", filename)


def save(values, files, user_id, item_id=None):
    moved = []
    with tempfile.TemporaryDirectory(
        prefix=".staging-", dir=current_app.config["UPLOAD_FOLDER"]
    ) as staging:
        prepared = prepare_uploads(files, staging)
        try:
            with transaction():
                if item_id is not None:
                    report = queries.lock_report(item_id)
                    if not report:
                        abort(404)
                    if report["userID"] != user_id:
                        abort(403)
                    count = queries.image_count(item_id)
                    if count + len(prepared) > 5:
                        raise ValueError(
                            "A report can contain at most five images; remove an existing image first."
                        )
                    queries.update(item_id, user_id, values)
                else:
                    item_id = queries.create(values, user_id)
                queries.replace_categories(item_id, values["categoryIDs"])
                for filename in prepared:
                    target = Path(current_app.config["UPLOAD_FOLDER"]) / filename
                    Path(staging, filename).replace(target)
                    moved.append("/uploads/" + filename)
                    queries.add_image(item_id, "/uploads/" + filename)
        except Exception:
            remove_files(moved)
            raise
    return item_id


def delete_report(item_id, user_id):
    with transaction():
        report = queries.lock_report(item_id)
        if not report:
            abort(404)
        if report["userID"] != user_id:
            abort(403)
        images = queries.images_for_report(item_id)
        queries.delete_report(item_id, user_id)
    remove_files([i["imageURL"] for i in images])


def delete_image(item_id, image_id, user_id):
    with transaction():
        report = queries.lock_report(item_id)
        if not report:
            abort(404)
        if report["userID"] != user_id:
            abort(403)
        image = queries.get_image(item_id, image_id)
        if not image:
            abort(404)
        queries.delete_image(item_id, image_id)
    remove_files([image["imageURL"]])
