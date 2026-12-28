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
from routes.photos import save_photos, visible_photos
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
    "received by the owner": "amber",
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
    stages = {
        "with the borrower": "With the borrower",
        "return reported": "Return",
        "received by the owner": "Return",
        "closed": "Closed",
    }
    return stages.get(status, "Pickup")


def last_report_day(rental):
    return rental.end_date + timedelta(days=rules.LAST_DAY)


def turns_of(rental, case, role, now):
    """Whose turn it is and what they do, for example {"owner": "confirm the pickup by ..."}. `role` is who looks."""
    if case.review:
        return review_turns(rental, case, role, now)
    if review.waits_for_settlement(rental, case, now):
        return {"admin": "settle the deposit"}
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
        return {"borrower": f"answer about the pickup by {until}"}
    if status == "with the borrower":
        return {"borrower": f"return the book by the end of {rental.end_date}, then send the return report"}
    if status == "return reported":
        return {"owner": f"answer the return report by {format_time(rules.answer_deadline(rental))}"}
    if status == "received by the owner":
        return {"borrower": f"send the return report by the end of {last_report_day(rental)}"}
    return {}


def review_turns(rental, case, role, now):
    """The sides that were asked or reminded. Only the asked side and the admin know about a question (R27)."""
    turns = {}
    if review.owner_has_time(rental, case, now):
        turns["owner"] = f"answer by {format_time(review.owner_deadline(rental, case))}"
    if review.NOT_REPORTED in case.open_reasons and not rental.report_time and now < rules.day_end(rental, rules.LAST_DAY):
        turns["borrower"] = f"send the return report by the end of {last_report_day(rental)}"
    for side in ("owner", "borrower"):
        question = review.open_question(case, side, now)
        if question and role in (side, "admin"):
            answer = f"answer the admin by {format_time(review.request_deadline(question))}"
            turns[side] = f"{turns[side]}, and {answer}" if side in turns else answer
    return turns or {"admin": "check the evidence and decide" if role == "admin" else "finish the review"}


def turn_title(rental, turns, role):
    if not turns:
        return f"This rental is {rental.rental_status}"
    if role in turns:
        return f"Your turn: {turns[role]}"
    return "Waiting for " + " and for ".join(f"the {who} to {what}" for who, what in turns.items())


def messages_for(rental, case, role, now):
    """The messages from the specs that this user sees now. The admin sees only the ones for both sides."""
    status = rental.rental_status
    pairs = []  # (for the owner, for the borrower)
    if case.review:
        pairs.append(("M7", "M7"))
        if review.DESCRIPTION in case.open_reasons and status == "with the borrower":
            pairs.append(("M30", "M30"))
        if review.NOT_REPORTED in case.open_reasons and not rental.report_time:
            pairs.append(("M14", "M11"))
        asked = {side: review.open_question(case, side, now) for side in ("owner", "borrower")}
        if review.platform_request(case) and review.owner_has_time(rental, case, now):
            asked["owner"] = True
        pairs.append(tuple("M10" if asked[side] else None for side in ("owner", "borrower")))
        if status == "return reported" and review.owner_has_time(rental, case, now) and not review.platform_request(case):
            pairs.append(("M5", "M4"))
    else:
        if last_review_left_the_rental_open(rental, case):
            pairs.append(("M32", "M32"))
        pickup = {"written": ("M20", "M19"), "note sent": ("M25", None), "corrected": ("M20", "M26")}
        pairs.append(
            {
                "paid": ("M17", "M18"),
                "pickup confirmed by the owner": pickup.get(rental.description_status),
                "with the borrower": ("M23", "M23"),
                "return reported": ("M5", "M4"),
                "closed": ("M9", "M9") if closed_by_review(rental, case) else (None, "M3"),
                "cancelled": ("M21", "M21"),
            }.get(status, (None, None))
        )
    if status == "received by the owner" and not rental.report_time:
        pairs.append(("M34", "M33"))
    for for_owner, for_borrower in pairs:
        both = for_owner if for_owner == for_borrower else None
        code = {"owner": for_owner, "borrower": for_borrower}.get(role, both)
        if code:
            yield fill_message(rental, code)


def fill_message(rental, code):
    values = {"{date}": rental.end_date, "{owner}": f"{rental.paid_to_owner}₪", "{borrower}": f"{rental.returned_to_borrower}₪"}
    text = rules.MESSAGES[code]
    for name, value in values.items():
        text = text.replace(name, str(value))
    return text


def last_review_left_the_rental_open(rental, case):
    """M32 is for a review that solved a problem. After a pickup review the rental only starts (M23)."""
    if not case.reviews or rental.deposit_status != "held":
        return False
    return any(item.reason != review.PICKUP for item in case.reviews[-1].reasons)


def closed_by_review(rental, case):
    return bool(rental.settle_result) or (bool(case.reviews) and case.reviews[-1].closed_time == rental.closed_time)


def visible_reasons(case, role):
    """R27: a side sees the reason Complaint only if it sent one of the open complaints."""
    senders = [item.role for item in case.open_complaints]
    return [item for item in case.open_reasons if item != review.COMPLAINT or role == "admin" or role in senders]


def review_sentences(rental, case, role):
    """One sentence for each reason that this user can see. It says why the rental is in review."""
    since = {item.reason: item.start_time for item in case.review.reasons if item.end_time is None}
    texts = {
        review.NOT_CONFIRMED: "The owner did not answer the return report in time",
        review.NOT_REPORTED: "The borrower did not send a return report in time",
        review.DESCRIPTION: "The borrower has the book, but does not agree with its description",
        review.PICKUP: "The borrower did not confirm the pickup in time",
    }
    if rental.no_book_time:
        texts[review.PICKUP] = "The borrower said that they did not get the book"
    sentences = [f"{texts[item]} ({format_time(since[item])})." for item in visible_reasons(case, role) if item in texts]
    for complaint in case.open_complaints:
        if role in (complaint.role, "admin"):
            who = "You" if role == complaint.role else f"The {complaint.role}"
            sentences.append(f"{who} sent a complaint ({format_time(complaint.time)}).")
    return sentences


def list_events(rental, case, descriptions, role, names):
    """What really happened, oldest first. A side does not see a private event of the other side (R27)."""
    total = (rental.fee or 0) + (rental.deposit or 0)
    texts = {
        "note": f"{names['borrower']} wrote that the description is not right",
        "correction": f"{names['owner']} corrected the description",
    }
    # Events with the same time stay in this order
    events = [
        (rental.paid_time, f"{names['borrower']} paid {total}₪ (simulated)"),
        (rental.owner_pickup_time, f"{names['owner']} confirmed the pickup"),
        *((row["time"], texts[row["kind"]]) for row in descriptions if row["kind"] in texts),
        (rental.no_book_time, f"{names['borrower']} said that they did not get the book"),
        (rental.borrower_pickup_time, f"{names['borrower']} confirmed that they have the book"),
        (rental.start_time, "The rental started"),
        (rental.report_time, f"{names['borrower']} sent the return report"),
        *complaint_events(case, role, names),
        *review_events(case, role, names),
        (rental.return_confirmed_time, f"{names['owner']} confirmed the return"),
        (rental.closed_time, deposit_event(rental, names)),
        (rental.fee_paid_time, f"BookLoop paid {names['owner']} {rules.owner_fee(rental) if rental.fee else 0}₪"),
        (rental.cancelled_time, f"The rental was cancelled. {names['borrower']} got {total}₪ back"),
    ]
    return sorted((event for event in events if event[0]), key=lambda event: event[0])


def complaint_events(case, role, names):
    for item in case.complaints:
        if role in (item.role, "admin"):
            yield item.time, f"{names[item.role]} sent a complaint: {item.kind}"
            yield item.decision_time, f"The admin {item.result} the complaint from {names[item.role]}: {item.kind}"


def review_events(case, role, names):
    for item in case.reviews:
        yield item.start_time, "The review started"
        for reason in item.reasons:
            if reason.reason != review.COMPLAINT:
                yield reason.start_time, f"Reason for the review: {reason.reason}"
        for request in item.requests:
            if request.asked_by == "platform":
                yield request.time, f"BookLoop asked {names[request.role]} to answer the return report"
            elif role in (request.role, "admin"):
                yield request.time, f"The admin asked {names[request.role]}"
                yield request.answer_time, f"{names[request.role]} answered"
        yield item.closed_time, f"The review closed. {item.ended}"


def deposit_event(rental, names):
    parts = [(names["borrower"], rental.returned_to_borrower), (names["owner"], rental.paid_to_owner)]
    return " and ".join(f"{name} got {amount}₪" for name, amount in parts if amount) + " of the deposit"


# Reading and saving

def load(db, rental_id=1):
    """Get the rental and its reviews, after doing everything that is due at the current time."""
    now = database.get_time(db)
    rental = database.get_rental(db, rental_id)
    case = database.get_case(db, rental_id)
    review.update_for_time(rental, case, now)
    save(db, rental, case)
    return rental, case, now


def save(db, rental, case):
    database.save_rental(db, rental)
    database.save_case(db, case)


def get_sides(db, rental):
    owner_id = database.get_book(db, rental.book_id)["owner_id"]
    return database.get_user(db, owner_id), database.get_user(db, rental.borrower_id)


def get_top_bar(db, user):
    """What base.html needs."""
    return {"users": database.get_users(db), "user": user, "now": database.get_time(db)}


def page_data(db, rental, case, now, user, error=None, typed=None, sent_form=None):
    """Everything that rental.html shows. The admin's page uses it too. It has only what this user can see (R27)."""
    owner, borrower = get_sides(db, rental)
    role = user["role"]
    names = {"owner": owner["name"], "borrower": borrower["name"]}
    descriptions = database.get_rows(db, "description", rental.id)
    is_open = case.review is not None
    return get_top_bar(db, user) | {
        "rental": rental,
        "in_review": is_open,
        "review_label": ", ".join(visible_reasons(case, role)),
        "names": names,
        "book": database.get_book(db, rental.book_id),
        "color": COLORS.get(rental.rental_status, "grey"),
        "stages": STAGES,
        "stage": STAGES.index(stage_of(rental)),
        "title": turn_title(rental, turns_of(rental, case, role, now), role),
        "sentences": review_sentences(rental, case, role) if is_open else [],
        "messages": list(messages_for(rental, case, role, now)),
        "descriptions": descriptions,
        "complaints": [item for item in case.complaints if role in (item.role, "admin")],
        "requests": [item for item in case.requests if item.asked_by == "admin" and role in (item.role, "admin")],
        "decided_reviews": [item for item in case.reviews if item.pickup_reason or item.description_reason],
        "photos": visible_photos(db, rental, user),
        "shared": [dict(item) for item in database.get_shared_photos(db, rental.id) if role in (item["role"], "admin")],
        "events": list_events(rental, case, descriptions, role, names),
        "is_successful": rules.is_successful(rental, case.complaints),
        "can": what_can_they_do(rental, case, role, now),
        "error": error,
        "typed": typed or {},
        "sent_form": sent_form,
        "rules": rules,
        "review": review,
    }


def what_can_they_do(rental, case, role, now):
    """docs/DESIGN.md: a user never sees a button that they cannot use now."""
    waits = rental.start_time is not None and rental.deposit_status == "held"
    in_pickup_review = review.PICKUP in case.open_reasons
    waits_for_pickup = rental.rental_status == "pickup confirmed by the owner"
    has_note = rental.description_status == "note sent"
    return {
        "correct": role == "owner" and waits_for_pickup and has_note and not in_pickup_review,
        "answer_pickup": role == "borrower" and waits_for_pickup and (in_pickup_review or not has_note),
        "refuse_pickup": not in_pickup_review,
        "report": role == "borrower" and waits and not rental.report_time and now < rules.day_end(rental, rules.LAST_DAY),
        "confirm_return": role == "owner" and waits and not rental.return_confirmed_time,
        "complain": role != "admin" and review.can_complain(rental, case, role, now),
        "answer": role != "admin" and review.open_question(case, role, now) is not None,
    }


def show_page(request, db, user_id, error=None, typed=None, sent_form=None):
    rental, case, now = load(db)
    owner, borrower = get_sides(db, rental)
    user = borrower if user_id == borrower["id"] else owner
    data = page_data(db, rental, case, now, user, error, typed, sent_form)
    return templates.TemplateResponse(request, "rental.html", data, status_code=400 if error else 200)


def do_action(request, user_id, role, action, typed=None, form=None):
    """Run one action. A refused action shows its message next to the field in this form, and saves nothing."""
    path = request.app.state.database_path
    try:
        with database.open_database(path) as db:
            rental, case, now = load(db)
            owner, borrower = get_sides(db, rental)
            if user_id == (owner if role == "owner" else borrower)["id"]:
                action(db, rental, case, now)
                save(db, rental, case)
    except rules.RuleError as refused:
        with database.open_database(path) as db:
            return show_page(request, db, user_id, refused, typed, form)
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
    return do_action(request, user, "owner", lambda db, rental, case, now: rules.set_amounts(rental, **typed), typed, "amounts")


@router.post("/pay")
def pay(request: Request, user: int = Form()):
    return do_action(request, user, "borrower", lambda db, rental, case, now: rules.pay(rental, now))


@router.post("/pickup/owner")
def owner_confirms(request: Request, user: int = Form(), description: str = Form(""), photos: list[UploadFile] = File([])):
    def action(db, rental, case, now):
        rules.owner_confirms_pickup(rental, description, now)
        save_photos(request, db, rental, user, "pickup", photos, now)
        database.add_description(db, rental.id, user, "original", rental.description, now)

    return do_action(request, user, "owner", action, {"description": description}, "pickup")


@router.post("/pickup/borrower")
def borrower_confirms(request: Request, user: int = Form()):
    return do_action(request, user, "borrower", lambda db, rental, case, now: review.confirm_pickup(rental, case, now))


@router.post("/pickup/disagree")
def borrower_disagrees(request: Request, user: int = Form(), note: str = Form("")):
    def action(db, rental, case, now):
        text = review.disagree_with_description(rental, case, note, now)
        database.add_description(db, rental.id, user, "note", text, now)

    return do_action(request, user, "borrower", action, {"note": note}, "disagree")


@router.post("/pickup/note")
def description_note(request: Request, user: int = Form(), note: str = Form("")):
    def action(db, rental, case, now):
        text = rules.send_description_note(rental, note, now)
        database.add_description(db, rental.id, user, "note", text, now)

    return do_action(request, user, "borrower", action, {"note": note}, "note")


@router.post("/pickup/correct")
def correct_description(request: Request, user: int = Form(), description: str = Form("")):
    def action(db, rental, case, now):
        rules.correct_description(rental, description, now)
        database.add_description(db, rental.id, user, "correction", rental.description, now)

    return do_action(request, user, "owner", action, {"description": description}, "correct")


@router.post("/pickup/no-book")
def no_book(request: Request, user: int = Form()):
    return do_action(request, user, "borrower", lambda db, rental, case, now: review.did_not_get_book(rental, case, now))


@router.post("/report")
def report(request: Request, user: int = Form(), photos: list[UploadFile] = File([])):
    def action(db, rental, case, now):
        review.send_report(rental, case, now)
        save_photos(request, db, rental, user, "return report", photos, now)

    return do_action(request, user, "borrower", action, form="report")


@router.post("/return/confirm")
def confirm_return(request: Request, user: int = Form()):
    return do_action(request, user, "owner", lambda db, rental, case, now: review.confirm_return(rental, case, now))


@router.post("/complaint/{role}")
def complaint(
    request: Request,
    role: Literal["owner", "borrower"],
    user: int = Form(),
    kind: str = Form(""),
    complaint: str = Form(""),
    received: str = Form(""),
    photos: list[UploadFile] = File([]),
):
    def action(db, rental, case, now):
        item = review.send_complaint(rental, case, role, kind, complaint, received == "yes", now)
        database.save_case(db, case)  # the photos need the id of the complaint
        save_photos(request, db, rental, user, "complaint", photos, now, complaint_id=item.id)

    typed = {"kind": kind, "complaint": complaint, "received": received}
    return do_action(request, user, role, action, typed, "complaint")


@router.post("/review/answer/{role}")
def answer(
    request: Request,
    role: Literal["owner", "borrower"],
    user: int = Form(),
    answer: str = Form(""),
    photos: list[UploadFile] = File([]),
):
    def action(db, rental, case, now):
        item = review.send_answer(rental, case, role, answer, now)
        save_photos(request, db, rental, user, "answer", photos, now, request_id=item.id)

    return do_action(request, user, role, action, {"answer": answer}, "answer")
