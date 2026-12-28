"""Business rules of spec 001, and the messages of both specs. This file never touches the database.

Money is in whole shekels (R1). The current time always comes in as a value called `now`.
"""

import re
from dataclasses import dataclass
from datetime import date, datetime, time, timedelta

from rules.deposit import settle_deposit

COMMISSION_PERCENT = 10  # R3
PICKUP_TIME = timedelta(hours=48)  # R17
ANSWER_TIME = timedelta(hours=48)  # R5
NOT_REPORTED_DAYS = 2  # R8
LAST_DAY = 14  # R4: the last day for the return report

OWNER_COMPLAINTS = ("Damage", "Book not returned")  # R21
COMPLAINT_TYPES = {"owner": (*OWNER_COMPLAINTS, "Other"), "borrower": ("Other",)}

MESSAGES = {
    "M1": "The deposit must be less than the book value, and the fee plus the deposit must not be more than the book value.",
    "M2": "Please enter a whole number greater than 0.",
    "M3": "Return confirmed. Your full deposit was returned.",
    "M4": "Return report sent. The owner has 48 hours to answer. Keep a photo or a message as proof of the return.",
    "M5": "The borrower reported the return. Check the book, then confirm or send a complaint within 48 hours. If you do not answer, the rental goes to review.",
    "M6": "The deposit for this rental is already settled. You cannot send a complaint.",
    "M7": "This rental is in review. The deposit stays with BookLoop during the review.",
    "M8": "The compensation cannot be more than the deposit.",
    "M9": "The review is closed. Owner gets {owner}. Borrower gets {borrower}.",
    "M10": "We need your answer about this rental within 48 hours. After that, the admin decides from the available evidence.",
    "M11": "You did not report the return. If you gave the book back, send a return report now. If there is no report by the end of day 14 after the end date, the deposit can go to the owner.",
    "M12": "It is too early for a complaint. You can send it after the borrower sends the return report. If there is no report, you can send it when 2 full days have passed after the end date.",
    "M13": "You cannot close this review yet. Give the other side a chance to respond, and write the reason for each decision.",
    "M14": "The borrower did not report the return. Confirm if you received the book, or send a complaint if you did not.",
    "M15": "Please describe the book's condition.",
    "M16": "Please enter a whole number of days, 1 or more.",
    "M17": "The borrower paid. Give them the book and confirm the pickup within 48 hours. If you do not, the rental is cancelled and the borrower gets their money back. Keep a photo or a message as proof of the pickup.",
    "M18": "You paid. Waiting for the owner to confirm the pickup. If they do not confirm within 48 hours, you get all your money back.",
    "M19": "The owner says that you have the book. Check the book and its description, then answer within 48 hours. If the description is not right, write what is wrong and tell us if you took the book. If you did not get the book, tell us.",
    "M20": "Waiting for the borrower to confirm the pickup. They have 48 hours. After that, the rental goes to review.",
    "M21": "This rental is cancelled. The borrower got the full fee and deposit back.",
    "M22": "Please describe the problem.",
    "M23": "The rental started. The end date is {date}. After the book is back, the borrower sends the return report.",
    "M24": "Please add only JPG or PNG photos, up to 3, and not more than 5 MB each.",
    "M25": "The borrower says that the description is not right. Read their note and correct the description. The rental has not started yet.",
    "M26": "The owner corrected the description. Check it again, then confirm the pickup. The end of your 48 hours did not change.",
    "M27": "Please choose the type of the problem from the list.",
    "M28": "The time to send a complaint about this rental is over.",
    "M29": "Please enter a whole number from 0 to the deposit.",
    "M30": "The rental started. The end date is {date}. The admin will check the book's description. The deposit stays with BookLoop during the review.",
    "M31": "The time to send a return report is over. It ended with day 14 after the end date.",
    "M32": "The review is closed. The rental goes on, and the deposit stays with BookLoop.",
    "M33": "The owner confirmed that they received the book. If you gave it back, send your return report too. The deposit stays with BookLoop for now. It can be settled after your report, or after day 14, and only when no review is open.",
    "M34": "You confirmed that you received the book. The deposit stays with BookLoop for now. It can be settled after the borrower's return report, or after day 14, and only when no review is open.",
    "M35": "Please write your question.",
    "M36": "You cannot settle the deposit yet. Something is still open, a side still has time to answer, or the return is not finished.",
    "M37": "Please decide if the book came back, and write the reason.",
    "M38": "The owner has a rejected complaint. Say if this amount is for the same harm. The same harm cannot get money.",
    "M39": "There is no new evidence after the return report. An old decision is not enough, so the borrower gets the deposit back.",
}


class RuleError(Exception):
    """A rule refused the action. `code` is the message to show, and `field` is where to show it."""

    def __init__(self, code, field):
        super().__init__(MESSAGES[code])
        self.code = code
        self.field = field


class WrongStep(Exception):
    """The action does not fit the rental's current status, so nothing changes."""


@dataclass
class Rental:
    id: int
    book_id: int
    borrower_id: int
    days: int | None = None
    book_value: int | None = None
    fee: int | None = None
    deposit: int | None = None
    description: str | None = None
    description_status: str | None = None  # the list is in docs/ARCHITECTURE.md
    end_date: date | None = None
    rental_status: str = "created"
    fee_status: str | None = None
    deposit_status: str | None = None
    returned_to_borrower: int = 0
    paid_to_owner: int = 0
    # The final settlement, when the admin does it (R23)
    settle_result: str | None = None
    settle_reason: str | None = None
    returned_reason: str | None = None
    # The time of each event
    paid_time: datetime | None = None
    owner_pickup_time: datetime | None = None
    borrower_pickup_time: datetime | None = None
    no_book_time: datetime | None = None
    start_time: datetime | None = None
    fee_paid_time: datetime | None = None
    report_time: datetime | None = None
    return_confirmed_time: datetime | None = None
    closed_time: datetime | None = None
    cancelled_time: datetime | None = None


def check_step(rental, *allowed):
    if rental.rental_status not in allowed:
        raise WrongStep(rental.rental_status)


def read_text(text, code, field):
    text = text.strip()
    if not text:
        raise RuleError(code, field)
    return text


def read_whole_number(text, code, field, smallest=1):
    text = text.strip()
    if not re.fullmatch(r"[0-9]{1,6}", text) or int(text) < smallest:
        raise RuleError(code, field)
    return int(text)


# Amounts, number of days and payment (R1, R16)

def set_amounts(rental, book_value, fee, deposit, days):
    """The four values are the texts that the owner typed."""
    check_step(rental, "created")
    book_value = read_whole_number(book_value, "M2", "book_value")
    fee = read_whole_number(fee, "M2", "fee")
    deposit = read_whole_number(deposit, "M2", "deposit")
    days = read_whole_number(days, "M16", "days")
    if deposit >= book_value or fee + deposit > book_value:
        raise RuleError("M1", "deposit")
    rental.book_value, rental.fee, rental.deposit, rental.days = book_value, fee, deposit, days


def pay(rental, now):
    """The borrower pays the fee and the deposit together (simulated)."""
    check_step(rental, "created")
    if rental.deposit is None:
        raise WrongStep("no amounts yet")
    rental.paid_time = now
    rental.rental_status = "paid"
    rental.fee_status = "waiting"
    rental.deposit_status = "held"


# Pickup (R2, R17)

def pickup_deadline(rental):
    """The end of the time of the side that must confirm now. A correction does not change it."""
    return (rental.owner_pickup_time or rental.paid_time) + PICKUP_TIME


def owner_confirms_pickup(rental, description, now):
    check_step(rental, "paid")
    rental.description = read_text(description, "M15", "description")
    rental.description_status = "written"
    rental.owner_pickup_time = now
    rental.rental_status = "pickup confirmed by the owner"


def check_pickup_is_open(rental, now):
    """R17: before the borrower's time is over. After that there is a review (R18 in spec 002)."""
    check_step(rental, "pickup confirmed by the owner")
    if rental.no_book_time or now >= pickup_deadline(rental):
        raise WrongStep("the pickup is in review")


def send_description_note(rental, text, now):
    """The borrower did not take the book, because the description is not right. Returns the clean text."""
    check_pickup_is_open(rental, now)
    if rental.description_status == "note sent":
        raise WrongStep("the owner did not correct the description yet")
    text = read_text(text, "M22", "note")
    rental.description_status = "note sent"
    return text


def correct_description(rental, description, now):
    check_pickup_is_open(rental, now)
    if rental.description_status != "note sent":
        raise WrongStep("no note from the borrower")
    rental.description = read_text(description, "M15", "description")
    rental.description_status = "corrected"


def borrower_has_the_book(rental, description_status, now):
    """The rental starts, also when the borrower does not agree with the description (ADR-008)."""
    check_step(rental, "pickup confirmed by the owner")
    rental.description_status = description_status
    rental.borrower_pickup_time = now
    start_rental(rental, now)


def start_rental(rental, now):
    """R16: the start day is not counted."""
    rental.start_time = now
    rental.end_date = now.date() + timedelta(days=rental.days)
    rental.rental_status = "with the borrower"


def cancel_rental(rental, now):
    """R17: the borrower gets the full fee and deposit back."""
    rental.fee_status = "returned"
    settle_deposit(rental, owner_amount=0)
    rental.cancelled_time = now
    rental.rental_status = "cancelled"


# The rental fee (R3)

def commission(rental):
    """Rounded down to a whole shekel."""
    return rental.fee * COMMISSION_PERCENT // 100


def owner_fee(rental):
    return rental.fee - commission(rental)


def day_end(rental, days):
    """The end of this day after the end date. Day 0 is the end date itself."""
    return datetime.combine(rental.end_date + timedelta(days=days + 1), time())


def fee_due_time(rental):
    return day_end(rental, 0)


# The return (R4 to R7)

def answer_deadline(rental):
    return rental.report_time + ANSWER_TIME


def is_late(rental, now):
    """R28: a review does not change this."""
    return (
        rental.rental_status == "with the borrower"
        and rental.report_time is None
        and now >= day_end(rental, 0)
    )


def days_late(rental):
    """How late the return report was. 0 means on time."""
    return max((rental.report_time.date() - rental.end_date).days, 0)


def save_return_report(rental, now):
    """R4: the report alone never moves the deposit. If the owner already confirmed, the status stays."""
    if rental.start_time is None or rental.report_time or rental.deposit_status != "held":
        raise WrongStep("no rental that waits for a return report")
    if now >= day_end(rental, LAST_DAY):
        raise RuleError("M31", "report")
    rental.report_time = now
    if rental.return_confirmed_time is None:
        rental.rental_status = "return reported"


def save_confirmed_return(rental, now):
    """R5 and R12: at any time after the start, with or without a report."""
    if rental.start_time is None or rental.return_confirmed_time or rental.deposit_status != "held":
        raise WrongStep("no rental that waits for the owner's answer")
    rental.return_confirmed_time = now
    rental.rental_status = "received by the owner"


def is_successful(rental, complaints=()):
    """The definition of a Successful rental is in docs/PRODUCT.md."""
    if rental.rental_status != "closed" or rental.report_time is None or rental.report_time.date() > rental.end_date:
        return False
    if any(complaint.result == "accepted" for complaint in complaints):
        return False
    answers = [complaint.time for complaint in complaints if complaint.role == "owner" and complaint.after_report]
    if rental.return_confirmed_time:
        answers.append(rental.return_confirmed_time)
    return any(time < answer_deadline(rental) for time in answers)
