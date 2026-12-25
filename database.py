"""Reads and saves the data in SQLite. All the data is invented."""

import sqlite3
from contextlib import contextmanager
from dataclasses import fields
from datetime import date, datetime

from rules.rental import Rental
from rules.review import Complaint, Request, Review

VERSION = 3  # change it when TABLES changes: the app then makes the demo data again
DEMO_START = datetime(2027, 1, 3, 9, 0)

TABLES = """
CREATE TABLE user (id INTEGER PRIMARY KEY, name TEXT, role TEXT);
CREATE TABLE book (id INTEGER PRIMARY KEY, title TEXT, owner_id INTEGER REFERENCES user(id));
CREATE TABLE rental (
    id INTEGER PRIMARY KEY,
    book_id INTEGER REFERENCES book(id),
    borrower_id INTEGER REFERENCES user(id),
    days INTEGER, book_value INTEGER, fee INTEGER, deposit INTEGER,
    description TEXT, description_status TEXT, end_date TEXT,
    rental_status TEXT, review_reason TEXT, fee_status TEXT, deposit_status TEXT,
    returned_to_borrower INTEGER, paid_to_owner INTEGER,
    paid_time TEXT, owner_pickup_time TEXT, borrower_pickup_time TEXT, no_book_time TEXT,
    start_time TEXT, fee_paid_time TEXT, report_time TEXT, return_confirmed_time TEXT,
    review_time TEXT, closed_time TEXT, cancelled_time TEXT
);
CREATE TABLE description (
    id INTEGER PRIMARY KEY,
    rental_id INTEGER REFERENCES rental(id),
    user_id INTEGER REFERENCES user(id),
    kind TEXT, text TEXT, time TEXT
);
CREATE TABLE complaint (
    id INTEGER PRIMARY KEY,
    rental_id INTEGER REFERENCES rental(id),
    role TEXT, kind TEXT, text TEXT, time TEXT, result TEXT
);
CREATE TABLE review (
    id INTEGER PRIMARY KEY,
    rental_id INTEGER REFERENCES rental(id),
    reason TEXT, start_time TEXT, decision TEXT, decision_reason TEXT,
    description_decision TEXT, description_reason TEXT, closed_time TEXT
);
CREATE TABLE request (
    id INTEGER PRIMARY KEY,
    review_id INTEGER REFERENCES review(id),
    role TEXT, asked_by TEXT, question TEXT, time TEXT, answer TEXT, answer_time TEXT
);
CREATE TABLE photo (
    id INTEGER PRIMARY KEY,
    rental_id INTEGER REFERENCES rental(id),
    user_id INTEGER REFERENCES user(id),
    place TEXT, file_name TEXT, time TEXT
);
CREATE TABLE demo_clock (now TEXT);
"""

TABLE_NAMES = ("demo_clock", "photo", "complaint", "request", "review", "description", "rental", "book", "user")
RENTAL_FIELDS = [field.name for field in fields(Rental)]


@contextmanager
def open_database(path):
    """Everything inside one `with` block is saved together, or not at all."""
    db = sqlite3.connect(path)
    db.row_factory = sqlite3.Row
    try:
        with db:
            yield db
    finally:
        db.close()


def prepare(path):
    """Create the tables and the ready-made data, the first time or after TABLES changed."""
    with open_database(path) as db:
        if db.execute("PRAGMA user_version").fetchone()[0] != VERSION:
            for table in TABLE_NAMES:
                db.execute(f"DROP TABLE IF EXISTS {table}")
            db.executescript(TABLES)
            add_demo_data(db)
            db.execute(f"PRAGMA user_version = {VERSION}")


def add_demo_data(db):
    db.execute(
        "INSERT INTO user VALUES (1, 'Lina', 'owner'), (2, 'Omar', 'borrower'), (3, 'Sami', 'admin'), (4, 'Rana', 'borrower')"
    )
    db.execute("INSERT INTO book VALUES (1, 'Introduction to Statistics', 1)")
    save_rental(db, Rental(id=1, book_id=1, borrower_id=2))
    db.execute("INSERT INTO demo_clock VALUES (?)", (DEMO_START.isoformat(),))


def reset(db):
    for table in TABLE_NAMES:
        db.execute(f"DELETE FROM {table}")
    add_demo_data(db)


def get_users(db):
    """The three users of the demo, for the top bar."""
    return db.execute("SELECT * FROM user WHERE id <= 3 ORDER BY id").fetchall()


def get_user(db, user_id):
    return db.execute("SELECT * FROM user WHERE id = ?", (user_id,)).fetchone()


def get_book(db, book_id):
    return db.execute("SELECT * FROM book WHERE id = ?", (book_id,)).fetchone()


def get_rental(db, rental_id=1):
    row = db.execute("SELECT * FROM rental WHERE id = ?", (rental_id,)).fetchone()
    if row is None:
        return None
    values = dict(row)
    for name, value in values.items():
        if value and name.endswith("_time"):
            values[name] = datetime.fromisoformat(value)
    if values["end_date"]:
        values["end_date"] = date.fromisoformat(values["end_date"])
    return Rental(**values)


def save_rental(db, rental):
    values = []
    for name in RENTAL_FIELDS:
        value = getattr(rental, name)
        values.append(value.isoformat() if isinstance(value, date) else value)
    marks = ", ".join("?" for _ in RENTAL_FIELDS)
    db.execute(f"INSERT OR REPLACE INTO rental ({', '.join(RENTAL_FIELDS)}) VALUES ({marks})", values)


def add_description(db, rental_id, user_id, kind, text, now):
    """`kind` is original, correction or note. A row is never changed or deleted."""
    db.execute(
        "INSERT INTO description (rental_id, user_id, kind, text, time) VALUES (?, ?, ?, ?, ?)",
        (rental_id, user_id, kind, text, now.isoformat()),
    )


def save_item(db, table, item):
    """Save a Complaint, Review or Request. A new one gets its id here."""
    names = [field.name for field in fields(item)]
    values = [getattr(item, name) for name in names]
    values = [value.isoformat() if isinstance(value, datetime) else value for value in values]
    marks = ", ".join("?" for _ in names)
    row = db.execute(f"INSERT OR REPLACE INTO {table} ({', '.join(names)}) VALUES ({marks})", values)
    item.id = row.lastrowid


def get_items(db, table, kind, column, value):
    """Read rows as Complaint, Review or Request objects, oldest first."""
    items = []
    for row in db.execute(f"SELECT * FROM {table} WHERE {column} = ? ORDER BY id", (value,)):
        values = dict(row)
        for name in values:
            if values[name] and name.endswith("time"):
                values[name] = datetime.fromisoformat(values[name])
        items.append(kind(**values))
    return items


def get_complaints(db, rental_id):
    return get_items(db, "complaint", Complaint, "rental_id", rental_id)


def get_reviews(db, rental_id):
    return get_items(db, "review", Review, "rental_id", rental_id)


def get_requests(db, review_id):
    return get_items(db, "request", Request, "review_id", review_id)


def get_rentals_in_review(db):
    rows = db.execute("SELECT id FROM rental WHERE rental_status = 'in review' ORDER BY review_time")
    return [get_rental(db, row["id"]) for row in rows.fetchall()]


def get_last_reviewed(db):
    """The id of the rental with the newest review, or None."""
    row = db.execute("SELECT rental_id FROM review ORDER BY id DESC LIMIT 1").fetchone()
    return row["rental_id"] if row else None


def add_photo(db, rental_id, user_id, place, file_name, now):
    """`place` is pickup, return report, complaint or answer."""
    db.execute(
        "INSERT INTO photo (rental_id, user_id, place, file_name, time) VALUES (?, ?, ?, ?, ?)",
        (rental_id, user_id, place, file_name, now.isoformat()),
    )


def get_photo(db, photo_id):
    return db.execute("SELECT * FROM photo WHERE id = ?", (photo_id,)).fetchone()


def get_rows(db, table, rental_id):
    """All the rows of one rental from description or photo, oldest first."""
    rows = db.execute(f"SELECT * FROM {table} WHERE rental_id = ? ORDER BY id", (rental_id,))
    return [dict(row) | {"time": datetime.fromisoformat(row["time"])} for row in rows]


def get_time(db):
    return datetime.fromisoformat(db.execute("SELECT now FROM demo_clock").fetchone()["now"])


def set_time(db, now):
    db.execute("UPDATE demo_clock SET now = ?", (now.isoformat(),))
