"""The admin's page: the list of open reviews, the evidence and the decision."""

from typing import Literal

from fastapi import APIRouter, Form, HTTPException, Request
from fastapi.responses import RedirectResponse

import database
from routes.rental import ADMIN_ID, get_top_bar, load, load_case, page_data, save, templates
from rules import rental as rules
from rules import review

router = APIRouter(prefix="/admin")


def list_reviews(db):
    """R19: every open review with its reason, evidence and deposit status."""
    items = []
    for rental in database.get_rentals_in_review(db):
        case = load_case(db, rental)
        items.append(
            {
                "rental": rental,
                "case": case,
                "book": database.get_book(db, rental.book_id),
                "answers": [request for request in case.requests if request.answer],
                "photos": database.get_rows(db, "photo", rental.id),
            }
        )
    return items


def show_page(request, db, rental_id=None, error=None, typed=None):
    """The list, and under it one rental: the one that the admin opened, the first open review, or the last closed one."""
    load(db)  # a review can be due now
    admin = database.get_user(db, ADMIN_ID)
    open_reviews = list_reviews(db)
    if rental_id is None:
        rental_id = open_reviews[0]["rental"].id if open_reviews else database.get_last_reviewed(db)
    data = get_top_bar(db, admin) | {"open_reviews": open_reviews, "color": "grey"}
    rental = database.get_rental(db, rental_id) if rental_id else None
    if rental and rental.review_time:
        now = database.get_time(db)
        data |= page_data(db, rental, now, admin, error, typed)
        data["can_ask"] = [role for role in ("owner", "borrower") if review.can_ask(data["case"], role, now)]
        data["to_hear"] = review.sides_to_hear(data["case"], now) if data["case"].review else []
        data["close_from"] = review.close_time(rental, data["case"])
    return templates.TemplateResponse(request, "admin.html", data, status_code=400 if error else 200)


def do_admin_action(request, rental_id, user_id, action, typed=None):
    path = request.app.state.database_path
    try:
        with database.open_database(path) as db:
            if database.get_rental(db, rental_id) is None:
                raise HTTPException(404)
            rental, now = load(db, rental_id)
            if user_id == ADMIN_ID:
                action(db, rental, load_case(db, rental), now)
                save(db, rental)
    except rules.RuleError as refused:
        with database.open_database(path) as db:
            return show_page(request, db, rental_id, refused, typed)
    except rules.WrongStep:
        pass  # for example a second click: show the page as it is now
    return RedirectResponse(f"/admin?rental={rental_id}", status_code=303)


@router.get("")
def home(request: Request, rental: int | None = None):
    with database.open_database(request.app.state.database_path) as db:
        return show_page(request, db, rental)


@router.post("/{rental_id}/ask")
def ask(
    request: Request,
    rental_id: int,
    user: int = Form(),
    who: Literal["owner", "borrower", "both"] = Form(),
    question: str = Form(""),
):
    def action(db, rental, case, now):
        for role in ("owner", "borrower") if who == "both" else (who,):
            database.save_item(db, "request", review.ask(case, role, question, now))

    return do_admin_action(request, rental_id, user, action)


@router.post("/{rental_id}/decide")
def decide(
    request: Request,
    rental_id: int,
    user: int = Form(),
    reason: str = Form(""),
    owner_complaint: str = Form(""),
    borrower_complaint: str = Form(""),
    compensation: str = Form(""),
    owner_amount: str = Form(""),
    pickup: str = Form(""),
    description: str = Form(""),
    description_reason: str = Form(""),
):
    decision = review.Decision(
        reason, owner_complaint, borrower_complaint, compensation, owner_amount, pickup, description, description_reason
    )

    def action(db, rental, case, now):
        review.close_review(rental, case, decision, now)
        database.save_item(db, "review", case.review)
        for complaint in case.complaints:
            database.save_item(db, "complaint", complaint)

    return do_admin_action(request, rental_id, user, action, vars(decision))
