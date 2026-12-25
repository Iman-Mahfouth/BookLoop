"""The demo clock. It is only for the demo and the tests.

The rules do not know about it: they only get the time as a value.
"""

from datetime import timedelta

from fastapi import APIRouter, Form, Request
from fastapi.responses import RedirectResponse

import database

router = APIRouter(prefix="/clock")

STEPS = {"hour": timedelta(hours=1), "day": timedelta(days=1)}


@router.post("/move")
def move(request: Request, step: str = Form(""), user: int = Form(1)):
    with database.open_database(request.app.state.database_path) as db:
        if step in STEPS:
            database.set_time(db, database.get_time(db) + STEPS[step])
    return RedirectResponse(f"/?user={user}", status_code=303)


def start_over(app):
    """A new rental, no photos, and the clock at its start."""
    with database.open_database(app.state.database_path) as db:
        database.reset(db)
    for photo in app.state.uploads_path.iterdir():
        photo.unlink()


@router.post("/reset")
def reset(request: Request, user: int = Form(1)):
    start_over(request.app)
    return RedirectResponse(f"/?user={user}", status_code=303)
