import csv

from check import mentioned, review, uid_ok
from emails import EMAILS, UID_BAD, UID_OK

CUSTOMERS = {r["account"]: r for r in csv.DictReader(open("customers.csv", encoding="utf-8"))}


def test_company_numbers():
    assert uid_ok(UID_OK) and not uid_ok(UID_BAD)
    assert all(uid_ok(c["uid"]) for c in CUSTOMERS.values())


def test_the_longest_name_wins():
    assert mentioned("Close Rhone Dental Service", CUSTOMERS) == {"10058"}


def test_right_answers_pass_when_the_account_is_named():
    for mail, truth in EMAILS:
        changes = [{"account": a, "field": f, "value": v, "quote": mail} for a, f, v in truth]
        for c in review(changes, mail, CUSTOMERS)[1]:
            assert c["why"] == ["account not named in the e-mail"]


def test_an_invented_quote_is_stopped():
    change = {"account": "10021", "field": "status", "value": "inactive", "quote": "close it"}
    assert review([change], "Bergmann Klinik is fine", CUSTOMERS)[1][0]["why"] == ["quote is not in the e-mail"]


def test_a_forgotten_account_is_listed():
    assert review([], "Deactivate Jura Vision", CUSTOMERS)[2] == ["10085"]
