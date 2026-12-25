"""The rental page. Each action: read the data, ask the rules, save, send back the page.

docs/DESIGN.md says what the page shows.
"""

from datetime import datetime, timedelta
from pathlib import Path
from typing import Literal

from fastapi import APIRouter, File, Form, Request, UploadFile
from fastapi.responses import RedirectResponse
from fastapi.templating import Jinja2Templates

import database
from routes.photos import save_photos
from rules import rental as rules
from rules import review

router = APIRouter()
templates = Jinja2Templates(directory=Path(__file__).parent.parent / "templates")

ADMIN_ID = 3  # the ready-made admin

STAGES = ("Amounts", "Payment", "Pickup", "With the borrower", "Return", "Closed")
COLORS = {
    "paid": "blue",
    "pickup confirmed by the owner": "blue",
    "with the borrower": "green",
    "return reported": "amber",
    "in review": "red",
}


def format_time(time):
    return time.strftime("%Y-%m-%d at %H:%M")


templates.env.filters["money"] = lambda shekels: f"{shekels}₪"
templates.env.filters["when"] = format_time
templates.env.globals["started"] = datetime.now().isoformat()  # app.js uses it to forget old texts


# What the page shows

def stage_of(rental):
    status = rental.rental_status
    if status == "created":
        return "Payment" if rental.deposit else "Amounts"
    if status == "in review":
        return "Pickup" if rental.review_reason == "Pickup not confirmed" else "Return"
    return {"with the borrower": "With the borrower", "return reported": "Return", "closed": "Closed"}.get(status, "Pickup")


def turns_of(rental, case, now):
    """Whose turn it is and what they do, for example {"owner": "confirm the pickup by ..."}."""
    status = rental.rental_status
    if status == "created" and not rental.deposit:
        return {"owner": "enter the amounts and the number of days"}
    if status == "created":
        return {"borrower": "pay"}
    if status == "paid":
        return {"owner": f"confirm the pickup by {format_time(rules.pickup_deadline(rental))}"}
    if status == "pickup confirmed by the owner":
        until = format_time(rules.pickup_deadline(rental))
        if rental.description_status == "note sent":
            return {"owner": f"correct the description. The borrower must confirm by {until}"}
        return {"borrower": f"confirm the pickup by {until}"}
    if status == "with the borrower":
        return {"borrower": f"return the book by the end of {rental.end_date}, then send the return report"}
    if status == "return reported":
        return {"owner": f"answer the return report by {format_time(rules.answer_deadline(rental))}"}
    if status == "in review":
        return review_turns(rental, case, now)
    return {}


def review_turns(rental, case, now):
    """The sides that were asked or reminded. If nobody has to answer now, the admin."""
    turns = {}
    for role in ("owner", "borrower"):
        request = review.waits_for(case, role, now)
        if request:
            turns[role] = f"answer by {format_time(review.request_deadline(request))}"
    is_reminded = case.review.reason == "Not reported" and not rental.report_time
    if is_reminded and now < rules.day_end(rental, review.LAST_DAY):
        turns.setdefault("borrower", f"send the return report by the end of {rental.end_date + timedelta(days=review.LAST_DAY)}")
    return turns or {"admin": "check the evidence and decide"}


def turn_title(rental, turns, role):
    if not turns:
        return f"This rental is {rental.rental_status}"
    if role in turns:
        return f"Your turn: {turns[role]}"
    return "Waiting for " + " and for ".join(f"the {who} to {what}" for who, what in turns.items())


def messages_for(rental, case, last_review, role, now):
    """The messages from the specs that this user sees now."""
    status = rental.rental_status
    if status == "in review":
        codes = ["M7"]
        if case.review.reason == "Not reported" and not rental.report_time:
            codes += {"owner": ["M14"], "borrower": ["M11"]}.get(role, [])
        if review.waits_for(case, role, now):
            codes.append("M10")
    elif status == "closed" and last_review and last_review.closed_time == rental.closed_time:
        codes = ["M9"]
    else:
        pickup = {"written": ("M20", "M19"), "note sent": ("M25", None), "corrected": ("M20", "M26")}
        pair = {
            "paid": ("M17", "M18"),
            "pickup confirmed by the owner": pickup.get(rental.description_status),
            "with the borrower": ("M23", "M23"),
            "return reported": ("M5", "M4"),
            "closed": (None, "M3"),
            "cancelled": ("M21", "M21"),
        }.get(status, (None, None))
        codes = [pair[1] if role == "borrower" else pair[0]]
    values = {"{date}": rental.end_date, "{owner}": f"{rental.paid_to_owner}₪", "{borrower}": f"{rental.returned_to_borrower}₪"}
    texts = [rules.MESSAGES[code] for code in codes if code]
    for name, value in values.items():
        texts = [text.replace(name, str(value)) for text in texts]
    return texts


def review_sentence(rental, case):
    """One sentence that says why the rental is in review."""
    if case.review.reason == "Complaint":
        last = case.complaints[-1]
        return f"Reason: the {last.role} sent a complaint ({format_time(last.time)})."
    if case.review.reason == "Not confirmed":
        what = "the owner did not answer the return report in time"
    elif case.review.reason == "Not reported":
        what = "the borrower did not send a return report in time"
    elif rental.no_book_time:
        what = "the borrower said that they did not get the book"
    else:
        what = "the borrower did not confirm the pickup in time"
    return f"Reason: {what} ({format_time(case.review.start_time)})."


def list_events(rental, descriptions, complaints, reviews, requests, owner, borrower):
    """What really happened, oldest first. An event without a saved time is not shown."""
    names = {"owner": owner["name"], "borrower": borrower["name"]}
    total = (rental.fee or 0) + (rental.deposit or 0)
    texts = {
        "note": f"{names['borrower']} wrote that the description is not right",
        "correction": f"{names['owner']} corrected the description",
    }
    pickup_reviews = [item for item in reviews if item.reason == "Pickup not confirmed"]
    other_reviews = [item for item in reviews if item.reason != "Pickup not confirmed"]
    # Events with the same time stay in this order
    events = [
        (rental.paid_time, f"{names['borrower']} paid {total}₪ (simulated)"),
        (rental.owner_pickup_time, f"{names['owner']} confirmed the pickup"),
        *((row["time"], texts[row["kind"]]) for row in descriptions if row["kind"] in texts),
        (rental.no_book_time, f"{names['borrower']} said that they did not get the book"),
        *review_events(pickup_reviews, requests, names),
        (rental.borrower_pickup_time, f"{names['borrower']} confirmed the pickup"),
        (rental.start_time, "The rental started"),
        (rental.report_time, f"{names['borrower']} sent the return report"),
        *((item.time, f"{names[item.role]} sent a complaint: {item.kind}") for item in complaints),
        *review_events(other_reviews, requests, names),
        (rental.return_confirmed_time, f"{names['owner']} confirmed the return"),
        (rental.closed_time, deposit_event(rental, names)),
        (rental.fee_paid_time, f"BookLoop paid {names['owner']} {rules.owner_fee(rental) if rental.fee else 0}₪"),
        (rental.cancelled_time, f"The rental was cancelled. {names['borrower']} got {total}₪ back"),
    ]
    return sorted((event for event in events if event[0]), key=lambda event: event[0])


def review_events(reviews, requests, names):
    askers = {"admin": "The admin", "platform": "BookLoop"}
    for item in reviews:
        own = [request for request in requests if request.review_id == item.id]
        yield item.start_time, "The review started"
        for request in own:
            if request.asked_by in askers:
                yield request.time, f"{askers[request.asked_by]} asked {names[request.role]}"
        for request in own:
            yield request.answer_time, f"{names[request.role]} answered"
        yield item.closed_time, f"The review closed: {item.decision}"


def deposit_event(rental, names):
    parts = [(names["borrower"], rental.returned_to_borrower), (names["owner"], rental.paid_to_owner)]
    return " and ".join(f"{name} got {amount}₪" for name, amount in parts if amount) + " of the deposit"


# Reading and saving

def load(db, rental_id=1):
    """Get the rental after doing everything that is due at the current time."""
    now = database.get_time(db)
    rental = database.get_rental(db, rental_id)
    rules.update_for_time(rental, now)
    save(db, rental)
    return rental, now


def save(db, rental):
    """Save the rental. If it just went to review, save the review and the platform's request too."""
    database.save_rental(db, rental)
    if rental.rental_status != "in review":
        return
    current = load_case(db, rental).review
    if current is None:
        current = review.Review(rental.id, rental.review_reason, rental.review_time)
        database.save_item(db, "review", current)
        request = review.first_request(current)
        if request:
            database.save_item(db, "request", request)
    elif current.reason != rental.review_reason:
        current.reason = rental.review_reason
        database.save_item(db, "review", current)


def load_case(db, rental):
    """The open review of this rental with its requests, complaints and the borrower's note."""
    current = next((item for item in database.get_reviews(db, rental.id) if item.closed_time is None), None)
    notes = [row["text"] for row in database.get_rows(db, "description", rental.id) if row["kind"] == "note"]
    return review.Case(
        review=current,
        requests=database.get_requests(db, current.id) if current else [],
        complaints=database.get_complaints(db, rental.id),
        note=notes[-1] if notes else None,
    )


def get_sides(db, rental):
    owner_id = database.get_book(db, rental.book_id)["owner_id"]
    return database.get_user(db, owner_id), database.get_user(db, rental.borrower_id)


def get_top_bar(db, user):
    """What base.html needs."""
    return {"users": database.get_users(db), "user": user, "now": database.get_time(db)}


def page_data(db, rental, now, user, error=None, typed=None):
    """Everything that rental.html shows. The admin's page uses it too."""
    owner, borrower = get_sides(db, rental)
    role = user["role"]
    case = load_case(db, rental)
    reviews = database.get_reviews(db, rental.id)
    requests = [request for item in reviews for request in database.get_requests(db, item.id)]
    descriptions = database.get_rows(db, "description", rental.id)
    in_review = rental.rental_status == "in review"
    return get_top_bar(db, user) | {
        "rental": rental,
        "case": case,
        "names": {"owner": owner["name"], "borrower": borrower["name"]},
        "book": database.get_book(db, rental.book_id),
        "color": COLORS.get(rental.rental_status, "grey"),
        "stages": STAGES,
        "stage": STAGES.index(stage_of(rental)),
        "title": turn_title(rental, turns_of(rental, case, now), role),
        "reason": review_sentence(rental, case) if in_review else None,
        "messages": messages_for(rental, case, reviews[-1] if reviews else None, role, now),
        "descriptions": descriptions,
        "requests": requests,
        "reviews": reviews,
        "photos": database.get_rows(db, "photo", rental.id),
        "events": list_events(rental, descriptions, case.complaints, reviews, requests, owner, borrower),
        "can": {
            "complain": role != "admin" and review.can_complain(rental, case, role, now),
            "answer": review.can_answer(case, role, now),
            "report": role == "borrower" and review.can_report_late(rental, case),
            "confirm_return": role == "owner" and review.can_confirm_return(rental, case),
            "confirm_pickup": role == "borrower" and review.can_confirm_pickup(case),
        },
        "error": error,
        "typed": typed or {},
        "rules": rules,
        "review": review,
    }


def show_page(request, db, user_id, error=None, typed=None):
    rental, now = load(db)
    owner, borrower = get_sides(db, rental)
    user = borrower if user_id == borrower["id"] else owner
    data = page_data(db, rental, now, user, error, typed)
    return templates.TemplateResponse(request, "rental.html", data, status_code=400 if error else 200)


def do_action(request, user_id, role, action, typed=None):
    """Run one action. A refused action shows its message and saves nothing."""
    path = request.app.state.database_path
    try:
        with database.open_database(path) as db:
            rental, now = load(db)
            owner, borrower = get_sides(db, rental)
            if user_id == (owner if role == "owner" else borrower)["id"]:
                action(db, rental, now)
                save(db, rental)
    except rules.RuleError as refused:
        with database.open_database(path) as db:
            return show_page(request, db, user_id, refused, typed)
    except rules.WrongStep:
        pass  # for example a second click: show the page as it is now
    return RedirectResponse(f"/?user={user_id}", status_code=303)


# The page and the actions

@router.get("/")
def home(request: Request, user: int = 1):
    if user == ADMIN_ID:
        return RedirectResponse("/admin", status_code=303)
    with database.open_database(request.app.state.database_path) as db:
        return show_page(request, db, user)


@router.post("/amounts")
def amounts(
    request: Request,
    user: int = Form(),
    book_value: str = Form(""),
    fee: str = Form(""),
    deposit: str = Form(""),
    days: str = Form(""),
):
    typed = {"book_value": book_value, "fee": fee, "deposit": deposit, "days": days}
    return do_action(request, user, "owner", lambda db, rental, now: rules.set_amounts(rental, **typed), typed)


@router.post("/pay")
def pay(request: Request, user: int = Form()):
    return do_action(request, user, "borrower", lambda db, rental, now: rules.pay(rental, now))


@router.post("/pickup/owner")
def owner_confirms(request: Request, user: int = Form(), description: str = Form(""), photos: list[UploadFile] = File([])):
    def action(db, rental, now):
        rules.owner_confirms_pickup(rental, description, now)
        save_photos(request, db, rental, user, "pickup", photos, now)
        database.add_description(db, rental.id, user, "original", rental.description, now)

    return do_action(request, user, "owner", action, {"description": description})


@router.post("/pickup/note")
def description_note(request: Request, user: int = Form(), note: str = Form("")):
    def action(db, rental, now):
        text = rules.send_description_note(rental, note)
        database.add_description(db, rental.id, user, "note", text, now)

    return do_action(request, user, "borrower", action, {"note": note})


@router.post("/pickup/correct")
def correct_description(request: Request, user: int = Form(), description: str = Form("")):
    def action(db, rental, now):
        rules.correct_description(rental, description)
        database.add_description(db, rental.id, user, "correction", rental.description, now)

    return do_action(request, user, "owner", action, {"description": description})


@router.post("/pickup/borrower")
def borrower_confirms(request: Request, user: int = Form()):
    return do_action(request, user, "borrower", lambda db, rental, now: rules.borrower_confirms_pickup(rental, now))


@router.post("/pickup/no-book")
def no_book(request: Request, user: int = Form()):
    return do_action(request, user, "borrower", lambda db, rental, now: rules.borrower_did_not_get_book(rental, now))


@router.post("/report")
def report(request: Request, user: int = Form(), photos: list[UploadFile] = File([])):
    def action(db, rental, now):
        rules.send_return_report(rental, now)
        save_photos(request, db, rental, user, "return report", photos, now)

    return do_action(request, user, "borrower", action)


@router.post("/return/confirm")
def confirm_return(request: Request, user: int = Form()):
    return do_action(request, user, "owner", lambda db, rental, now: rules.confirm_return(rental, now))


@router.post("/complaint/{role}")
def complaint(
    request: Request,
    role: Literal["owner", "borrower"],
    user: int = Form(),
    kind: str = Form(""),
    complaint: str = Form(""),
    photos: list[UploadFile] = File([]),
):
    def action(db, rental, now):
        item = review.send_complaint(rental, load_case(db, rental), role, kind, complaint, now)
        save_photos(request, db, rental, user, "complaint", photos, now)
        database.save_item(db, "complaint", item)

    return do_action(request, user, role, action, {"kind": kind, "complaint": complaint})


# What the two sides do during a review (spec 002)

@router.post("/review/answer/{role}")
def answer(
    request: Request,
    role: Literal["owner", "borrower"],
    user: int = Form(),
    answer: str = Form(""),
    photos: list[UploadFile] = File([]),
):
    def action(db, rental, now):
        item = review.send_answer(load_case(db, rental), role, answer, now)
        save_photos(request, db, rental, user, "answer", photos, now)
        database.save_item(db, "request", item)

    return do_action(request, user, role, action, {"answer": answer})


@router.post("/review/report")
def late_report(request: Request, user: int = Form(), photos: list[UploadFile] = File([])):
    def action(db, rental, now):
        item = review.report_late(rental, load_case(db, rental), now)
        save_photos(request, db, rental, user, "return report", photos, now)
        if item:
            database.save_item(db, "request", item)

    return do_action(request, user, "borrower", action)


@router.post("/review/return/confirm")
def confirm_return_in_review(request: Request, user: int = Form()):
    def action(db, rental, now):
        case = load_case(db, rental)
        review.confirm_return_in_review(rental, case, now)
        database.save_item(db, "review", case.review)

    return do_action(request, user, "owner", action)


@router.post("/review/pickup/confirm")
def confirm_pickup_in_review(request: Request, user: int = Form()):
    def action(db, rental, now):
        case = load_case(db, rental)
        review.confirm_pickup_in_review(rental, case, now)
        database.save_item(db, "review", case.review)

    return do_action(request, user, "borrower", action)
