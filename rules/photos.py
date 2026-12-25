"""The rules for photos (R20 in spec 001). This file never touches the database or the disk."""

from rules.rental import RuleError

MAX_PHOTOS = 3
MAX_BYTES = 5 * 1024 * 1024


def photo_type(content):
    """Look inside the file, because a file name can lie. Returns jpg, png or None."""
    if content.startswith(b"\xff\xd8\xff") and b"\xff\xd9" in content:
        return "jpg"
    if content.startswith(b"\x89PNG\r\n\x1a\n") and content[12:16] == b"IHDR":
        return "png"
    return None


def check_photos(photos):
    """`photos` is a list with the content of each file. An empty list is fine."""
    if len(photos) > MAX_PHOTOS:
        raise RuleError("M24", "photos")
    for content in photos:
        if len(content) > MAX_BYTES or photo_type(content) is None:
            raise RuleError("M24", "photos")


def can_see_photos(rental, owner_id, user):
    if user["id"] in (owner_id, rental.borrower_id):
        return True
    return user["role"] == "admin" and rental.review_time is not None
