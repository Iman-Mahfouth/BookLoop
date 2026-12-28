"""Saves photos and opens them. A photo has no public link: every request is checked here."""

from uuid import uuid4

from fastapi import APIRouter, HTTPException, Request
from fastapi.responses import FileResponse

import database
from rules.photos import MAX_BYTES, MAX_PHOTOS, can_see_photo, check_photos

router = APIRouter()


def read_photos(files):
    """Get the content of the chosen files. It stops just above the limits, so big files are not read."""
    chosen = [file for file in files if file.filename]
    return [file.file.read(MAX_BYTES + 1) for file in chosen[: MAX_PHOTOS + 1]]


def save_photos(request, db, rental, user_id, place, files, now, **link):
    """Check all the photos first, then save them with new random names. `link` is complaint_id or request_id."""
    photos = read_photos(files)
    for content, kind in zip(photos, check_photos(photos)):
        file_name = f"{uuid4().hex}.{kind}"
        (request.app.state.uploads_path / file_name).write_bytes(content)
        database.add_photo(db, rental.id, user_id, place, file_name, now, **link)


def visible_photos(db, rental, user):
    """The photos of this rental that this user can see (R27)."""
    owner_id = database.get_book(db, rental.book_id)["owner_id"]
    has_review = bool(database.get_reviews(db, rental.id))
    shared = database.get_shared_photos(db, rental.id)
    return [
        photo
        for photo in database.get_rows(db, "photo", rental.id)
        if can_see_photo(photo, user, owner_id, rental.borrower_id, has_review, shared)
    ]


@router.get("/photos/{photo_id}")
def open_photo(request: Request, photo_id: int, user: int = 0):
    with database.open_database(request.app.state.database_path) as db:
        photo = database.get_photo(db, photo_id)
        person = database.get_user(db, user)
        if photo and person:
            rental = database.get_rental(db, photo["rental_id"])
            if any(item["id"] == photo_id for item in visible_photos(db, rental, person)):
                return FileResponse(request.app.state.uploads_path / photo["file_name"])
    raise HTTPException(404)
