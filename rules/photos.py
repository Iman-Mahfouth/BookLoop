"""The rules for photos (R20 in spec 001, R27 in spec 002). This file never touches the database or the disk."""

import warnings
from io import BytesIO

from PIL import Image

from rules.rental import RuleError

MAX_PHOTOS = 3
MAX_BYTES = 5 * 1024 * 1024
MAX_PIXELS = 50_000_000
FORMATS = {"JPEG": "jpg", "PNG": "png"}


def photo_type(content):
    """Really open the image, because a file can only look like a photo. Returns jpg, png or None."""
    try:
        with warnings.catch_warnings():
            warnings.simplefilter("ignore")
            image = Image.open(BytesIO(content), formats=tuple(FORMATS))
            if image.width * image.height > MAX_PIXELS:  # known before the pixels are read
                return None
            image.load()
            return FORMATS[image.format]
    except Exception:  # Pillow has many errors for a broken file, and each one means: not a photo that opens
        return None


def check_photos(photos):
    """`photos` is a list with the content of each file. Returns their types. An empty list is fine."""
    if len(photos) > MAX_PHOTOS or any(len(content) > MAX_BYTES for content in photos):
        raise RuleError("M24", "photos")
    types = [photo_type(content) for content in photos]
    if None in types:
        raise RuleError("M24", "photos")
    return types


def can_see_photo(photo, user, owner_id, borrower_id, has_review, shared):
    """`shared` has the photos that the admin shared, each one with the side that was asked."""
    if user["role"] == "admin":
        return has_review
    if user["id"] not in (owner_id, borrower_id):
        return False
    if photo["place"] in ("pickup", "return report") or photo["user_id"] == user["id"]:
        return True
    role = "owner" if user["id"] == owner_id else "borrower"
    return any((item["photo_id"], item["role"]) == (photo["id"], role) for item in shared)
