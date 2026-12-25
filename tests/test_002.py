"""Runs the tests in tests/tests-002.md. Each test uses the website like a real user.

Run them from the bookloop folder: python -m pytest tests
"""

from datetime import date, datetime
from html import unescape

import pytest
from test_001 import ADMIN, BORROWER, MB, OTHER_BORROWER, OWNER, Site, errors_on, held, jpg, png

import database
from rules.rental import MESSAGES
from rules.rental import is_successful as rule_is_successful

M7, M10, M11, M12, M13, M14 = (MESSAGES[code] for code in ("M7", "M10", "M11", "M12", "M13", "M14"))
M23, M24, M28 = (MESSAGES[code] for code in ("M23", "M24", "M28"))


class ReviewSite(Site):
    """The website of test_001.py, with the actions of a review."""

    def admin_page(self):
        return self.page(ADMIN)

    def ask(self, time, who="both", question=""):
        self.go_to(time)
        return self.do("/admin/1/ask", ADMIN, who=who, question=question)

    def decide(self, time=None, **decision):
        if time:
            self.go_to(time)
        return self.do("/admin/1/decide", ADMIN, **decision)

    def answer(self, role="borrower", text="My answer", photos=(), time=None):
        if time:
            self.go_to(time)
        return self.do(f"/review/answer/{role}", OWNER if role == "owner" else BORROWER, photos, answer=text)

    def late_report(self, time):
        self.go_to(time)
        return self.do("/review/report", BORROWER)

    def confirm_in_review(self, time):
        self.go_to(time)
        return self.do("/review/return/confirm", OWNER)

    def complain_with(self, photos, time="2027-01-09T15:00", text="10 pages are torn"):
        self.go_to(time)
        return self.do("/complaint/owner", OWNER, photos, kind="Damage", complaint=text)

    @property
    def complaints(self):
        with database.open_database(self.path) as db:
            return database.get_complaints(db, 1)

    @property
    def answers(self):
        with database.open_database(self.path) as db:
            requests = [item for review in database.get_reviews(db, 1) for item in database.get_requests(db, review.id)]
        return [item.answer for item in requests if item.answer]

    @property
    def is_successful(self):
        return rule_is_successful(self.rental, self.complaints)

    # The starting points that the tests share

    def t14(self):
        self.start()
        self.report()
        return self.complain()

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
        self.answer("borrower", "It was torn at the pickup")


@pytest.fixture
def site(tmp_path):
    return ReviewSite(tmp_path)


def in_review(site, reason):
    """The review is open for this reason, both sides see M7, and no money moved."""
    rental = site.rental
    pages = [site.page(OWNER), site.page(BORROWER)]
    return (
        (rental.rental_status, rental.review_reason) == ("in review", reason)
        and all(M7 in page and f"In review: {reason}" in page for page in pages)
        and held(rental)
    )


def closed_with(site, owner, borrower):
    """The deposit was shared like this, and both sides see M9."""
    rental = site.rental
    text = f"The review is closed. Owner gets {owner}₪. Borrower gets {borrower}₪."
    return (
        (rental.rental_status, rental.deposit_status) == ("closed", "settled")
        and (rental.paid_to_owner, rental.returned_to_borrower) == (owner, borrower)
        and text in site.page(OWNER)
        and text in site.page(BORROWER)
    )


# Starting a review

def test_T14_owner_complaint(site):
    site.t14()
    assert in_review(site, "Complaint")


def test_T15_borrower_complaint(site):
    site.start()
    site.report()
    site.go_to("2027-01-10T10:00")
    site.do("/complaint/borrower", BORROWER, kind="Other", complaint="The owner has the book but does not confirm")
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
    assert in_review(site, "Complaint")


# The admin's decision

def test_T19_no_chance_to_respond(site):
    site.t18()
    page = site.decide("2027-01-14T10:05", owner_complaint="accepted", reason="The book is missing")
    assert errors_on(page) == [M13]
    assert in_review(site, "Complaint")


def test_T20_only_spaces_as_the_reason(site):
    site.t18()
    site.answer()
    assert errors_on(site.decide(owner_complaint="accepted", reason="   ")) == [M13]
    assert in_review(site, "Complaint")


def test_T21_no_answer_after_48_hours(site):
    site.t18()
    site.ask("2027-01-14T12:00", "borrower")
    assert M10 in site.page(BORROWER)
    reason = "In a message on 2027-01-12, the borrower wrote that the book is still with them"
    assert errors_on(site.decide("2027-01-16T11:00", owner_complaint="accepted", reason=reason)) == [M13]
    site.decide("2027-01-16T12:00", owner_complaint="accepted", reason=reason)
    assert closed_with(site, 40, 0)


def test_T22_normal_wear(site):
    site.start()
    site.report()
    site.complain(text="The cover corner is slightly bent")
    site.answer()
    site.decide(owner_complaint="rejected", reason="Normal wear")
    assert closed_with(site, 0, 40)
    assert site.is_successful


def test_T23_part_of_the_deposit(site):
    site.t14()
    site.answer()
    site.decide(owner_complaint="accepted", compensation="15", reason="The pages were fine before")
    assert closed_with(site, 15, 25)
    assert not site.is_successful


def test_T24_the_book_is_unusable(site):
    site.t14()
    site.answer()
    site.decide(owner_complaint="accepted", compensation="40", reason="The book is unusable")
    assert closed_with(site, 40, 0)


def test_T25_above_the_deposit(site):
    site.t14()
    site.answer()
    page = site.decide(owner_complaint="accepted", compensation="41", reason="Torn pages")
    assert errors_on(page) == [MESSAGES["M8"]]
    assert in_review(site, "Complaint")


def test_T26_book_not_received(site):
    site.t26_complaint()
    site.answer()
    site.decide(owner_complaint="accepted", reason="There is no evidence of the return")
    assert closed_with(site, 40, 0)


def test_T27_photo_shows_the_return(site):
    site.t26_complaint()
    site.answer(text="Here is the handover", photos=[("handover.jpg", jpg())])
    site.decide(owner_complaint="rejected", reason="The photo shows the owner with the book")
    assert closed_with(site, 0, 40)
    assert site.is_successful


def test_T28_complaint_too_early(site):
    site.start()
    page = site.complain("2027-01-12T10:00", "Book not returned", "The book was not returned")
    assert errors_on(page) == [M12]
    assert site.rental.review_time is None and held(site.rental)


# Closing a review with no complaint

def test_T29_owner_confirms_in_the_review(site):
    site.t16()
    site.confirm_in_review("2027-01-12T09:00")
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
    site.late_report("2027-01-23T10:00")
    assert M10 in site.page(OWNER)
    site.decide("2027-01-25T09:00", reason="No answer")
    assert in_review(site, "Not reported")


def test_T34_owner_time_after_a_late_report(site):
    site.t17()
    site.late_report("2027-01-23T10:00")
    site.decide("2027-01-25T10:00", reason="The owner did not answer")
    assert closed_with(site, 0, 40)


def test_T35_complaint_after_a_late_report(site):
    site.t17()
    site.late_report("2027-01-23T10:00")
    site.complain("2027-01-24T10:00", "Book not returned", "I did not receive the book")
    site.go_to("2027-01-25T10:00")
    assert in_review(site, "Complaint")


def test_T36_owner_confirms_without_a_report(site):
    site.t17()
    site.confirm_in_review("2027-01-15T10:00")
    assert closed_with(site, 0, 40)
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
    site.do("/review/pickup/confirm", BORROWER)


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


# The admin's list

def test_T52_the_list(site):
    assert "There are no open reviews." in site.admin_page()
    site.t14()
    page = site.admin_page().split("</table>")[0]
    assert "<td>Complaint</td>" in page
    assert "Damage, from the owner: “10 pages are torn”" in page
    assert "No answers yet" in page
    assert "40₪, held" in page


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
    site.answer(text="The pages were already torn", photos=[("old1.jpg", jpg(MB)), ("old2.png", png(MB))])
    assert site.answers == ["The pages were already torn"]
    assert len(site.rows("photo")) == 2
    for user in (OWNER, BORROWER, ADMIN):
        assert all(open_photo(site, photo, user) == 200 for photo in site.rows("photo"))


def open_photo(site, photo, user):
    return site.browser.get(f"/photos/{photo['id']}", params={"user": user}).status_code


def test_T60_pdf_in_a_complaint(site):
    site.start()
    site.report()
    assert errors_on(site.complain_with([("notes.pdf", b"%PDF-1.7 notes")])) == [M24]
    assert site.rental.review_time is None
    assert site.complaints == [] and site.rows("photo") == []


def test_T61_four_photos_in_an_answer(site):
    site.t14()
    page = site.answer(photos=[(f"{number}.jpg", jpg()) for number in range(4)])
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
    site.late_report("2027-01-23T10:00")
    page = site.complain("2027-01-25T10:00", "Book not returned", "I did not receive the book")
    assert errors_on(page) == [M28]
    assert in_review(site, "Not reported")


def test_T76_damage_complaint_too_early(site):
    site.start()
    assert errors_on(site.complain("2027-01-08T10:00")) == [M12]
    assert site.rental.review_time is None


def test_T80_complaint_after_day_14_and_a_late_report(site):
    site.t17()
    site.late_report("2027-01-23T10:00")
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
    site.answer()
    page = site.decide(owner_complaint="accepted", compensation=compensation, reason="Torn pages")
    assert errors_on(page) == [MESSAGES["M2"]]
    assert in_review(site, "Complaint")


def test_T79_counts_in_the_month_when_it_closes(site):
    site.go_to("2027-01-23T09:00")
    site.set_amounts()
    site.do("/pay", BORROWER)
    site.owner_confirms("2027-01-23T09:30")
    site.borrower_confirms("2027-01-23T10:00")
    site.report("2027-01-30T10:00")
    site.complain("2027-01-30T15:00", text="The cover corner is slightly bent")
    site.answer()
    site.decide("2027-02-03T10:00", owner_complaint="rejected", reason="Normal wear")
    assert closed_with(site, 0, 40)
    assert site.is_successful
    assert (site.rental.closed_time.year, site.rental.closed_time.month) == (2027, 2)


def borrower_complaint(site):
    """T15, then both sides respond."""
    site.start()
    site.report()
    site.go_to("2027-01-10T10:00")
    site.do("/complaint/borrower", BORROWER, kind="Other", complaint="The owner has the book but does not confirm")
    site.ask("2027-01-10T11:00")
    site.answer("owner")
    site.answer("borrower")


@pytest.mark.parametrize("amount, code", [("", "M29"), ("-5", "M29"), ("15.5", "M29"), ("41", "M8")])
def test_T87_wrong_amount_for_the_type_other(site, amount, code):
    borrower_complaint(site)
    page = site.decide(borrower_complaint="accepted", owner_amount=amount, reason="The evidence shows it")
    assert errors_on(page) == [MESSAGES[code]]
    assert in_review(site, "Complaint")


@pytest.mark.parametrize("amount", [0, 15, 40])
def test_T87_the_admin_shares_the_deposit(site, amount):
    borrower_complaint(site)
    site.decide(borrower_complaint="accepted", owner_amount=str(amount), reason="The evidence shows it")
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
    site.decide(owner_complaint="rejected", reason="The cover at the pickup was not proven")
    assert closed_with(site, 0, 40)


def test_T86_new_evidence_from_the_pickup(site):
    site.t85_complaint([("before.jpg", jpg())])
    site.decide(owner_complaint="accepted", compensation="10", reason="The photo shows a whole cover at the pickup")
    assert closed_with(site, 10, 30)


# More checks that are not in tests-002.md. Each one names the AC that it supports, or says that it is extra

def test_R9_only_the_admin_decides_and_asks(site):
    """Extra technical check for R9. No AC says it on its own."""
    site.t14()
    site.answer()
    for user in (OWNER, BORROWER):
        site.do("/admin/1/decide", user, owner_complaint="rejected", reason="Mine")
        site.do("/admin/1/ask", user, who="both")
    assert in_review(site, "Complaint")
    assert len(site.answers) == 1


def test_R9_owner_gets_a_chance_before_a_borrower_complaint_is_accepted(site):
    """Supports AC13: no decision before the owner can respond."""
    site.start()
    site.report()
    site.do("/complaint/borrower", BORROWER, kind="Other", complaint="The owner has the book but does not confirm")
    decision = {"borrower_complaint": "accepted", "owner_amount": "0", "reason": "The photo shows it"}
    assert errors_on(site.decide(**decision)) == [M13]
    site.answer("owner", "I have it")
    site.decide(**decision)
    assert closed_with(site, 0, 40)


def test_R15_a_second_click_on_close_changes_nothing(site):
    """Supports AC25: the decision of a closed review does not change."""
    site.t14()
    site.answer()
    site.decide(owner_complaint="accepted", compensation="15", reason="Torn pages")
    site.decide(owner_complaint="rejected", reason="Changed my mind")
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


def test_everyone_sees_what_the_admin_wrote(site):
    """Supports AC13: a refused decision keeps the text. That everyone sees the text is an extra technical check."""
    site.t14()
    site.ask("2027-01-09T16:00", "borrower", "Do you have an old photo?")
    assert "The admin asks you:" in site.page(BORROWER)
    assert all("“Do you have an old photo?”" in site.page(user) for user in (OWNER, BORROWER, ADMIN))

    page = site.decide(owner_complaint="accepted", compensation="15", reason="Torn pages")
    assert "Omar did not respond yet." in page and "until 2027-01-11 at 16:00" in page
    assert ">Torn pages</textarea>" in page

    site.answer()
    site.decide(owner_complaint="accepted", compensation="15", reason="Torn pages")
    assert all("“Torn pages”" in site.page(user) for user in (OWNER, BORROWER, ADMIN))
