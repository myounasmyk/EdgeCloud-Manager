"""Upload checks for farmer photos and CSV files."""

from __future__ import annotations

import io

from PIL import Image, UnidentifiedImageError

MAX_IMAGE_BYTES = 12 * 1024 * 1024
MAX_CSV_BYTES = 2 * 1024 * 1024
MAX_IMAGE_PIXELS = 40_000_000
ALLOWED_IMAGE_FORMATS = {"JPEG", "PNG", "WEBP"}


def validate_image(content: bytes) -> None:
    if not content:
        raise ValueError("The photo file is empty.")
    if len(content) > MAX_IMAGE_BYTES:
        raise ValueError("The photo is larger than 12 MB. Choose a smaller photo.")
    try:
        with Image.open(io.BytesIO(content)) as image:
            image.verify()
        with Image.open(io.BytesIO(content)) as image:
            if image.format not in ALLOWED_IMAGE_FORMATS:
                raise ValueError("Use a JPEG, PNG or WebP photo. iPhone HEIC photos should be saved as JPEG first.")
            width, height = image.size
            if width * height > MAX_IMAGE_PIXELS:
                raise ValueError("The photo is too large to process. Choose a smaller photo.")
    except UnidentifiedImageError as exc:
        raise ValueError("That file is not a photo the app can read.") from exc


def validate_csv_bytes(content: bytes) -> None:
    if not content:
        raise ValueError("The CSV file is empty.")
    if len(content) > MAX_CSV_BYTES:
        raise ValueError("The CSV is larger than 2 MB.")
