from pathlib import Path
from uuid import uuid4

from flask import current_app, url_for
from PIL import Image, UnidentifiedImageError

FORMATS = {"JPEG": ".jpg", "PNG": ".png", "WEBP": ".webp"}
MAX_PHOTOS = 4


def save_photos(files, saved_urls):
    for file in files:
        size = file.stream.seek(0, 2)
        file.stream.seek(0)
        if size > 5 * 1024 * 1024:
            raise ValueError("Each photo must be 5 MB or less.")
        try:
            with Image.open(file.stream) as image:
                extension = FORMATS.get(image.format)
                if extension is None or image.width * image.height > 24_000_000:
                    raise ValueError("Use a JPEG, PNG, or WebP photo up to 24 megapixels.")
                image.verify()
        except (UnidentifiedImageError, Image.DecompressionBombError, OSError, SyntaxError) as exc:
            raise ValueError("A photo could not be read. Use a valid JPEG, PNG, or WebP.") from exc

        file.stream.seek(0)
        filename = uuid4().hex + extension
        saved_urls.append(url_for("uploaded_photo", filename=filename))
        file.save(Path(current_app.config["UPLOAD_FOLDER"]) / filename)


def remove_photos(urls):
    folder = Path(current_app.config["UPLOAD_FOLDER"])
    for url in urls:
        if url.startswith("/uploads/"):
            try:
                (folder / Path(url).name).unlink(missing_ok=True)
            except OSError:
                current_app.logger.warning("Could not remove item photo %s", url, exc_info=True)
