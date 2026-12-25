"""Saves photos and opens them. A photo has no public link: every request is checked here."""

from uuid import uuid4

from fastapi import APIRouter, HTTPException, Request
from fastapi.responses import FileResponse

import database
from rules.photos import MAX_BYTES, MAX_PHOTOS, can_see_photos, check_photos, photo_type

router = APIRouter()


def read_photos(files):
    """Get the content of the chosen files. It stops just above the limits, so big files are not read."""
    chosen = [file for file in files if file.filename]
    return [file.file.read(MAX_BYTES + 1) for file in chosen[: MAX_PHOTOS + 1]]


def save_photos(request, db, rental, user_id, place, files, now):
    """Check all the photos first, then save them with new random names."""
    photos = read_photos(files)
    check_photos(photos)
    for content in photos:
        file_name = f"{uuid4().hex}.{photo_type(content)}"
        (request.app.state.uploads_path / file_name).write_bytes(content)
        database.add_photo(db, rental.id, user_id, place, file_name, now)


@router.get("/photos/{photo_id}")
def open_photo(request: Request, photo_id: int, user: int = 0):
    with database.open_database(request.app.state.database_path) as db:
        photo = database.get_photo(db, photo_id)
        person = database.get_user(db, user)
        if photo and person:
            rental = database.get_rental(db, photo["rental_id"])
            owner_id = database.get_book(db, rental.book_id)["owner_id"]
            if can_see_photos(rental, owner_id, person):
                return FileResponse(request.app.state.uploads_path / photo["file_name"])
    raise HTTPException(404)
