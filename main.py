"""Starts the app: python main.py, then open http://127.0.0.1:8000"""

from pathlib import Path

import uvicorn
from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles

import database
from routes import admin, clock, photos, rental

FOLDER = Path(__file__).parent


def create_app(database_path=FOLDER / "bookloop.db", uploads_path=FOLDER / "uploads"):
    uploads_path.mkdir(exist_ok=True)
    database.prepare(database_path)
    app = FastAPI(title="BookLoop")
    app.state.database_path = database_path
    app.state.uploads_path = uploads_path
    app.mount("/static", StaticFiles(directory=FOLDER / "static"), name="static")
    app.include_router(rental.router)
    app.include_router(admin.router)
    app.include_router(photos.router)
    app.include_router(clock.router)
    return app


if __name__ == "__main__":
    app = create_app()
    clock.start_over(app)  # each time the site starts, the demo begins again
    uvicorn.run(app, host="127.0.0.1", port=8000)
