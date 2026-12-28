"""Business rules of spec 002: complaints and reviews. This file never touches the database.

A review does not change the rental (ADR-007). The deposit moves one time, in close_rental(),
or in cancel_rental() if the pickup did not happen.
"""

from dataclasses import dataclass, field
from datetime import datetime, timedelta

from rules.deposit import settle_deposit
from rules.rental import (
    COMPLAINT_TYPES,
    LAST_DAY,
    NOT_REPORTED_DAYS,
    RuleError,
    WrongStep,
    answer_deadline,
    borrower_has_the_book,
    cancel_rental,
    check_pickup_is_open,
    day_end,
    fee_due_time,
    pickup_deadline,
    read_text,
    read_whole_number,
    save_confirmed_return,
    save_return_report,
    start_rental,
)

RESPONSE_TIME = timedelta(hours=48)  # R9

# The reasons for a review (R8)
COMPLAINT = "Complaint"
NOT_CONFIRMED = "Not confirmed"
NOT_REPORTED = "Not reported"
DESCRIPTION = "Description"
PICKUP = "Pickup not confirmed"


@dataclass
class ReviewReason:
    reason: str
    start_time: datetime
    end_time: datetime | None = None
    review_id: int | None = None
    id: int | None = None


@dataclass
class Request:
    """A question to one side. `asked_by` is admin or platform (R13)."""

    role: str
    asked_by: str
    time: datetime
    question: str = ""
    answer: str | None = None
    answer_time: datetime | None = None
    after_report: bool = False  # the answer came after the return report
    review_id: int | None = None
    id: int | None = None


@dataclass
class Review:
    rental_id: int
    start_time: datetime
    closed_time: datetime | None = None
    ended: str | None = None  # how it ended. Both sides see this text, so it never names a complaint (R27)
    pickup_reason: str | None = None
    description_decision: str | None = None
    description_reason: str | None = None
    id: int | None = None
    reasons: list[ReviewReason] = field(default_factory=list, metadata={"rows": True})
    requests: list[Request] = field(default_factory=list, metadata={"rows": True})


@dataclass
class Complaint:
    rental_id: int
    role: str
    kind: str
    text: str
    time: datetime
    received: bool = False  # the owner's mark "I received the book" (R24)
    after_report: bool = False
    result: str | None = None  # accepted or rejected
    reason: str | None = None
    amount: int | None = None  # the part of the deposit that is saved for the owner (R25)
    decision_time: datetime | None = None
    review_id: int | None = None
    id: int | None = None


@dataclass
class Case:
    """Everything the rules need about the reviews of one rental, oldest first."""

    reviews: list[Review] = field(default_factory=list)
    complaints: list[Complaint] = field(default_factory=list)
    note: str | None = None  # the last thing the borrower wrote about the description (R2)

    @property
    def review(self):
        """The open review, or None. There is only one at a time (R8)."""
        return next((item for item in self.reviews if item.closed_time is None), None)

    @property
    def requests(self):
        return [request for item in self.reviews for request in item.requests]

    @property
    def open_reasons(self):
        return [item.reason for item in self.review.reasons if item.end_time is None] if self.review else []

    @property
    def open_complaints(self):
        return [item for item in self.complaints if item.result is None]


@dataclass
class Decision:
    """What the admin chose and typed. One decision is about one problem."""

    action: str = ""  # solve: the rental goes on. settle: the deposit is shared too
    complaint: str = ""  # the id of the complaint
    result: str = ""  # accepted or rejected
    amount: str = ""  # the owner's part of the deposit
    same_harm: str = ""  # yes or no
    returned: str = ""  # did the book come back? yes or no
    returned_reason: str = ""
    reason: str = ""
    pickup: str = ""  # yes or no
    description: str = ""  # owner, borrower or not proven
    description_reason: str = ""


# Opening and closing a review (R8)

def start_reason(rental, case, reason, now):
    """A new problem joins the open review, or starts one."""
    if case.review is None:
        case.reviews.append(Review(rental.id, now))
    if reason not in case.open_reasons:
        case.review.reasons.append(ReviewReason(reason, now))


def end_reasons(case, reasons, ended, now):
    """The review closes with its last reason."""
    if case.review is None:
        return
    for item in case.review.reasons:
        if item.reason in reasons and item.end_time is None:
            item.end_time = now
    if not case.open_reasons:
        case.review.ended = ended
        case.review.closed_time = now


# Asking and answering (R9, R13)

def request_deadline(request):
    return request.time + RESPONSE_TIME


def open_question(case, role, now):
    """The admin's question that this side still has time to answer, or None."""
    for request in case.review.requests if case.review else []:
        if (request.role, request.asked_by, request.answer_time) == (role, "admin", None) and now < request_deadline(request):
            return request
    return None


def can_ask(case, role, now):
    return case.review is not None and open_question(case, role, now) is None


def ask(case, role, question, now):
    question = read_text(question, "M35", "question")
    if not can_ask(case, role, now):
        raise WrongStep("no open review, or this side still has time to answer")
    request = Request(role, "admin", now, question)
    case.review.requests.append(request)
    return request


def send_answer(rental, case, role, text, now):
    """A side answers only when the admin asked it."""
    request = open_question(case, role, now)
    if request is None:
        raise WrongStep("nothing to answer")
    request.answer = read_text(text, "M22", "answer")
    request.answer_time = now
    request.after_report = rental.report_time is not None
    return request


def was_heard(case, role, since, now):
    """R9: the admin asked this side after `since`, and it answered or its 48 hours are over."""
    asked = any(item.role == role and item.asked_by == "admin" and item.time >= since for item in case.requests)
    return asked and open_question(case, role, now) is None


def check_heard(case, roles, since, now, field="reason"):
    if not all(was_heard(case, role, since, now) for role in roles):
        raise RuleError("M13", field)


def claims(case):
    """Each side that an open problem could harm, with the time when the problem started."""
    since = {}
    for item in case.open_complaints:
        since.setdefault("borrower" if item.role == "owner" else "owner", item.time)
    for item in case.review.reasons if case.review else []:
        if item.end_time is None and item.reason in (PICKUP, DESCRIPTION):
            for role in ("owner", "borrower"):
                since.setdefault(role, item.start_time)
    return since


def sides_to_hear(case, now):
    return [role for role, time in claims(case).items() if not was_heard(case, role, time, now)]


# The owner's answer to the return report (R5, R13)

def platform_request(case):
    return next((request for request in case.requests if request.asked_by == "platform"), None)


def owner_deadline(rental, case):
    """The end of the owner's time to answer the report. The platform's request gives new 48 hours."""
    request = platform_request(case)
    return request_deadline(request) if request else answer_deadline(rental)


def owner_answered(rental, case):
    """An old complaint, or an answer to the admin, is not an answer to the report."""
    return bool(rental.return_confirmed_time) or any(
        item.role == "owner" and item.after_report for item in case.complaints
    )


def owner_has_time(rental, case, now):
    return bool(rental.report_time) and not owner_answered(rental, case) and now < owner_deadline(rental, case)


# The pickup (R2, R18, R26)

def confirm_pickup(rental, case, now):
    """The borrower has the book and agrees with the description, also during a pickup review."""
    if rental.description_status == "note sent" and case.review is None:
        raise WrongStep("the owner did not correct the description yet")
    borrower_has_the_book(rental, "confirmed", now)
    end_reasons(case, [PICKUP], "The borrower confirmed the pickup", now)


def disagree_with_description(rental, case, text, now):
    """R26: the borrower has the book, so the rental starts, and a review about the description too."""
    text = read_text(text, "M22", "note")
    borrower_has_the_book(rental, "not agreed", now)
    start_reason(rental, case, DESCRIPTION, now)
    end_reasons(case, [PICKUP], "", now)
    return text


def did_not_get_book(rental, case, now):
    check_pickup_is_open(rental, now)
    rental.no_book_time = now
    start_reason(rental, case, PICKUP, now)


# The return (R4 to R6, R12 to R14)

RETURN_REASONS = [NOT_CONFIRMED, NOT_REPORTED]


def send_report(rental, case, now):
    save_return_report(rental, now)
    if NOT_REPORTED in case.open_reasons:
        case.review.requests.append(Request("owner", "platform", now))
    settle_if_ready(rental, case, now)


def confirm_return(rental, case, now):
    save_confirmed_return(rental, now)
    end_reasons(case, RETURN_REASONS, "The owner confirmed the return", now)
    settle_if_ready(rental, case, now)


# Complaints (R21, R22)

def check_complaint_time(rental, case, role, now):
    if rental.deposit_status == "settled":
        raise RuleError("M6", "complaint")
    if rental.start_time is None:
        raise WrongStep("the rental did not start")
    end = day_end(rental, LAST_DAY)
    if role == "owner":
        if rental.return_confirmed_time:
            raise RuleError("M28", "complaint")
        if rental.report_time:
            end = owner_deadline(rental, case)
        elif now < day_end(rental, NOT_REPORTED_DAYS):
            raise RuleError("M12", "complaint")
    if now >= end:
        raise RuleError("M28", "complaint")


def can_complain(rental, case, role, now):
    try:
        check_complaint_time(rental, case, role, now)
    except (RuleError, WrongStep):
        return False
    return True


def send_complaint(rental, case, role, kind, text, received, now):
    """A complaint joins the open review or starts one. The deposit does not move."""
    check_complaint_time(rental, case, role, now)
    if kind not in COMPLAINT_TYPES[role]:
        raise RuleError("M27", "kind")
    text = read_text(text, "M22", "complaint")
    received = received and role == "owner" and kind != "Book not returned"
    complaint = Complaint(rental.id, role, kind, text, now, received, rental.report_time is not None)
    case.complaints.append(complaint)
    start_reason(rental, case, COMPLAINT, now)
    if received:
        save_confirmed_return(rental, now)
    if owner_answered(rental, case):
        end_reasons(case, RETURN_REASONS, "", now)
    return complaint


# The final settlement (R23)

def saved_amount(case):
    """The accepted amounts that wait for the final settlement (R25)."""
    return sum(item.amount or 0 for item in case.complaints)


def return_finished(rental, case, now):
    """The return can no longer change by itself: nobody has time left to report or to answer the report."""
    if rental.report_time:
        return owner_answered(rental, case) or now >= owner_deadline(rental, case)
    return now >= day_end(rental, LAST_DAY)


def close_rental(rental, case, owner_amount, now):
    settle_deposit(rental, owner_amount)
    rental.closed_time = now
    rental.rental_status = "closed"
    end_reasons(case, case.open_reasons, "The admin settled the deposit", now)


def settle_if_ready(rental, case, now):
    """The automatic settlement: a confirmed return, nothing open and no saved amount."""
    if rental.deposit_status != "held" or not rental.return_confirmed_time:
        return
    if case.review is None and saved_amount(case) == 0 and return_finished(rental, case, now):
        close_rental(rental, case, 0, now)


def waits_for_settlement(rental, case, now):
    """R19: no open review, but only the admin can finish this rental, because an amount is saved."""
    return (
        rental.deposit_status == "held"
        and bool(rental.return_confirmed_time)
        and case.review is None
        and return_finished(rental, case, now)
    )


def settle_blocker(rental, case, now, solving=0):
    """Why the deposit cannot be settled now, or None. `solving` is 1 when this decision also solves a problem."""
    if len(case.open_complaints) + (DESCRIPTION in case.open_reasons) > solving:
        return "problem"
    if any(open_question(case, role, now) for role in ("owner", "borrower")):
        return "question"
    if owner_has_time(rental, case, now):
        return "owner"
    return None if return_finished(rental, case, now) else "return"


def must_decide_return(rental, case, now):
    """R24: the return is over, but the owner did not confirm it."""
    return return_finished(rental, case, now) and not rental.return_confirmed_time


def not_back_before_report(rental, case):
    """R24: a Book not returned complaint was accepted, and then the borrower sent a report."""
    return bool(rental.report_time) and any(
        item.kind == "Book not returned" and item.result == "accepted" and not item.after_report
        for item in case.complaints
    )


def has_new_evidence(case):
    """A text or a photo that a side sent after the return report."""
    return any(item.answer_time and item.after_report for item in case.requests) or any(
        item.after_report for item in case.complaints
    )


# The admin's decisions

def decide(rental, case, decision, now):
    """One decision of the admin. If a rule refuses it, nothing is saved."""
    if rental.deposit_status != "held":
        raise WrongStep("the deposit is already settled")
    asked = any(open_question(case, role, now) for role in ("owner", "borrower"))
    if PICKUP in case.open_reasons:
        decide_pickup(rental, case, decision, now)
    elif rental.start_time and decision.action == "settle":
        settle(rental, case, decision, now)
    elif case.review and decision.action == "solve":
        close_review(rental, case, decision, now)
    else:
        raise WrongStep("nothing to decide")
    if asked:
        # R9: nothing is decided while a side has time to answer, also not in favor of this side
        raise RuleError("M13", "reason")


def close_review(rental, case, decision, now):
    """R25: solve one problem. The review closes if nothing else is open, and the deposit stays held."""
    asked = any(open_question(case, role, now) for role in ("owner", "borrower"))
    solve_problem(rental, case, decision, now)
    if case.review is None and must_decide_return(rental, case, now):
        # The return is over and nothing else is left, so this decision has to settle the deposit (R24)
        raise RuleError("M36", "settle") if asked else RuleError("M37", "returned")
    settle_if_ready(rental, case, now)
    if rental.deposit_status == "settled" and asked:
        raise RuleError("M36", "settle")


def solve_problem(rental, case, decision, now):
    if decision.complaint:
        solve_complaint(rental, case, decision, now)
    elif DESCRIPTION in case.open_reasons:
        decide_description(rental, case, decision, now)
        end_reasons(case, [DESCRIPTION], "The admin decided about the description", now)
    else:
        raise WrongStep("no problem to solve")


def solve_complaint(rental, case, decision, now):
    """R9 to R11 and R29."""
    complaint = next((item for item in case.open_complaints if str(item.id) == decision.complaint), None)
    if complaint is None:
        raise WrongStep("no open complaint with this id")
    reason = read_text(decision.reason, "M13", "reason")
    if decision.result not in ("accepted", "rejected"):
        raise RuleError("M13", "reason")
    amount = read_amount(rental, case, complaint, decision)
    if open_question(case, complaint.role, now):
        raise RuleError("M13", "reason")
    if decision.result == "accepted":
        harmed = {"borrower" if complaint.role == "owner" else "owner"} | ({"borrower"} if amount else set())
        check_heard(case, harmed, complaint.time, now)
    if amount and rejected_of_owner(case) and decision.same_harm != "no":
        raise RuleError("M38", "same_harm")
    complaint.result, complaint.reason, complaint.decision_time = decision.result, reason, now
    complaint.amount = amount
    if not case.open_complaints:
        end_reasons(case, [COMPLAINT], "The admin finished the review", now)


def read_amount(rental, case, complaint, decision):
    """The owner's part of the deposit. All the amounts together cannot be more than the deposit."""
    if decision.result == "rejected" or complaint.kind == "Book not returned":
        return 0
    code, smallest = ("M2", 1) if complaint.kind == "Damage" else ("M29", 0)
    amount = read_whole_number(decision.amount, code, "amount", smallest)
    if saved_amount(case) + amount > rental.deposit:
        raise RuleError("M8", "amount")
    return amount


def rejected_of_owner(case):
    """R29: the same harm cannot get money after the admin rejected it."""
    return [item for item in case.complaints if item.role == "owner" and item.result == "rejected"]


def settle(rental, case, decision, now):
    """R23 and R24: share the deposit, one time. The decision can also solve the last open problem."""
    solves = bool(decision.complaint or decision.description)
    reason = read_text(decision.reason, "M13", "reason")
    blocker = settle_blocker(rental, case, now, solving=int(solves))
    not_back = False
    if solves and blocker != "problem":
        not_back = decision.result == "accepted" and not rental.return_confirmed_time and any(
            str(item.id) == decision.complaint and item.kind == "Book not returned" and item.after_report
            for item in case.open_complaints
        )
        solve_problem(rental, case, decision, now)
    if blocker:
        raise RuleError("M13" if blocker in ("owner", "return") and not solves else "M36", "settle")
    came_back = not not_back and did_book_come_back(rental, case, decision, now)
    if not_back:
        check_heard(case, ("owner", "borrower"), last_owner_complaint(case).time, now)
    rental.settle_reason = reason
    if must_decide_return(rental, case, now):
        rental.returned_reason = decision.returned_reason.strip() or None
    rental.settle_result = settle_result(rental, case, came_back)
    close_rental(rental, case, saved_amount(case) if came_back else rental.deposit, now)


def settle_result(rental, case, came_back):
    """Both sides see this text (R27)."""
    if rental.return_confirmed_time:
        return "The owner confirmed the return"
    if rental.report_time and came_back and not owner_answered(rental, case):
        return "The owner did not answer the return report"
    if came_back:
        return "The evidence shows that the book came back"
    return "The book did not come back" if rental.report_time else "There is no return report, and the book did not come back"


def last_owner_complaint(case):
    return [item for item in case.complaints if item.role == "owner"][-1]


def did_book_come_back(rental, case, decision, now):
    """R24. A complaint, its type, or silence is not evidence."""
    if rental.return_confirmed_time:
        return True
    if rental.report_time and not owner_answered(rental, case):
        return decide_silent_owner(rental, case, decision, now)
    was_rejected = any(item.kind == "Book not returned" and item.result == "rejected" for item in case.complaints)
    if not rental.report_time and decision.returned != "yes" and not was_rejected:
        return False  # R14: no report and no evidence that the book came back
    if decision.returned not in ("yes", "no"):
        raise RuleError("M37", "returned")
    read_text(decision.returned_reason, "M37", "returned")
    if rental.report_time:
        check_heard(case, ("owner", "borrower"), last_owner_complaint(case).time, now)
    else:
        harmed = "owner" if decision.returned == "yes" else "borrower"
        check_heard(case, (harmed,), day_end(rental, NOT_REPORTED_DAYS), now)
    return decision.returned == "yes"


def decide_silent_owner(rental, case, decision, now):
    """R13: the borrower gets the deposit. Only new evidence, after an old accepted complaint, can change this (R24)."""
    if decision.returned != "no":
        return True
    if not not_back_before_report(rental, case):
        raise WrongStep("the owner did not answer, so the borrower gets the deposit")
    if not has_new_evidence(case):
        raise RuleError("M39", "returned")
    read_text(decision.returned_reason, "M37", "returned")
    check_heard(case, ("borrower",), rental.report_time, now)
    return False


def decide_pickup(rental, case, decision, now):
    """R18. The side that the decision could harm must get a chance to respond first."""
    reason = read_text(decision.reason, "M13", "reason")
    if decision.pickup not in ("yes", "no"):
        raise RuleError("M13", "reason")
    current = case.review
    check_heard(case, ("borrower" if decision.pickup == "yes" else "owner",), current.start_time, now)
    if decision.pickup == "no":
        cancel_rental(rental, now)
        ended = "The evidence does not show that the pickup happened"
    else:
        if case.note:
            decide_description(rental, case, decision, now)
        start_rental(rental, now)
        ended = "The pickup happened"
    current.pickup_reason = reason
    end_reasons(case, [PICKUP], ended, now)


def decide_description(rental, case, decision, now):
    """R18 and R26: which description does the evidence support? No money moves."""
    if decision.description not in ("owner", "borrower", "not proven"):
        raise RuleError("M13", "description_reason")
    reason = read_text(decision.description_reason, "M13", "description_reason")
    harmed = {"owner": ("borrower",), "borrower": ("owner",)}.get(decision.description, ("owner", "borrower"))
    since = next(item.start_time for item in case.review.reasons if item.reason in (PICKUP, DESCRIPTION) and not item.end_time)
    check_heard(case, harmed, since, now, "description_reason")
    case.review.description_decision = decision.description
    case.review.description_reason = reason
    rental.description_status = "not proven" if decision.description == "not proven" else "adopted by the admin"
    if decision.description == "borrower":
        rental.description = case.note


# Actions that happen because of the time

def update_for_time(rental, case, now):
    """Do everything that is due. Each action is saved with the time when it was due."""
    if rental.rental_status == "paid" and now >= pickup_deadline(rental):
        cancel_rental(rental, pickup_deadline(rental))
    if rental.rental_status == "pickup confirmed by the owner" and now >= pickup_deadline(rental):
        start_reason(rental, case, PICKUP, pickup_deadline(rental))
    if rental.start_time is None or rental.deposit_status != "held":
        pay_fee(rental, now)
        return
    pay_fee(rental, now)
    if rental.report_time:
        due = answer_deadline(rental)
        if now >= due and not owner_answered(rental, case) and platform_request(case) is None:
            start_reason(rental, case, NOT_CONFIRMED, due)
            case.review.requests.append(Request("owner", "platform", due))
    elif not rental.return_confirmed_time:
        due = day_end(rental, NOT_REPORTED_DAYS)
        if now >= due:
            start_reason(rental, case, NOT_REPORTED, due)
    elif now >= day_end(rental, LAST_DAY):
        settle_if_ready(rental, case, day_end(rental, LAST_DAY))


def pay_fee(rental, now):
    """R3: a review or a settled deposit does not change the owner's fee."""
    if rental.start_time and rental.fee_status == "waiting" and now >= fee_due_time(rental):
        rental.fee_status = "paid"
        rental.fee_paid_time = fee_due_time(rental)
