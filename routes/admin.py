"""The admin's page: the list of open reviews, the evidence and the decision."""

from typing import Literal

from fastapi import APIRouter, Form, HTTPException, Request
from fastapi.responses import RedirectResponse

import database
from routes.rental import ADMIN_ID, format_time, get_sides, get_top_bar, load, page_data, save, templates
from rules import rental as rules
from rules import review

router = APIRouter(prefix="/admin")


def list_reviews(db):
    """R19: every open review, and every rental that only waits for the final settlement."""
    items = []
    for held_rental in database.get_open_rentals(db):
        rental, case, now = load(db, held_rental.id)  # a review can be due now
        waits = review.waits_for_settlement(rental, case, now)
        if case.review or waits:
            items.append(
                {
                    "rental": rental,
                    "book": database.get_book(db, rental.book_id),
                    "reasons": case.open_reasons,
                    "to_answer": who_has_to_answer(db, rental, case, now),
                }
            )
    return items


def who_has_to_answer(db, rental, case, now):
    """The name and the end of the time of each side that has to answer now."""
    names = dict(zip(("owner", "borrower"), (side["name"] for side in get_sides(db, rental))))
    waiting = []
    for role, name in names.items():
        question = review.open_question(case, role, now)
        if question:
            waiting.append((name, format_time(review.request_deadline(question))))
    if review.owner_has_time(rental, case, now):
        waiting.append((names["owner"], format_time(review.owner_deadline(rental, case))))
    return waiting


def decision_data(rental, case, now, names, sent_form=None):
    """What the decision forms need. Each open problem has its own form."""
    is_pickup = review.PICKUP in case.open_reasons
    has_description = review.DESCRIPTION in case.open_reasons
    solving = int(bool(case.open_complaints) or has_description)
    blocker = None if rental.start_time is None else review.settle_blocker(rental, case, now, solving)
    problems = ["pickup"] if is_pickup else [f"complaint-{item.id}" for item in case.open_complaints]
    if has_description:
        problems.append("description")
    if not solving and not is_pickup and (case.review or review.waits_for_settlement(rental, case, now)):
        problems.append("settle")
    asked = {role: review.open_question(case, role, now) for role in names}
    if any(asked.values()):
        # R9: no decision now. Only a refused form stays, so the admin does not lose the text
        problems = [form for form in problems if form == sent_form]
    forms = (["ask"] if case.review else []) + problems
    is_silent = bool(rental.report_time) and not review.owner_answered(rental, case)
    must_decide = rental.start_time is not None and review.must_decide_return(rental, case, now)
    return {
        "case": case,
        "forms": forms,
        "can_ask": [role for role in names if review.can_ask(case, role, now)],
        "asked": asked,
        "to_hear": review.sides_to_hear(case, now),
        "old_rejected": review.rejected_of_owner(case),
        "saved": review.saved_amount(case),
        "settle_blocker": blocker,
        "why_not_settle": why_not_settle(rental, case, blocker, asked, names, now),
        "must_decide_return": must_decide,
        "owner_is_silent": must_decide and is_silent,
        "can_change_silence": is_silent and review.not_back_before_report(rental, case) and review.has_new_evidence(case),
        # When nothing else is left, the decision about this problem also has to settle the deposit (R23)
        "only_settle": must_decide and len(case.open_reasons) == 1 and len(case.open_complaints) < 2,
    }


def why_not_settle(rental, case, blocker, asked, names, now):
    if blocker == "problem":
        return "Not now. Another problem is still open. Solve the problems one by one."
    if blocker == "question":
        role = "owner" if asked["owner"] else "borrower"
        until = format_time(review.request_deadline(asked[role]))
        return f"Not now. {names[role]} still has time to answer your question, until {until}."
    if blocker == "owner":
        until = format_time(review.owner_deadline(rental, case))
        return f"Not now. {names['owner']} still has time to answer the return report, until {until}."
    if blocker == "return":
        until = format_time(rules.day_end(rental, rules.LAST_DAY))
        return f"Not now. The return is not finished. {names['borrower']} can send the return report until {until}."
    return None


def show_page(request, db, rental_id=None, error=None, typed=None, sent_form=None):
    """The list, and under it one rental: the one that the admin opened, the first in the list, or the last reviewed one."""
    admin = database.get_user(db, ADMIN_ID)
    open_reviews = list_reviews(db)
    if rental_id is None:
        rental_id = open_reviews[0]["rental"].id if open_reviews else database.get_last_reviewed(db)
    data = get_top_bar(db, admin) | {"open_reviews": open_reviews, "color": "grey"}
    if rental_id and database.get_rental(db, rental_id):
        rental, case, now = load(db, rental_id)
        if case.reviews:
            data |= page_data(db, rental, case, now, admin, error, typed, sent_form)
            data |= decision_data(rental, case, now, data["names"], sent_form)
    return templates.TemplateResponse(request, "admin.html", data, status_code=400 if error else 200)


def do_admin_action(request, rental_id, user_id, action, typed, form):
    path = request.app.state.database_path
    try:
        with database.open_database(path) as db:
            if database.get_rental(db, rental_id) is None:
                raise HTTPException(404)
            rental, case, now = load(db, rental_id)
            if user_id == ADMIN_ID:
                action(db, rental, case, now)
                save(db, rental, case)
    except rules.RuleError as refused:
        with database.open_database(path) as db:
            return show_page(request, db, rental_id, refused, typed, form)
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
    share: list[int] = Form([]),
):
    def action(db, rental, case, now):
        roles = ("owner", "borrower") if who == "both" else (who,)
        requests = [review.ask(case, role, question, now) for role in roles]
        database.save_case(db, case)  # the shared photos need the ids of the requests
        photos = [photo["id"] for photo in database.get_rows(db, "photo", rental.id) if photo["id"] in share]
        for item in requests:
            for photo_id in photos:
                database.share_photo(db, item.id, photo_id)

    return do_admin_action(request, rental_id, user, action, {"who": who, "question": question, "share": share}, "ask")


@router.post("/{rental_id}/decide")
def decide(
    request: Request,
    rental_id: int,
    user: int = Form(),
    action: str = Form(""),
    complaint: str = Form(""),
    result: str = Form(""),
    amount: str = Form(""),
    same_harm: str = Form(""),
    returned: str = Form(""),
    returned_reason: str = Form(""),
    reason: str = Form(""),
    pickup: str = Form(""),
    description: str = Form(""),
    description_reason: str = Form(""),
):
    decision = review.Decision(
        action, complaint, result, amount, same_harm, returned, returned_reason, reason, pickup, description, description_reason
    )
    form = f"complaint-{complaint}" if complaint else "pickup" if pickup else "description" if description else "settle"
    return do_admin_action(
        request, rental_id, user, lambda db, rental, case, now: review.decide(rental, case, decision, now), vars(decision), form
    )
