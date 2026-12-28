"""Runs the tests in tests/tests-002.md. Each test uses the website like a real user.

Run them from the bookloop folder: python -m pytest tests
"""

from datetime import date, datetime
from html import unescape

import pytest
from test_001 import ADMIN, BORROWER, MB, OTHER_BORROWER, OWNER, Site, errors_on, held, jpg, labels, png

import database
from rules.rental import MESSAGES
from rules.rental import is_successful as rule_is_successful

M7, M10, M11, M12, M13, M14 = (MESSAGES[code] for code in ("M7", "M10", "M11", "M12", "M13", "M14"))
M23, M24, M28 = (MESSAGES[code] for code in ("M23", "M24", "M28"))


class ReviewSite(Site):
    """The website of test_001.py, with the actions of a review."""

    def admin_page(self):
        return self.page(ADMIN)

    def ask(self, time, who="both", question="What happened?", share=()):
        """The admin's question. `share` has the ids of the photos that the side can open."""
        self.go_to(time)
        return self.do("/admin/1/ask", ADMIN, who=who, question=question, share=[str(photo) for photo in share])

    def decide(self, time=None, action="settle", **decision):
        """The admin's decision about one problem. `solve`: the rental goes on. `settle`: the deposit is shared too.

        `owner=` or `borrower=` accepts or rejects the open complaint of this side, and `amount` is the owner's part.
        `returned` says if the book came back, with its own reason.
        """
        if time:
            self.go_to(time)
        for role in ("owner", "borrower"):
            if role in decision:
                decision["result"] = decision.pop(role)
                decision["complaint"] = [item.id for item in self.complaints if item.role == role and not item.result][-1]
        return self.do("/admin/1/decide", ADMIN, action=action, **decision)

    def answer(self, role="borrower", text="My answer", photos=(), time=None):
        if time:
            self.go_to(time)
        return self.do(f"/review/answer/{role}", OWNER if role == "owner" else BORROWER, photos, answer=text)

    def ask_and_answer(self, time, *roles, **answer):
        """The admin asks each side, and it answers at once."""
        for role in roles:
            self.ask(time, role)
            page = self.answer(role, **answer)
        return page

    def borrower_complains(self, time="2027-01-05T10:00", text="Some pages are missing"):
        self.go_to(time)
        return self.do("/complaint/borrower", BORROWER, kind="Other", complaint=text)

    def complain_with(self, photos, time="2027-01-09T15:00", text="10 pages are torn"):
        return self.complain(time, text=text, photos=photos, received=True)

    @property
    def requests(self):
        with database.open_database(self.path) as db:
            return [item for review in database.get_reviews(db, 1) for item in database.get_requests(db, review.id)]

    @property
    def complaints(self):
        with database.open_database(self.path) as db:
            return database.get_complaints(db, 1)

    @property
    def answers(self):
        return [item.answer for item in self.requests if item.answer]

    @property
    def is_successful(self):
        return rule_is_successful(self.rental, self.complaints)

    # The starting points that the tests share

    def t14(self):
        self.start()
        self.report()
        return self.complain(received=True)

    def t16(self):
        self.start()
        self.report()
        self.go_to("2027-01-11T10:00")

    def t17(self):
        self.start()
        self.go_to("2027-01-13T00:00")

    def t18(self):
        self.t17()
        return self.complain("2027-01-14T10:00", "Book not returned", "The book was not returned")

    def t26_complaint(self):
        self.start()
        self.report()
        self.complain(kind="Book not returned", text="I did not receive the book")

    def t45(self):
        self.pay()
        self.owner_confirms()
        self.go_to("2027-01-05T09:30")

    def t46(self):
        self.pay()
        self.owner_confirms()
        self.go_to("2027-01-03T20:00")
        self.do("/pickup/no-book", BORROWER)

    def with_note(self):
        """The start of T82 to T86."""
        self.pay()
        self.owner_confirms()
        self.go_to("2027-01-03T10:00")
        self.do("/pickup/note", BORROWER, note="The cover is torn")
        self.go_to("2027-01-05T09:30")
        self.ask("2027-01-05T10:00")

    def t84(self):
        self.with_note()
        self.answer("borrower", "I have the book, but the cover is torn")
        self.answer("owner", "It was not torn")
        self.decide(
            "2027-01-07T10:00",
            pickup="yes",
            reason="Both sides say that the borrower has the book",
            description="not proven",
            description_reason="There is no evidence about the cover",
        )

    def t85_complaint(self, photos=()):
        self.t84()
        self.report("2027-01-13T10:00")
        self.complain_with(photos, "2027-01-13T15:00", "The cover is torn")
        self.ask_and_answer("2027-01-13T16:00", "borrower", text="It was torn at the pickup")


@pytest.fixture
def site(tmp_path):
    return ReviewSite(tmp_path)


def in_review(site, *reasons):
    """The review is open for these reasons, both sides see M7, and no money moved.

    The admin sees every reason. A side sees Complaint only if it sent one that is still open.
    """
    if not held(site.rental):
        return False
    senders = [item.role for item in site.complaints if item.result is None]
    for role, page in (("owner", site.page(OWNER)), ("borrower", site.page(BORROWER)), ("admin", site.admin_page())):
        seen = {reason for reason in reasons if reason != "Complaint" or role == "admin" or role in senders}
        shown = [set(filter(None, label.removeprefix("In review").removeprefix(": ").split(", "))) for label in labels(page)]
        if seen not in shown or (role != "admin" and M7 not in page):
            return False
    return True


def goes_on(site, status, end_date="2027-01-10"):
    """No open review, the rental has this status, and the whole deposit is held."""
    rental = site.rental
    return (
        (rental.rental_status, rental.end_date) == (status, date.fromisoformat(end_date))
        and held(rental)
        and not labels(site.page(OWNER))
        and not labels(site.page(BORROWER))
    )


def settled(site, owner, borrower):
    rental = site.rental
    return (
        (rental.rental_status, rental.deposit_status) == ("closed", "settled")
        and (rental.paid_to_owner, rental.returned_to_borrower) == (owner, borrower)
        and owner + borrower == rental.deposit
    )


def closed_with(site, owner, borrower):
    """The deposit was shared like this, and both sides see M9."""
    text = f"The review is closed. Owner gets {owner}₪. Borrower gets {borrower}₪."
    return settled(site, owner, borrower) and text in site.page(OWNER) and text in site.page(BORROWER)


# Starting a review

def test_T14_owner_complaint(site):
    site.t14()
    assert in_review(site, "Complaint")


def test_T15_borrower_complaint(site):
    site.start()
    site.report()
    site.borrower_complains("2027-01-10T10:00", "The owner has the book but does not confirm")
    assert in_review(site, "Complaint")


def test_T16_owner_does_not_answer(site):
    site.t16()
    assert in_review(site, "Not confirmed")
    assert M10 in site.page(OWNER) and M10 not in site.page(BORROWER)


def test_T17_no_return_report(site):
    site.start()
    site.go_to("2027-01-12T23:00")
    assert site.rental.rental_status == "with the borrower"
    site.go_to("2027-01-13T00:00")
    assert in_review(site, "Not reported")
    assert M11 in site.page(BORROWER) and M14 in site.page(OWNER)


def test_T18_complaint_in_a_not_reported_review(site):
    site.t18()
    assert in_review(site, "Complaint", "Not reported")


# The admin's decision

def test_T19_no_chance_to_respond(site):
    site.t18()
    page = site.decide("2027-01-14T10:05", "solve", owner="accepted", reason="The book is missing")
    assert errors_on(page) == [M13]
    assert in_review(site, "Complaint", "Not reported")


def test_T20_only_spaces_as_the_reason(site):
    site.t18()
    site.ask_and_answer("2027-01-14T12:00", "borrower")
    assert errors_on(site.decide(action="solve", owner="accepted", reason="   ")) == [M13]
    assert in_review(site, "Complaint", "Not reported")


def t21(site):
    """The admin accepts that the book is not back, before day 14."""
    site.t18()
    site.ask("2027-01-14T12:00", "borrower")
    assert M10 in site.page(BORROWER)
    reason = "In a message on 2027-01-12, the borrower wrote that the book is still with them"
    assert errors_on(site.decide("2027-01-16T11:00", "solve", owner="accepted", reason=reason)) == [M13]
    assert errors_on(site.decide("2027-01-16T12:00", "settle", owner="accepted", reason=reason)) == [MESSAGES["M36"]]
    site.decide(action="solve", owner="accepted", reason=reason)


def test_T21_no_answer_after_48_hours(site):
    t21(site)
    assert in_review(site, "Not reported")
    assert errors_on(site.decide("2027-01-24T23:00", reason="No report")) == [M13]
    assert held(site.rental)
    site.decide("2027-01-25T00:00", reason="No report, and the book did not come back")
    assert closed_with(site, 40, 0)


def test_T22_normal_wear(site):
    site.start()
    site.report()
    site.complain(text="The cover corner is slightly bent", received=True)
    site.ask_and_answer("2027-01-09T16:00", "borrower")
    site.decide(owner="rejected", reason="Normal wear")
    assert closed_with(site, 0, 40)
    assert site.is_successful


def test_T23_part_of_the_deposit(site):
    site.t14()
    site.ask_and_answer("2027-01-09T16:00", "borrower")
    site.decide(owner="accepted", amount="15", reason="The pages were fine before")
    assert closed_with(site, 15, 25)
    assert not site.is_successful


def test_T24_the_book_is_unusable(site):
    site.t14()
    site.ask_and_answer("2027-01-09T16:00", "borrower")
    site.decide(owner="accepted", amount="40", reason="The book is unusable")
    assert closed_with(site, 40, 0)


def test_T25_above_the_deposit(site):
    site.t14()
    site.ask_and_answer("2027-01-09T16:00", "borrower")
    page = site.decide(owner="accepted", amount="41", reason="Torn pages")
    assert errors_on(page) == [MESSAGES["M8"]]
    assert in_review(site, "Complaint")


def test_T26_book_not_received(site):
    site.t26_complaint()
    site.ask_and_answer("2027-01-09T16:00", "owner", "borrower")
    site.decide(owner="accepted", reason="There is no evidence of the return")
    assert closed_with(site, 40, 0)


def test_T27_photo_shows_the_return(site):
    site.t26_complaint()
    site.ask_and_answer("2027-01-09T16:00", "owner")
    site.ask_and_answer("2027-01-09T16:00", "borrower", text="Here is the handover", photos=[("handover.jpg", jpg())])
    decision = {"owner": "rejected", "reason": "The photo shows the owner with the book"}
    assert errors_on(site.decide(**decision)) == [MESSAGES["M37"]]
    site.decide(**decision, returned="yes", returned_reason="The photo shows the owner with the book")
    assert closed_with(site, 0, 40)
    assert site.is_successful


def test_T28_complaint_too_early(site):
    site.start()
    page = site.complain("2027-01-12T10:00", "Book not returned", "The book was not returned")
    assert errors_on(page) == [M12]
    assert site.reviews == [] and held(site.rental)


# Closing a review with no complaint

def test_T29_owner_confirms_in_the_review(site):
    site.t16()
    site.confirm("2027-01-12T09:00")
    assert closed_with(site, 0, 40)
    assert not site.is_successful


def test_T30_too_early_to_close(site):
    site.t16()
    assert errors_on(site.decide("2027-01-12T10:00", reason="No answer")) == [M13]
    assert in_review(site, "Not confirmed")


def test_T31_owner_time_is_over(site):
    site.t16()
    site.decide("2027-01-13T10:00", reason="The owner did not answer")
    assert closed_with(site, 0, 40)


def test_T32_after_day_14(site):
    site.t17()
    site.decide("2027-01-24T23:00", reason="No report")
    assert in_review(site, "Not reported")
    site.decide("2027-01-25T00:00", reason="No report")
    assert closed_with(site, 40, 0)


def test_T33_late_report(site):
    site.t17()
    site.report("2027-01-23T10:00")
    assert M10 in site.page(OWNER)
    site.decide("2027-01-25T09:00", reason="No answer")
    assert in_review(site, "Not reported")


def test_T34_owner_time_after_a_late_report(site):
    site.t17()
    site.report("2027-01-23T10:00")
    site.decide("2027-01-25T10:00", reason="The owner did not answer")
    assert closed_with(site, 0, 40)


def test_T35_complaint_after_a_late_report(site):
    site.t17()
    site.report("2027-01-23T10:00")
    site.complain("2027-01-24T10:00", "Book not returned", "I did not receive the book")
    site.go_to("2027-01-25T10:00")
    assert in_review(site, "Complaint")


def test_T36_owner_confirms_without_a_report(site):
    site.t17()
    site.confirm("2027-01-15T10:00")
    assert goes_on(site, "received by the owner")
    site.go_to("2027-01-25T00:00")
    assert settled(site, 0, 40)
    assert not site.is_successful


# After the review

def test_T37_a_closed_review_is_final(site):
    site.t16()
    site.decide("2027-01-13T10:00", reason="The owner did not answer")
    assert errors_on(site.complain("2027-01-13T11:00")) == [MESSAGES["M6"]]
    assert closed_with(site, 0, 40)


# When the pickup is not confirmed

def test_T45_borrower_does_not_answer(site):
    site.t45()
    assert in_review(site, "Pickup not confirmed")
    assert site.rental.fee_status == "waiting"


def test_T46_borrower_did_not_get_the_book(site):
    site.t46()
    assert in_review(site, "Pickup not confirmed")
    assert site.rental.fee_status == "waiting"


def started(site, time, end_date):
    rental = site.rental
    return (
        (rental.rental_status, rental.start_time) == ("with the borrower", datetime.fromisoformat(time))
        and rental.end_date == date.fromisoformat(end_date)
        and all(M23.replace("{date}", end_date) in site.page(user) for user in (OWNER, BORROWER))
        and held(rental)
    )


def t47(site):
    site.t45()
    site.go_to("2027-01-06T10:00")
    site.do("/pickup/borrower", BORROWER)


def test_T47_borrower_confirms_in_the_review(site):
    t47(site)
    assert started(site, "2027-01-06T10:00", "2027-01-13")


def test_T48_the_pickup_happened(site):
    site.t46()
    site.ask("2027-01-04T10:00")
    site.answer("owner", "On 2027-01-03 at 11:00 the borrower wrote to me: thank you for the book")
    site.decide("2027-01-06T10:00", pickup="yes", reason="The borrower's message shows it")
    assert started(site, "2027-01-06T10:00", "2027-01-13")


def test_T49_no_evidence_of_the_pickup(site):
    site.t45()
    site.ask("2027-01-05T10:00")
    site.decide("2027-01-07T10:00", pickup="no", reason="No evidence of the pickup")
    rental = site.rental
    assert (rental.rental_status, rental.fee_status, rental.start_time) == ("cancelled", "returned", None)
    assert (rental.returned_to_borrower, rental.paid_to_owner) == (40, 0)
    assert all(MESSAGES["M21"] in site.page(user) for user in (OWNER, BORROWER))


@pytest.mark.parametrize("pickup", ["yes", "no"])
def test_T50_too_early_to_decide(site, pickup):
    site.t46()
    site.ask("2027-01-04T10:00")
    assert errors_on(site.decide("2027-01-04T11:00", pickup=pickup, reason="No answer")) == [M13]
    assert in_review(site, "Pickup not confirmed")
    assert site.rental.fee_status == "waiting"


def test_T51_a_new_review_after_a_pickup_review(site):
    t47(site)
    site.report("2027-01-12T10:00")
    site.complain("2027-01-12T15:00")
    assert in_review(site, "Complaint")
    assert len(site.reviews) == 2


# The admin's list

def test_T52_the_list(site):
    assert "There are no open reviews." in site.admin_page()
    site.t14()
    site.ask("2027-01-09T16:00", "borrower", "Were the pages torn?")
    the_list, details = site.admin_page().split("</table>", 1)
    assert "Introduction to Statistics" in the_list and "Complaint" in the_list
    assert "Omar" in the_list and "2027-01-11 at 16:00" in the_list
    assert "40₪, held" in the_list
    assert "10 pages are torn" not in the_list
    assert "“10 pages are torn”" in details and "Damage" in details
    assert "“Were the pages torn?”" in details


def t57(site):
    site.start()
    site.report(photos=[("return.jpg", jpg())])
    site.complain_with([("torn.jpg", jpg())])


def test_T57_old_and_new_photos(site):
    t57(site)
    page = site.admin_page()
    assert [photo["place"] for photo in site.rows("photo")] == ["return report", "complaint"]
    assert all(f'<img src="/photos/{photo["id"]}?user={ADMIN}"' in page for photo in site.rows("photo"))


# A complaint before the rental starts

def test_T58_complaint_before_the_start(site):
    site.pay()
    site.owner_confirms()
    site.complain("2027-01-03T09:40")
    assert site.rental.rental_status == "pickup confirmed by the owner"
    assert site.complaints == []


# Photos in a review

def test_T59_two_photos_in_an_answer(site):
    site.t14()
    photos = [("old1.jpg", jpg(MB)), ("old2.png", png(MB))]
    site.ask_and_answer("2027-01-09T16:00", "borrower", text="The pages were already torn", photos=photos)
    assert site.answers == ["The pages were already torn"]
    assert len(site.rows("photo")) == 2
    for user, code in ((OWNER, 404), (BORROWER, 200), (ADMIN, 200)):
        assert all(open_photo(site, photo, user) == code for photo in site.rows("photo"))


def open_photo(site, photo, user):
    return site.browser.get(f"/photos/{photo['id']}", params={"user": user}).status_code


def test_T60_pdf_in_a_complaint(site):
    site.start()
    site.report()
    assert errors_on(site.complain_with([("notes.pdf", b"%PDF-1.7 notes")])) == [M24]
    assert site.reviews == []
    assert site.complaints == [] and site.rows("photo") == []


def test_T61_four_photos_in_an_answer(site):
    site.t14()
    photos = [(f"{number}.jpg", jpg()) for number in range(4)]
    page = site.ask_and_answer("2027-01-09T16:00", "borrower", photos=photos)
    assert errors_on(page) == [M24]
    assert site.answers == [] and site.rows("photo") == []


def test_T62_who_can_open_a_photo(site):
    t57(site)
    photo = site.rows("photo")[0]
    assert [open_photo(site, photo, user) for user in (OWNER, BORROWER, ADMIN)] == [200, 200, 200]
    assert open_photo(site, photo, OTHER_BORROWER) == 404


# The owner's time to complain

def test_T72_47_hours_after_the_request(site):
    site.t16()
    site.complain("2027-01-13T09:00")
    assert in_review(site, "Complaint")


def test_T73_48_hours_after_the_request(site):
    site.t16()
    assert errors_on(site.complain("2027-01-13T10:00")) == [M28]
    assert in_review(site, "Not confirmed")


def test_T74_after_day_14(site):
    site.t17()
    page = site.complain("2027-01-25T09:00", "Book not returned", "The book was not returned")
    assert errors_on(page) == [M28]
    assert in_review(site, "Not reported")


def test_T75_48_hours_after_a_late_report(site):
    site.t17()
    site.report("2027-01-23T10:00")
    page = site.complain("2027-01-25T10:00", "Book not returned", "I did not receive the book")
    assert errors_on(page) == [M28]
    assert in_review(site, "Not reported")


def test_T76_damage_complaint_too_early(site):
    site.start()
    assert errors_on(site.complain("2027-01-08T10:00")) == [M12]
    assert site.reviews == []


def test_T80_complaint_after_day_14_and_a_late_report(site):
    site.t17()
    site.report("2027-01-23T10:00")
    assert M10 in site.page(OWNER) and "answer by 2027-01-25 at 10:00" in site.page(OWNER)
    site.decide("2027-01-25T08:00", reason="No answer")
    assert in_review(site, "Not reported")
    site.complain("2027-01-25T09:00", "Book not returned", "I did not receive the book")
    assert in_review(site, "Complaint")


# Other cases

def test_T77_a_correction_does_not_give_more_time(site):
    site.pay()
    site.owner_confirms()
    site.go_to("2027-01-04T10:00")
    site.do("/pickup/note", BORROWER, note="The cover is torn")
    site.go_to("2027-01-05T09:00")
    site.do("/pickup/correct", OWNER, description="good, the cover is torn")
    assert site.rental.rental_status == "pickup confirmed by the owner"
    site.go_to("2027-01-05T09:30")
    assert in_review(site, "Pickup not confirmed")


@pytest.mark.parametrize("compensation", ["15.5", "0", "-5"])
def test_T78_wrong_compensation(site, compensation):
    site.t14()
    site.ask_and_answer("2027-01-09T16:00", "borrower")
    page = site.decide(owner="accepted", amount=compensation, reason="Torn pages")
    assert errors_on(page) == [MESSAGES["M2"]]
    assert in_review(site, "Complaint")


def test_T79_counts_in_the_month_when_it_closes(site):
    site.go_to("2027-01-23T09:00")
    site.set_amounts()
    site.do("/pay", BORROWER)
    site.owner_confirms("2027-01-23T09:30")
    site.borrower_confirms("2027-01-23T10:00")
    site.report("2027-01-30T10:00")
    site.complain("2027-01-30T15:00", text="The cover corner is slightly bent", received=True)
    site.ask_and_answer("2027-01-30T16:00", "borrower")
    site.decide("2027-02-03T10:00", owner="rejected", reason="Normal wear")
    assert closed_with(site, 0, 40)
    assert site.is_successful
    assert (site.rental.closed_time.year, site.rental.closed_time.month) == (2027, 2)


def borrower_complaint(site):
    """T15, then the owner confirms the return and both sides respond."""
    site.start()
    site.report()
    site.borrower_complains("2027-01-10T10:00", "The owner has the book but does not confirm")
    site.confirm("2027-01-10T10:30")
    site.ask_and_answer("2027-01-10T11:00", "owner", "borrower")


@pytest.mark.parametrize("amount, code", [("", "M29"), ("-5", "M29"), ("15.5", "M29"), ("41", "M8")])
def test_T87_wrong_amount_for_the_type_other(site, amount, code):
    borrower_complaint(site)
    page = site.decide(borrower="accepted", amount=amount, reason="The evidence shows it")
    assert errors_on(page) == [MESSAGES[code]]
    assert in_review(site, "Complaint")


@pytest.mark.parametrize("amount", [0, 15, 40])
def test_T87_the_admin_shares_the_deposit(site, amount):
    borrower_complaint(site)
    site.decide(borrower="accepted", amount=str(amount), reason="The evidence shows it")
    assert closed_with(site, amount, 40 - amount)


# The sides do not agree on the description

def t82_decision(site, description_reason):
    site.with_note()
    site.answer("borrower", "On 2027-01-03 the owner wrote: Sorry, I forgot about the torn cover")
    return site.decide(
        "2027-01-07T10:00",
        pickup="yes",
        reason="The borrower has the book",
        description="borrower",
        description_reason=description_reason,
    )


def test_T82_the_borrower_is_right(site):
    t82_decision(site, "The owner's message shows it")
    assert started(site, "2027-01-07T10:00", "2027-01-14")
    assert site.rental.description == "The cover is torn"
    assert all("“The cover is torn”" in site.page(user) for user in (OWNER, BORROWER))
    assert [row["text"] for row in site.rows("description")] == ["good, no marks", "The cover is torn"]


def test_T83_no_reason_for_the_description(site):
    assert errors_on(t82_decision(site, "   ")) == [M13]
    assert in_review(site, "Pickup not confirmed")
    assert site.rental.start_time is None


def shows_not_proven(page):
    return all(text in page for text in ("“good, no marks”", "“The cover is torn”", "Not proven."))


def test_T84_not_proven(site):
    site.t84()
    assert started(site, "2027-01-07T10:00", "2027-01-14")
    assert site.rental.description_status == "not proven"
    assert all(shows_not_proven(site.page(user)) for user in (OWNER, BORROWER))
    assert shows_not_proven(admin_rental_page(site))
    assert [row["text"] for row in site.rows("description")] == ["good, no marks", "The cover is torn"]


def admin_rental_page(site):
    """The admin can still open a rental after its review closed."""
    return unescape(site.browser.get("/admin", params={"rental": 1}).text)


def test_T85_damage_that_is_not_proven(site):
    site.t85_complaint()
    assert shows_not_proven(site.admin_page())
    site.decide(owner="rejected", reason="The cover at the pickup was not proven")
    assert closed_with(site, 0, 40)


def test_T86_new_evidence_from_the_pickup(site):
    site.t85_complaint([("before.jpg", jpg())])
    site.decide(owner="accepted", amount="10", reason="The photo shows a whole cover at the pickup")
    assert closed_with(site, 10, 30)


# More checks that are not in tests-002.md. Each one names the AC that it supports, or says that it is extra

def test_R9_only_the_admin_decides_and_asks(site):
    """Extra technical check for R9. No AC says it on its own."""
    site.t14()
    site.ask_and_answer("2027-01-09T16:00", "borrower")
    for user in (OWNER, BORROWER):
        site.do("/admin/1/decide", user, action="settle", complaint=site.complaints[0].id, result="rejected", reason="Mine")
        site.do("/admin/1/ask", user, who="both", question="Mine?")
    assert in_review(site, "Complaint")
    assert len(site.answers) == 1


def test_R9_owner_gets_a_chance_before_a_borrower_complaint_is_accepted(site):
    """Supports AC13: no decision before the owner can respond."""
    site.start()
    site.report()
    site.borrower_complains("2027-01-09T11:00", "The owner has the book but does not confirm")
    site.confirm("2027-01-09T12:00")
    decision = {"borrower": "accepted", "amount": "0", "reason": "The photo shows it"}
    assert errors_on(site.decide(**decision)) == [M13]
    site.ask_and_answer("2027-01-09T13:00", "owner", text="I have it")
    site.decide(**decision)
    assert closed_with(site, 0, 40)


def test_R27_a_shared_photo_does_not_name_the_complaint(site):
    """Supports AC73 and AC74: the caption of a shared photo does not say that there is a complaint."""
    t57(site)
    site.ask("2027-01-09T16:00", "borrower", "Were these pages torn?", share=[site.rows("photo")[1]["id"]])
    page = site.page(BORROWER)
    assert "Shared by the admin" in page and "Lina, complaint" not in page


def test_R15_a_second_click_on_close_changes_nothing(site):
    """Supports AC25: the decision of a closed review does not change."""
    site.t14()
    site.ask_and_answer("2027-01-09T16:00", "borrower")
    site.decide(owner="accepted", amount="15", reason="Torn pages")
    site.do("/admin/1/decide", ADMIN, action="settle", complaint=site.complaints[0].id, result="rejected", reason="Changed my mind")
    assert closed_with(site, 15, 25)


def test_R18_no_note_means_one_decision(site):
    """Supports AC34: without a note, only the decision about the pickup is needed."""
    site.t45()
    assert "Which description does the evidence support?" not in site.admin_page()


def test_admin_page_for_a_rental_that_does_not_exist(site):
    """Extra technical check. It is not part of an AC."""
    assert site.browser.get("/admin", params={"rental": 9}).status_code == 200
    assert site.browser.post("/admin/9/decide", data={"user": ADMIN}).status_code == 404


def test_admin_does_not_see_the_buttons_of_the_sides(site):
    """Extra technical check for docs/DESIGN.md: nobody sees a button that they cannot use."""
    t47(site)
    assert "I returned the book" not in admin_rental_page(site)
    site.report("2027-01-12T10:00")
    page = admin_rental_page(site)
    assert "I received the book" not in page and "Send a complaint" not in page


def test_everyone_sees_the_reason_of_the_decision(site):
    """Supports AC13 and AC75: a refused decision keeps the text, and both sides see the final reason."""
    site.t14()
    site.ask("2027-01-09T16:00", "borrower", "Do you have an old photo?")
    assert "“Do you have an old photo?”" in site.page(BORROWER)

    page = site.decide(owner="accepted", amount="15", reason="Torn pages")
    assert "Omar did not respond yet." in page and "until 2027-01-11 at 16:00" in page
    assert ">Torn pages</textarea>" in page

    site.answer()
    site.decide(owner="accepted", amount="15", reason="Torn pages")
    assert all("“Torn pages”" in site.page(user) for user in (OWNER, BORROWER, ADMIN))


# The rules of 2026-12-28

# A complaint while the rental goes on

def test_T95_reminders_with_an_open_complaint(site):
    site.start()
    site.borrower_complains()
    assert in_review(site, "Complaint")
    site.go_to("2027-01-13T00:00")
    assert in_review(site, "Complaint", "Not reported")
    assert M11 in site.page(BORROWER) and M14 in site.page(OWNER)
    assert len(site.reviews) == 1
    assert site.rental.end_date == date(2027, 1, 10)


def solved_complaint(site):
    """The borrower complains on day 2 of the rental, and the admin solves it with no amount."""
    site.start()
    site.borrower_complains()
    site.decide("2027-01-05T12:00", "solve", borrower="rejected", reason="The pages are there")


def test_T96_solved_while_the_borrower_has_the_book(site):
    solved_complaint(site)
    assert goes_on(site, "with the borrower")
    assert all(MESSAGES["M32"] in site.page(user) for user in (OWNER, BORROWER))


def test_T97_no_settlement_while_the_borrower_has_the_book(site):
    site.start()
    site.borrower_complains()
    site.ask_and_answer("2027-01-05T11:00", "owner")
    page = site.decide(borrower="accepted", amount="0", reason="The owner agrees")
    assert errors_on(page) == [MESSAGES["M36"]]
    assert in_review(site, "Complaint")


def test_T98_a_later_problem_starts_a_new_review(site):
    solved_complaint(site)
    before, first_review = site.complaints[0], site.reviews[0]
    site.complain("2027-01-14T10:00", "Book not returned", "The book was not returned")
    assert in_review(site, "Complaint", "Not reported")
    assert len(site.reviews) == 2
    assert (site.complaints[0], site.reviews[0]) == (before, first_review)
    site.do("/admin/1/decide", ADMIN, action="solve", complaint=before.id, result="accepted", amount="40", reason="Again")
    assert (site.complaints[0], site.reviews[0]) == (before, first_review)
    assert held(site.rental)


def saved_amount(site):
    """No return report. The admin accepts 15 for a damage complaint on 2027-01-14."""
    site.t17()
    site.complain("2027-01-14T10:00")
    site.ask_and_answer("2027-01-14T11:00", "borrower")
    site.decide(action="solve", owner="accepted", amount="15", reason="Torn pages")


def test_T99_a_saved_amount_waits_for_the_settlement(site):
    saved_amount(site)
    assert in_review(site, "Not reported")
    site.report("2027-01-15T10:00")
    site.confirm("2027-01-15T12:00")
    rental = site.rental
    assert held(rental) and rental.rental_status != "closed"
    site.go_to("2027-01-26T00:00")
    assert held(site.rental)
    assert "Introduction to Statistics" in site.admin_page().split("</table>")[0]
    assert errors_on(site.decide(reason="   ")) == [M13]
    site.decide(reason="The saved amount for the torn pages")
    assert settled(site, 15, 25)


def test_T100_all_the_amounts_together(site):
    saved_amount(site)
    site.complain("2027-01-15T10:00", text="The cover is gone")
    site.ask_and_answer("2027-01-15T11:00", "borrower")
    page = site.decide(action="solve", owner="accepted", amount="26", reason="No cover")
    assert errors_on(page) == [MESSAGES["M8"]]
    site.decide(action="solve", owner="accepted", amount="25", reason="No cover")
    assert [item.result for item in site.complaints] == ["accepted", "accepted"]
    assert held(site.rental)


def test_T101_two_open_complaints(site):
    site.start()
    site.borrower_complains()
    site.report()
    site.complain(received=True)
    site.ask_and_answer("2027-01-09T16:00", "borrower")
    page = site.decide(owner="accepted", amount="15", reason="Torn pages")
    assert errors_on(page) == [MESSAGES["M36"]]
    site.decide(action="solve", owner="accepted", amount="15", reason="Torn pages")
    assert in_review(site, "Complaint")
    assert [item.result for item in site.complaints] == [None, "accepted"]


def test_T102_a_new_question_starts_new_48_hours(site):
    site.t14()
    site.ask_and_answer("2027-01-09T16:00", "borrower")
    site.ask("2027-01-09T18:00", "borrower", "Do you have a photo?")
    decision = {"owner": "accepted", "amount": "15", "reason": "Torn pages"}
    assert errors_on(site.decide("2027-01-11T17:00", **decision)) == [M13]
    site.decide("2027-01-11T18:00", **decision)
    assert closed_with(site, 15, 25)


def test_T103_an_empty_question(site):
    site.t14()
    assert errors_on(site.ask("2027-01-09T16:00", "borrower", "   ")) == [MESSAGES["M35"]]
    assert site.requests == []


def test_T104_only_one_side_answered(site):
    site.t26_complaint()
    site.ask("2027-01-09T16:00")
    site.answer("borrower")
    page = site.decide("2027-01-10T16:00", owner="accepted", reason="No evidence of the return")
    assert errors_on(page) == [M13]
    assert in_review(site, "Complaint")


@pytest.mark.parametrize("sender", ["owner", "borrower"])
def test_T105_the_same_harm_gets_no_money(site, sender):
    site.t17()
    site.complain("2027-01-14T10:00")
    site.ask_and_answer("2027-01-14T11:00", "borrower")
    site.decide(action="solve", owner="rejected", reason="Only normal wear")
    if sender == "owner":
        site.complain("2027-01-15T10:00", "Other", "I want money for the pages")
    else:
        site.borrower_complains("2027-01-15T10:00")
    site.ask_and_answer("2027-01-15T11:00", "owner", "borrower")
    form = site.admin_page().split("Your decision", 1)[1]
    assert "Damage" in form and "“Only normal wear”" in form

    decision = {"action": "solve", sender: "accepted", "amount": "10"}
    assert errors_on(site.decide(**decision, reason="  ", same_harm="no")) == [M13]
    for answer in ({}, {"same_harm": "yes"}):
        assert errors_on(site.decide(**decision, reason="The pages are torn", **answer)) == [MESSAGES["M38"]]
    assert site.complaints[-1].result is None and held(site.rental)
    site.decide(**decision, reason="A drawing on the cover, not the pages", same_harm="no")
    assert (site.complaints[-1].result, site.complaints[-1].amount) == ("accepted", 10)
    assert held(site.rental)


# Accepting that the book is not back is not the end

def test_T106_the_book_comes_back_after_an_accepted_complaint(site):
    t21(site)
    site.report("2027-01-23T10:00")
    assert M10 in site.page(OWNER)
    site.confirm("2027-01-24T10:00")
    assert closed_with(site, 0, 40)


def test_T107_the_owner_does_not_answer_the_new_report(site):
    t21(site)
    site.report("2027-01-23T10:00")
    assert errors_on(site.decide("2027-01-25T09:00", reason="No answer")) == [M13]
    old = {"returned": "no", "returned_reason": "On 2027-01-16 the book was still with the borrower"}
    assert errors_on(site.decide("2027-01-25T10:00", reason="No answer", **old)) == [MESSAGES["M39"]]
    assert held(site.rental)
    site.decide(reason="The owner did not answer")
    assert closed_with(site, 0, 40)


def test_T129_new_evidence_after_the_new_report(site):
    t21(site)
    site.report("2027-01-23T10:00")
    site.ask_and_answer("2027-01-23T12:00", "borrower", text="I sent the report by mistake. The book is still here")
    decision = {"reason": "The book did not come back", "returned": "no"}
    assert errors_on(site.decide("2027-01-25T10:00", **decision, returned_reason="  ")) == [MESSAGES["M37"]]
    site.decide(**decision, returned_reason="The borrower wrote it on 2027-01-23")
    assert closed_with(site, 40, 0)


def test_T108_a_new_complaint_after_the_new_report(site):
    t21(site)
    site.report("2027-01-24T23:59")
    site.complain("2027-01-26T23:00", "Book not returned", "I did not receive the book")
    assert in_review(site, "Complaint")
    assert [item.result for item in site.complaints] == ["accepted", None]


def test_T109_damage_is_not_proof_of_the_return(site):
    site.start()
    site.report()
    site.complain()
    site.ask_and_answer("2027-01-09T16:00", "owner", "borrower")
    page = site.decide(owner="rejected", reason="Normal wear")
    assert errors_on(page) == [MESSAGES["M37"]]
    assert in_review(site, "Complaint")


def test_T110_the_saved_amount_is_part_of_the_full_deposit(site):
    saved_amount(site)
    site.decide("2027-01-25T00:00", reason="No report, and the book did not come back")
    assert closed_with(site, 40, 0)


# The last day for the return report

def test_T111_report_in_the_last_minute(site):
    site.t17()
    assert errors_on(site.report("2027-01-24T23:59")) == []
    assert site.rental.report_time == datetime(2027, 1, 24, 23, 59)
    assert errors_on(site.decide("2027-01-26T23:58", reason="No answer")) == [M13]
    site.decide("2027-01-26T23:59", reason="The owner did not answer")
    assert closed_with(site, 0, 40)


def test_T112_report_one_minute_too_late(site):
    site.t17()
    page = site.report("2027-01-25T00:00")
    assert MESSAGES["M31"] in page
    assert site.rental.report_time is None
    assert in_review(site, "Not reported")


def test_T113_an_old_answer_is_not_an_answer_to_the_report(site):
    site.start()
    site.borrower_complains()
    site.ask_and_answer("2027-01-05T11:00", "owner")
    site.report()
    page = site.decide("2027-01-10T10:00", borrower="rejected", reason="The pages are there")
    assert errors_on(page) == [MESSAGES["M36"]]
    site.go_to("2027-01-11T10:00")
    assert in_review(site, "Complaint", "Not confirmed")
    assert M10 in site.page(OWNER) and "2027-01-13 at 10:00" in site.page(OWNER)


# The owner confirms with no return report

def owner_has_the_book(site):
    site.start()
    site.confirm("2027-01-08T10:00")


def test_T114_the_owner_confirms_first(site):
    owner_has_the_book(site)
    assert goes_on(site, "received by the owner")
    assert MESSAGES["M33"] in site.page(BORROWER) and MESSAGES["M34"] in site.page(OWNER)
    site.go_to("2027-01-13T00:00")
    assert goes_on(site, "received by the owner")
    assert "Late." not in site.page(BORROWER)
    assert errors_on(site.complain("2027-01-13T10:00")) == [M28]


def test_T115_then_the_borrower_reports(site):
    owner_has_the_book(site)
    site.report("2027-01-09T10:00")
    assert settled(site, 0, 40)
    assert site.rental.closed_time == datetime(2027, 1, 9, 10)
    assert MESSAGES["M3"] in site.page(BORROWER)


def test_T116_no_report_until_day_14_is_over(site):
    owner_has_the_book(site)
    site.go_to("2027-01-24T23:59")
    assert held(site.rental)
    site.go_to("2027-01-25T00:00")
    assert settled(site, 0, 40)
    assert site.rental.closed_time == datetime(2027, 1, 25)


def test_T117_day_14_with_an_open_complaint(site):
    owner_has_the_book(site)
    site.borrower_complains("2027-01-24T10:00")
    site.go_to("2027-01-25T00:00")
    assert in_review(site, "Complaint")
    site.decide("2027-01-25T10:00", "solve", borrower="rejected", reason="The pages are there")
    assert closed_with(site, 0, 40)


def test_T118_confirmed_return_with_an_open_complaint(site):
    site.start()
    site.borrower_complains()
    site.report()
    site.confirm("2027-01-09T12:00")
    assert in_review(site, "Complaint")
    site.decide(action="solve", borrower="rejected", reason="The pages are there")
    assert closed_with(site, 0, 40)


def test_T119_the_last_complaint_does_not_delete_a_saved_amount(site):
    saved_amount(site)
    site.borrower_complains("2027-01-15T09:00")
    site.report("2027-01-15T10:00")
    site.confirm("2027-01-15T12:00")
    site.decide(action="solve", borrower="rejected", reason="The pages are there")
    assert held(site.rental)
    site.decide(reason="The saved amount for the torn pages")
    assert settled(site, 15, 25)


def test_T120_evidence_with_no_report(site):
    site.t17()
    photos = [("handover.jpg", jpg())]
    site.ask_and_answer("2027-01-24T10:00", "borrower", text="I gave it back on 2027-01-10", photos=photos)
    site.ask_and_answer("2027-01-24T11:00", "owner")
    decision = {"reason": "The book came back", "returned": "yes"}
    assert errors_on(site.decide("2027-01-25T00:00", **decision, returned_reason="  ")) == [MESSAGES["M37"]]
    site.decide(**decision, returned_reason="The photo shows the owner with the book")
    assert closed_with(site, 0, 40)


def test_T121_borrower_complaint_after_day_14(site):
    site.t17()
    page = site.borrower_complains("2027-01-25T00:00")
    assert errors_on(page) == [M28]
    assert site.complaints == []


# The description review

def disagree(site):
    site.pay()
    site.owner_confirms()
    site.disagree()


@pytest.mark.parametrize("choice, text", [("borrower", "The cover is torn"), ("owner", "good, no marks")])
def test_T122_the_admin_adopts_a_description(site, choice, text):
    disagree(site)
    decision = {"description": choice, "description_reason": "The photo shows it"}
    assert errors_on(site.decide("2027-01-03T11:00", "solve", **decision)) == [M13]
    site.ask_and_answer("2027-01-03T12:00", "owner", "borrower")
    site.decide(action="solve", **decision)
    assert goes_on(site, "with the borrower")
    assert site.rental.description == text
    assert [row["text"] for row in site.rows("description")] == ["good, no marks", "The cover is torn"]


def test_T123_not_proven_needs_both_sides_and_a_reason(site):
    disagree(site)
    decision = {"action": "solve", "description": "not proven"}
    site.ask("2027-01-03T12:00")
    site.answer("owner")
    assert errors_on(site.decide(**decision, description_reason="No photo")) == [M13]
    site.answer("borrower")
    assert errors_on(site.decide(**decision, description_reason="   ")) == [M13]
    assert in_review(site, "Description")
    site.decide(**decision, description_reason="No photo")
    assert goes_on(site, "with the borrower")
    assert all(shows_not_proven(site.page(user)) for user in (OWNER, BORROWER))


def test_T124_the_return_does_not_end_the_description_review(site):
    disagree(site)
    site.report("2027-01-09T10:00")
    site.confirm("2027-01-09T12:00")
    assert in_review(site, "Description")
    assert site.rental.description_status != "not proven"
    site.ask_and_answer("2027-01-09T13:00", "owner", "borrower")
    site.decide(action="solve", description="borrower", description_reason="The owner agrees")
    assert closed_with(site, 0, 40)


# Who sees what

def test_T125_who_can_open_a_complaint_photo(site):
    t57(site)
    photo = site.rows("photo")[1]
    link = f"/photos/{photo['id']}"
    assert [open_photo(site, photo, user) for user in (OWNER, ADMIN, BORROWER, OTHER_BORROWER)] == [200, 200, 404, 404]
    assert link not in site.page(BORROWER)
    site.ask("2027-01-09T16:00", "borrower", "Were these pages torn?", share=[photo["id"]])
    assert open_photo(site, photo, BORROWER) == 200 and link in site.page(BORROWER)
    assert open_photo(site, photo, OTHER_BORROWER) == 404


PRIVATE = ("10 pages are torn", "Damage", "sent a complaint")


def test_T126_the_other_side_does_not_see_the_complaint(site):
    site.t14()
    page = site.page(BORROWER)
    assert M7 in page and labels(page) == ["In review"]
    assert not any(text in page for text in PRIVATE)
    assert "10 pages are torn" in site.page(OWNER) and "10 pages are torn" in site.admin_page()


def test_T127_only_the_asked_side_sees_the_question(site):
    site.t14()
    site.answer("borrower", "Nobody asked me")
    assert site.answers == []
    site.ask("2027-01-09T16:00", "borrower", "Were the pages torn at the pickup?")
    page = site.page(BORROWER)
    assert "Were the pages torn at the pickup?" in page and M10 in page and "2027-01-11 at 16:00" in page
    site.answer("borrower", "They were already torn")
    page = site.page(OWNER)
    assert "Were the pages torn" not in page and "They were already torn" not in page
    assert "asked Omar" not in page and "Omar answered" not in page
    assert "They were already torn" in site.page(BORROWER) and "They were already torn" in site.admin_page()


def test_T128_after_the_settlement(site):
    site.t14()
    site.ask_and_answer("2027-01-09T16:00", "borrower", text="They were already torn")
    site.decide(owner="accepted", amount="15", reason="The pages were fine before")
    assert closed_with(site, 15, 25)
    owner, borrower = site.page(OWNER), site.page(BORROWER)
    assert all("“The pages were fine before”" in page for page in (owner, borrower))
    assert "They were already torn" not in owner
    assert not any(text in borrower for text in PRIVATE)


# Solving the last complaint does not settle the deposit by itself

def test_T130_the_last_complaint_before_the_return_is_over(site):
    site.t17()
    site.complain("2027-01-14T10:00", "Book not returned", "The book was not returned")
    site.ask_and_answer("2027-01-14T11:00", "owner", "borrower")
    decision = {"owner": "rejected", "reason": "The borrower still has time to return it"}
    page = site.decide(action="settle", **decision, returned="no", returned_reason="It is not back")
    assert errors_on(page) == [MESSAGES["M36"]]
    site.decide(action="solve", **decision)
    assert site.complaints[0].result == "rejected"
    assert in_review(site, "Not reported")
    site.go_to("2027-01-24T23:59")
    assert held(site.rental)


def test_T131_the_last_complaint_after_the_return_is_over(site):
    site.start()
    site.report()
    site.complain()
    site.ask_and_answer("2027-01-09T16:00", "owner", "borrower")
    site.ask("2027-01-09T17:00", "borrower", "Do you have a photo?")
    decision = {"owner": "rejected", "reason": "Normal wear"}
    returned = {"returned": "yes", "returned_reason": "The borrower's photo shows it"}
    for action in ("solve", "settle"):
        assert errors_on(site.decide(action=action, **decision, **returned)) == [MESSAGES["M36"]]
    site.answer("borrower", "Here is the photo", [("handover.jpg", jpg())])
    assert errors_on(site.decide(action="solve", **decision, **returned)) == [MESSAGES["M37"]]
    assert in_review(site, "Complaint")
    site.decide(**decision, **returned)
    assert closed_with(site, 0, 40)


# While a question from the admin is open, the admin cannot decide anything (R9)

@pytest.mark.parametrize("sender, asked", [("owner", "borrower"), ("borrower", "owner")])
def test_T132_no_decision_for_the_side_that_was_asked(site, sender, asked):
    site.start()
    if sender == "owner":
        site.complain("2027-01-14T10:00")
    else:
        site.borrower_complains("2027-01-14T10:00")
    site.ask("2027-01-14T11:00", asked)
    decision = {"action": "solve", sender: "rejected", "reason": "No evidence"}
    assert errors_on(site.decide("2027-01-16T10:59", **decision)) == [M13]
    assert site.complaints[0].result is None and held(site.rental)
    assert "Save the decision" not in site.admin_page() and "Solve the complaint" not in site.admin_page()
    site.decide("2027-01-16T11:00", **decision)
    assert site.complaints[0].result == "rejected" and held(site.rental)


@pytest.mark.parametrize("pickup, asked", [("yes", "owner"), ("no", "borrower")])
def test_T133_no_pickup_decision_during_a_question(site, pickup, asked):
    site.t46()
    site.ask_and_answer("2027-01-04T10:00", "owner", "borrower")
    site.ask("2027-01-04T12:00", asked, "Do you have a photo?")
    decision = {"pickup": pickup, "reason": "The messages show it"}
    assert errors_on(site.decide("2027-01-04T13:00", **decision)) == [M13]
    assert in_review(site, "Pickup not confirmed")
    assert site.rental.fee_status == "waiting" and held(site.rental)
    site.answer(asked)
    site.decide(**decision)
    assert site.rental.rental_status == ("with the borrower" if pickup == "yes" else "cancelled")


@pytest.mark.parametrize("choice", ["owner", "borrower"])
def test_T134_no_description_decision_during_a_question(site, choice):
    disagree(site)
    site.ask_and_answer("2027-01-04T10:00", "owner", "borrower")
    site.ask("2027-01-04T12:00", choice, "Do you have a photo?")
    decision = {"action": "solve", "description": choice, "description_reason": "The photo shows it"}
    assert errors_on(site.decide("2027-01-04T13:00", **decision)) == [M13]
    assert in_review(site, "Description")
    site.answer(choice)
    site.decide(**decision)
    assert site.rental.description_status == "adopted by the admin" and held(site.rental)


def test_T135_a_question_holds_every_problem_in_the_review(site):
    site.start()
    site.borrower_complains("2027-01-05T10:00")
    site.borrower_complains("2027-01-05T11:00", "The cover is loose")
    site.ask("2027-01-05T12:00", "owner")
    decision = {"action": "solve", "borrower": "rejected", "reason": "Normal wear"}
    assert errors_on(site.decide("2027-01-05T13:00", **decision)) == [M13]
    assert [item.result for item in site.complaints] == [None, None]
    site.answer("owner")
    site.decide(**decision)
    site.decide(**decision)
    assert [item.result for item in site.complaints] == ["rejected", "rejected"]
    assert held(site.rental)


def test_T136_two_open_complaints_can_be_solved_one_by_one(site):
    solve, settle = "Solve the complaint, the rental goes on", "Solve and settle the deposit"
    site.start()
    site.report()
    site.complain()
    site.borrower_complains("2027-01-09T16:00")
    site.ask_and_answer("2027-01-09T17:00", "owner", "borrower")
    page = site.admin_page()
    assert "Solve the problems one by one" in page
    assert page.count(solve) == 2 and settle not in page
    site.decide(action="solve", borrower="rejected", reason="No evidence")
    assert [item.result for item in site.complaints] == [None, "rejected"]
    assert in_review(site, "Complaint") and held(site.rental)
    page = site.admin_page()
    assert settle in page and solve not in page
