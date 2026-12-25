"""Business rules of spec 002: complaints and reviews. This file never touches the database."""

from dataclasses import dataclass, field
from datetime import datetime, timedelta

from rules.deposit import settle_deposit
from rules.rental import (
    COMPLAINT_TYPES,
    NOT_REPORTED_DAYS,
    RuleError,
    WrongStep,
    answer_deadline,
    cancel_rental,
    day_end,
    read_text,
    read_whole_number,
    start_rental,
    start_review,
)

RESPONSE_TIME = timedelta(hours=48)  # R9
LAST_DAY = 14  # R14


@dataclass
class Review:
    rental_id: int
    reason: str
    start_time: datetime
    id: int | None = None
    decision: str | None = None
    decision_reason: str | None = None
    description_decision: str | None = None
    description_reason: str | None = None
    closed_time: datetime | None = None


@dataclass
class Request:
    """A question to one side. `asked_by` is admin, platform (R13), or none when a side answers a complaint by itself."""

    review_id: int
    role: str
    asked_by: str
    time: datetime
    question: str = ""
    id: int | None = None
    answer: str | None = None
    answer_time: datetime | None = None


@dataclass
class Complaint:
    rental_id: int
    role: str
    kind: str
    text: str
    time: datetime
    id: int | None = None
    result: str | None = None  # accepted or rejected


@dataclass
class Case:
    """Everything the rules need about the current review of one rental."""

    review: Review | None = None
    requests: list[Request] = field(default_factory=list)
    complaints: list[Complaint] = field(default_factory=list)
    note: str | None = None  # what the borrower wrote about the description (R2)


@dataclass
class Decision:
    """What the admin chose and typed in the decision form."""

    reason: str = ""
    owner_complaint: str = ""  # accepted or rejected
    borrower_complaint: str = ""
    compensation: str = ""
    owner_amount: str = ""  # the owner's part of the deposit, for the type Other
    pickup: str = ""  # yes or no
    description: str = ""  # owner, borrower or not proven
    description_reason: str = ""


# Asking and answering (R9, R13)

def request_deadline(request):
    return request.time + RESPONSE_TIME


def last_request(case, role):
    return next((request for request in reversed(case.requests) if request.role == role), None)


def waits_for(case, role, now):
    """The request that this side still has time for, or None. A complaint ends the platform's request (R13)."""
    request = last_request(case, role)
    if request and request.asked_by == "platform" and case.review.reason == "Complaint":
        return None
    if request and request.answer_time is None and now < request_deadline(request):
        return request
    return None


def first_request(review):
    """R13: the platform asks the owner in the admin's name when a Not confirmed review starts."""
    if review.reason == "Not confirmed":
        return Request(review.id, "owner", "platform", review.start_time)
    return None


def can_ask(case, role, now):
    return case.review is not None and waits_for(case, role, now) is None


def ask(case, role, question, now):
    if not can_ask(case, role, now):
        raise WrongStep("no open review, or this side still has time to answer")
    return Request(case.review.id, role, "admin", now, question.strip())


def open_complaint(case, role):
    return next((item for item in case.complaints if item.role == role and item.result is None), None)


def other_side(role):
    return "borrower" if role == "owner" else "owner"


def can_answer(case, role, now):
    """A side answers the admin in its time. It can also answer a complaint before the admin asks.

    The platform's request has no text answer: the owner confirms the return or sends a complaint (R13).
    """
    if case.review is None or role == "admin":
        return False
    waiting = waits_for(case, role, now)
    if waiting:
        return waiting.asked_by == "admin"
    complaint = open_complaint(case, other_side(role))
    request = last_request(case, role)
    return complaint is not None and (request is None or (request.answer_time or request.time) < complaint.time)


def send_answer(case, role, text, now):
    """Returns the request with the answer in it."""
    if not can_answer(case, role, now):
        raise WrongStep("nothing to answer")
    text = read_text(text, "M22", "answer")
    request = waits_for(case, role, now) or Request(case.review.id, role, "none", now)
    request.answer = text
    request.answer_time = now
    return request


def had_chance(case, role, since, now):
    """R9: after `since`, this side answered, or it was asked and its time is over."""
    return any(
        (request.answer_time and request.answer_time >= since)
        or (request.time >= since and now >= request_deadline(request))
        for request in case.requests
        if request.role == role
    )


# Complaints (R8, R21, R22)

def check_complaint_time(rental, case, role, now):
    """R8 and R22. The borrower can complain at any time after the start."""
    if rental.deposit_status == "settled":
        raise RuleError("M6", "complaint")
    if rental.start_time is None or open_complaint(case, role):
        raise WrongStep("the rental did not start, or this side already has an open complaint")
    if role == "borrower":
        return
    if rental.report_time:
        asked = platform_request(case)
        end = request_deadline(asked) if asked else answer_deadline(rental)
    else:
        if now < day_end(rental, NOT_REPORTED_DAYS):
            raise RuleError("M12", "complaint")
        end = day_end(rental, LAST_DAY)
    if now >= end:
        raise RuleError("M28", "complaint")


def can_complain(rental, case, role, now):
    try:
        check_complaint_time(rental, case, role, now)
    except (RuleError, WrongStep):
        return False
    return True


def send_complaint(rental, case, role, kind, text, now):
    """A complaint starts a review, or changes the reason of the open one. The deposit does not move."""
    check_complaint_time(rental, case, role, now)
    if kind not in COMPLAINT_TYPES[role]:
        raise RuleError("M27", "kind")
    text = read_text(text, "M22", "complaint")
    start_review(rental, "Complaint", rental.review_time if case.review else now)
    return Complaint(rental.id, role, kind, text, now)


# What the two sides can do during a review

def can_report_late(rental, case):
    return case.review is not None and rental.start_time is not None and rental.report_time is None


def report_late(rental, case, now):
    """R13 and R14: in a Not reported review, the owner's new time starts now. Returns the request or None."""
    if not can_report_late(rental, case):
        raise WrongStep("no review without a return report")
    rental.report_time = now
    if case.review.reason == "Not reported":
        return Request(case.review.id, "owner", "platform", now)
    return None


def can_confirm_return(rental, case):
    """R12: only when there is no open complaint."""
    return case.review is not None and case.review.reason in ("Not confirmed", "Not reported")


def confirm_return_in_review(rental, case, now):
    if not can_confirm_return(rental, case):
        raise WrongStep("no review that the owner can close")
    rental.return_confirmed_time = now
    finish(case.review, "The owner confirmed the return", None, now)
    close_rental(rental, 0, now)


def can_confirm_pickup(case):
    return case.review is not None and case.review.reason == "Pickup not confirmed"


def confirm_pickup_in_review(rental, case, now):
    """R18: the rental starts with no decision from the admin."""
    if not can_confirm_pickup(case):
        raise WrongStep("no pickup review")
    rental.borrower_pickup_time = now
    rental.description_status = "confirmed"
    finish(case.review, "The borrower confirmed the pickup", None, now)
    start_rental(rental, now)


# The admin's decision

def finish(review, decision, reason, now):
    review.decision = decision
    review.decision_reason = reason
    review.closed_time = now


def close_rental(rental, owner_amount, now):
    settle_deposit(rental, owner_amount)
    rental.closed_time = now
    rental.rental_status = "closed"


def sides_to_hear(case, now):
    """The sides that did not get a chance to respond yet. A decision that could harm them has to wait (R9)."""
    if case.review.reason == "Pickup not confirmed":
        since = {"owner": case.review.start_time, "borrower": case.review.start_time}
    else:
        since = {other_side(item.role): item.time for item in case.complaints if item.result is None}
    return [role for role, time in since.items() if not had_chance(case, role, time, now)]


def close_review(rental, case, decision, now):
    """Check that the review can be closed, then save the decision and its reason."""
    if case.review is None:
        raise WrongStep("no open review")
    reason = read_text(decision.reason, "M13", "reason")
    if case.review.reason == "Pickup not confirmed":
        decide_pickup(rental, case, decision, reason, now)
    elif case.review.reason == "Complaint":
        decide_complaints(rental, case, decision, reason, now)
    else:
        close_without_complaint(rental, case, reason, now)


def decide_complaints(rental, case, decision, reason, now):
    """R9, R10 and R11."""
    results = {"owner": decision.owner_complaint, "borrower": decision.borrower_complaint}
    complaints = {role: open_complaint(case, role) for role in results}
    for role, complaint in complaints.items():
        if complaint and results[role] not in ("accepted", "rejected"):
            raise RuleError("M13", "reason")
    owner_amount = amount_for_owner(rental, complaints, results, decision)

    from_owner, from_borrower = complaints["owner"], complaints["borrower"]
    if owner_amount > 0 and not had_chance(case, "borrower", (from_owner or from_borrower).time, now):
        raise RuleError("M13", "reason")
    if from_borrower and owner_amount < rental.deposit and not had_chance(case, "owner", from_borrower.time, now):
        raise RuleError("M13", "reason")

    for role, complaint in complaints.items():
        if complaint:
            complaint.result = results[role]
    texts = [f"The {role}'s complaint was {results[role]}" for role, complaint in complaints.items() if complaint]
    finish(case.review, ". ".join(texts), reason, now)
    close_rental(rental, owner_amount, now)


def amount_for_owner(rental, complaints, results, decision):
    """The part of the deposit that the owner gets."""
    from_owner = complaints["owner"]
    if from_owner and results["owner"] == "accepted" and from_owner.kind == "Damage":
        return read_part(rental, decision.compensation, "M2", "compensation")
    if from_owner and results["owner"] == "accepted" and from_owner.kind == "Book not returned":
        return rental.deposit
    if any(complaint and complaint.kind == "Other" for complaint in complaints.values()):
        return read_part(rental, decision.owner_amount, "M29", "owner_amount", smallest=0)
    return 0


def read_part(rental, text, code, field, smallest=1):
    """The part of the deposit that the admin typed. It cannot be more than the deposit."""
    amount = read_whole_number(text, code, field, smallest)
    if amount > rental.deposit:
        raise RuleError("M8", field)
    return amount


def platform_request(case):
    return next((request for request in case.requests if request.asked_by == "platform"), None)


def close_time(rental, case):
    """When the admin can close a review with no complaint. None for the other reasons.

    R13: when the owner's time is over. R14: when day 14 is over and there is no return report.
    """
    if case.review is None or case.review.reason not in ("Not confirmed", "Not reported"):
        return None
    if rental.report_time:
        return request_deadline(platform_request(case))
    return day_end(rental, LAST_DAY)


def close_without_complaint(rental, case, reason, now):
    if now < close_time(rental, case):
        raise RuleError("M13", "reason")
    if rental.report_time:
        finish(case.review, "The owner did not answer the return report", reason, now)
        close_rental(rental, 0, now)
    else:
        finish(case.review, "The borrower did not report the return", reason, now)
        close_rental(rental, rental.deposit, now)


def decide_pickup(rental, case, decision, reason, now):
    """R18. The side that the decision could harm must get a chance to respond first."""
    if decision.pickup not in ("yes", "no"):
        raise RuleError("M13", "reason")
    harmed = "borrower" if decision.pickup == "yes" else "owner"
    if not had_chance(case, harmed, case.review.start_time, now):
        raise RuleError("M13", "reason")
    if decision.pickup == "no":
        finish(case.review, "The evidence does not show that the pickup happened", reason, now)
        cancel_rental(rental, now)
        return
    if case.note:
        choose_description(rental, case, decision)
    finish(case.review, "The pickup happened", reason, now)
    start_rental(rental, now)


def choose_description(rental, case, decision):
    """The second decision in R18: which description does the evidence support?"""
    if decision.description not in ("owner", "borrower", "not proven"):
        raise RuleError("M13", "description_reason")
    case.review.description_reason = read_text(decision.description_reason, "M13", "description_reason")
    case.review.description_decision = decision.description
    if decision.description == "not proven":
        rental.description_status = "not proven"
        return
    rental.description_status = "adopted by the admin"
    if decision.description == "borrower":
        rental.description = case.note
