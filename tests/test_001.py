"""Runs the tests in tests/tests-001.md. Each test uses the website like a real user.

Run them from the bookloop folder: python -m pytest tests
"""

import re
import sys
from datetime import date, datetime
from html import unescape
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

sys.path.insert(0, str(Path(__file__).parent.parent))

import database
from main import create_app
from rules.rental import MESSAGES, answer_deadline, commission, is_successful, owner_fee, pickup_deadline

OWNER, BORROWER, ADMIN, OTHER_BORROWER = 1, 2, 3, 4
MB = 1024 * 1024


def jpg(size=1000):
    return b"\xff\xd8\xff\xe0" + b"0" * (size - 6) + b"\xff\xd9"


def png(size=1000):
    return b"\x89PNG\r\n\x1a\n" + b"\x00\x00\x00\rIHDR" + b"0" * (size - 16)


class Site:
    """The website with its own empty database, and short names for the actions."""

    def __init__(self, folder):
        self.path = folder / "test.db"
        self.uploads = folder / "uploads"
        self.browser = TestClient(create_app(self.path, self.uploads))

    def do(self, url, user, photos=(), **form):
        files = [("photos", photo) for photo in photos]
        return unescape(self.browser.post(url, data={"user": user, **form}, files=files).text)

    def page(self, user):
        return unescape(self.browser.get("/", params={"user": user}).text)

    def go_to(self, text):
        """Set the demo clock, then open the page so the actions that are due happen."""
        with database.open_database(self.path) as db:
            database.set_time(db, datetime.fromisoformat(text))
        self.page(OWNER)

    @property
    def rental(self):
        with database.open_database(self.path) as db:
            return database.get_rental(db)

    def rows(self, table):
        with database.open_database(self.path) as db:
            return database.get_rows(db, table, 1)

    def set_amounts(self, book_value="60", fee="10", deposit="40", days="7"):
        return self.do("/amounts", OWNER, book_value=book_value, fee=fee, deposit=deposit, days=days)

    def pay(self, **amounts):
        self.set_amounts(**amounts)
        self.go_to("2027-01-03T09:00")
        self.do("/pay", BORROWER)

    def owner_confirms(self, time="2027-01-03T09:30", description="good, no marks", photos=()):
        self.go_to(time)
        return self.do("/pickup/owner", OWNER, photos, description=description)

    def borrower_confirms(self, time="2027-01-03T10:00"):
        self.go_to(time)
        return self.do("/pickup/borrower", BORROWER)

    def start(self, **amounts):
        """The data for every test."""
        self.pay(**amounts)
        self.owner_confirms()
        self.borrower_confirms()
        assert self.rental.end_date == date(2027, 1, 10)

    def report(self, time="2027-01-09T10:00", photos=()):
        self.go_to(time)
        return self.do("/report", BORROWER, photos)

    def confirm(self, time):
        self.go_to(time)
        return self.do("/return/confirm", OWNER)

    def complain(self, time="2027-01-09T15:00", kind="Damage", text="10 pages are torn"):
        self.go_to(time)
        return self.do("/complaint/owner", OWNER, kind=kind, complaint=text)


@pytest.fixture
def site(tmp_path):
    return Site(tmp_path)


def errors_on(page):
    """The texts of the error boxes that the user sees."""
    boxes = re.findall(r'<span class="error"([^>]*)>(.*?)</span>', page, re.S)
    return [text for attributes, text in boxes if "hidden" not in attributes]


def held(rental):
    return rental.deposit_status == "held" and rental.returned_to_borrower == rental.paid_to_owner == 0


def test_T01_total_equals_book_value(site):
    assert errors_on(site.set_amounts(deposit="50")) == []
    assert site.rental.deposit == 50


def test_T02_total_above_book_value(site):
    assert errors_on(site.set_amounts(deposit="51")) == [MESSAGES["M1"]]
    assert site.rental.deposit is None


@pytest.mark.parametrize("deposit", ["", "0", "-40", "abc"])
def test_T03_wrong_deposit(site, deposit):
    assert errors_on(site.set_amounts(deposit=deposit)) == [MESSAGES["M2"]]
    assert site.rental.deposit is None


def test_T04_only_owner_confirms_pickup(site):
    site.pay()
    site.owner_confirms()
    site.go_to("2027-01-03T10:00")
    assert site.rental.start_time is None
    assert site.rental.fee_status == "waiting"


def test_T05_borrower_confirms_before_the_owner(site):
    site.pay()
    before = site.rental
    site.do("/pickup/borrower", BORROWER)
    assert site.rental == before
    assert site.rental.start_time is None


def test_T06_description_is_only_spaces(site):
    site.pay()
    assert errors_on(site.owner_confirms(description="   ")) == [MESSAGES["M15"]]
    assert site.rental.rental_status == "paid"
    assert site.rental.owner_pickup_time is None


def test_T07_owner_is_paid_without_a_return(site):
    site.start()
    site.go_to("2027-01-10T23:00")
    assert site.rental.fee_status == "waiting"
    site.go_to("2027-01-11T00:00")
    rental = site.rental
    assert (rental.fee_status, rental.fee_paid_time) == ("paid", datetime(2027, 1, 11))
    assert (owner_fee(rental), commission(rental)) == (9, 1)
    assert held(rental)


def test_T08_report_alone_does_not_move_the_deposit(site):
    site.start()
    site.report()
    site.go_to("2027-01-10T09:00")
    assert held(site.rental)
    assert MESSAGES["M4"] in site.page(BORROWER)
    assert MESSAGES["M5"] in site.page(OWNER)
    assert answer_deadline(site.rental) == datetime(2027, 1, 11, 10)


def test_T09_owner_confirms_the_return(site):
    site.start()
    site.report()
    site.confirm("2027-01-09T15:00")
    rental = site.rental
    assert rental.closed_time == datetime(2027, 1, 9, 15)
    assert (rental.returned_to_borrower, rental.paid_to_owner) == (40, 0)
    assert MESSAGES["M3"] in site.page(BORROWER)
    assert is_successful(rental)


def test_T10_owner_confirms_twice(site):
    site.start()
    site.report()
    site.confirm("2027-01-09T15:00")
    first = site.rental
    site.do("/return/confirm", OWNER)
    assert site.rental == first
    assert site.rental.returned_to_borrower == 40


def test_T11_late_return(site):
    site.start()
    site.report("2027-01-11T10:00")
    site.confirm("2027-01-11T18:00")
    rental = site.rental
    assert rental.returned_to_borrower == 40
    assert (owner_fee(rental), rental.fee_paid_time) == (9, datetime(2027, 1, 11))
    assert not is_successful(rental)


def test_T12_complaint_starts_a_review(site):
    site.start()
    site.report()
    site.complain()
    assert held(site.rental)
    assert site.rental.rental_status == "in review"


def test_T13_complaint_after_confirming(site):
    site.start()
    site.report()
    site.confirm("2027-01-09T15:00")
    assert errors_on(site.complain("2027-01-09T16:00")) == [MESSAGES["M6"]]
    assert site.rental.returned_to_borrower == 40
    assert site.rental.rental_status == "closed"


def test_T38_rental_starts_when_the_borrower_confirms(site):
    site.pay()
    site.owner_confirms("2027-01-04T20:00")
    site.borrower_confirms("2027-01-06T10:00")
    assert site.rental.start_time == datetime(2027, 1, 6, 10)
    assert site.rental.end_date == date(2027, 1, 13)
    message = MESSAGES["M23"].replace("{date}", "2027-01-13")
    assert message in site.page(OWNER) and message in site.page(BORROWER)


@pytest.mark.parametrize("days", ["", "0", "2.5", "abc"])
def test_T39_wrong_number_of_days(site, days):
    assert errors_on(site.set_amounts(days=days)) == [MESSAGES["M16"]]
    assert site.rental.days is None


def test_T40_owner_does_not_confirm_in_time(site):
    site.pay()
    site.go_to("2027-01-05T08:00")
    assert site.rental.rental_status == "paid"
    site.go_to("2027-01-05T09:00")
    rental = site.rental
    assert (rental.rental_status, rental.fee_status) == ("cancelled", "returned")
    assert (rental.returned_to_borrower, rental.paid_to_owner) == (40, 0)
    assert "Omar got 50₪ back" in site.page(BORROWER)
    assert MESSAGES["M21"] in site.page(OWNER) and MESSAGES["M21"] in site.page(BORROWER)


def test_T41_owner_confirms_after_the_cancellation(site):
    site.pay()
    site.go_to("2027-01-05T09:00")
    before = site.rental
    site.owner_confirms("2027-01-05T09:00")
    assert site.rental == before


def test_T42_borrower_pays(site):
    site.pay()
    assert MESSAGES["M17"] in site.page(OWNER)
    assert MESSAGES["M18"] in site.page(BORROWER)
    assert pickup_deadline(site.rental) == datetime(2027, 1, 5, 9)


def test_T43_owner_confirms_the_pickup(site):
    site.pay()
    site.owner_confirms()
    page = site.page(BORROWER)
    assert MESSAGES["M19"] in page and "good, no marks" in page
    assert MESSAGES["M20"] in site.page(OWNER)
    assert pickup_deadline(site.rental) == datetime(2027, 1, 5, 9, 30)
    assert held(site.rental) and site.rental.fee_status == "waiting"


def test_T44_complaint_is_only_spaces(site):
    site.start()
    site.report()
    assert errors_on(site.complain(text="   ")) == [MESSAGES["M22"]]
    assert site.rental.rental_status == "return reported"
    assert held(site.rental)


def start_with_photos(site):
    site.pay()
    return site.owner_confirms(photos=[("front.jpg", jpg(2 * MB)), ("back.png", png(MB))])


def test_T53_photos_at_the_pickup(site):
    assert errors_on(start_with_photos(site)) == []
    assert site.rental.rental_status == "pickup confirmed by the owner"
    assert len(site.rows("photo")) == 2
    for user in (OWNER, BORROWER):
        assert site.page(user).count("<img") == 2


def test_T54_return_report_without_a_photo(site):
    site.start()
    site.report()
    assert site.rental.rental_status == "return reported"
    assert MESSAGES["M4"] in site.page(BORROWER)


def test_T55_return_report_with_a_photo(site):
    site.start()
    site.report(photos=[("return.jpg", jpg(MB))])
    for user in (OWNER, BORROWER):
        assert site.page(user).count("<img") == 1


@pytest.mark.parametrize(
    "photos",
    [
        [("notes.pdf", b"%PDF-1.7 notes")],
        [("photo.jpg", b"only text")],
        [("big.jpg", jpg(6 * MB))],
        [(f"{number}.jpg", jpg()) for number in range(4)],
    ],
    ids=["pdf", "text named jpg", "6 MB", "four photos"],
)
def test_T56_wrong_photos(site, photos):
    site.pay()
    assert errors_on(site.owner_confirms(photos=photos)) == [MESSAGES["M24"]]
    assert site.rental.rental_status == "paid"
    assert site.rows("photo") == [] and list(site.uploads.iterdir()) == []


def test_T63_who_can_open_a_photo(site):
    start_with_photos(site)
    link = f"/photos/{site.rows('photo')[0]['id']}"
    codes = [site.browser.get(link, params={"user": user}).status_code for user in (OWNER, BORROWER, ADMIN, OTHER_BORROWER)]
    assert codes == [200, 200, 404, 404]
    assert site.browser.get(link).status_code == 404


@pytest.mark.parametrize("fee", ["10.5", "0.5", "9.99"])
def test_T64_fee_is_not_a_whole_number(site, fee):
    assert errors_on(site.set_amounts(fee=fee)) == [MESSAGES["M2"]]
    assert site.rental.fee is None


@pytest.mark.parametrize("fee, kept, paid", [("15", 1, 14), ("5", 0, 5)], ids=["T65", "T66"])
def test_T65_T66_commission_is_rounded_down(site, fee, kept, paid):
    site.start(fee=fee)
    site.go_to("2027-01-11T00:00")
    rental = site.rental
    assert rental.fee_status == "paid"
    assert (commission(rental), owner_fee(rental)) == (kept, paid)


def send_note(site, text="The cover is torn"):
    site.pay()
    site.owner_confirms()
    site.go_to("2027-01-03T10:00")
    return site.do("/pickup/note", BORROWER, note=text)


def test_T67_borrower_says_the_description_is_wrong(site):
    send_note(site)
    page = site.page(OWNER)
    assert MESSAGES["M25"] in page and "The cover is torn" in page
    assert site.rental.start_time is None
    assert pickup_deadline(site.rental) == datetime(2027, 1, 5, 9, 30)


def test_T68_owner_corrects_the_description(site):
    send_note(site)
    site.go_to("2027-01-03T12:00")
    site.do("/pickup/correct", OWNER, description="good, the cover is torn")
    page = site.page(BORROWER)
    assert MESSAGES["M26"] in page and "good, the cover is torn" in page
    assert site.rental.start_time is None
    site.borrower_confirms("2027-01-03T13:00")
    assert site.rental.start_time == datetime(2027, 1, 3, 13)
    assert site.rental.end_date == date(2027, 1, 10)
    assert [row["kind"] for row in site.rows("description")] == ["original", "note", "correction"]


def test_T69_note_is_only_spaces(site):
    assert errors_on(send_note(site, "   ")) == [MESSAGES["M22"]]
    assert [row["kind"] for row in site.rows("description")] == ["original"]
    assert site.rental.start_time is None


def test_T70_complaint_without_a_type(site):
    site.start()
    site.report()
    assert errors_on(site.complain(kind="")) == [MESSAGES["M27"]]
    assert site.rental.rental_status == "return reported"
    assert held(site.rental)


def test_T71_borrower_uses_a_type_for_the_owner(site):
    site.start()
    site.go_to("2027-01-05T10:00")
    page = site.do("/complaint/borrower", BORROWER, kind="Book not returned", complaint="The book was not returned")
    assert errors_on(page) == [MESSAGES["M27"]]
    assert site.rental.rental_status == "with the borrower"


def test_T81_no_agreement_on_the_description(site):
    send_note(site)
    site.go_to("2027-01-05T09:30")
    rental = site.rental
    assert rental.start_time is None
    assert (rental.rental_status, rental.review_reason) == ("in review", "Pickup not confirmed")
    assert held(rental) and rental.fee_status == "waiting"
