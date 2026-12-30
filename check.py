"""Checks each change an AI model proposes before it reaches the customer file.

The model only reads the e-mail and proposes. The rules below decide: pass, or send to a person.
"""
import re

FIELDS = ("status", "city", "postcode", "invoicing", "uid")
ALLOWED = {"status": {"active", "inactive"}, "invoicing": {"email", "paper", "edi"}}


def flat(text):
    return re.sub(r"\s+", " ", text).strip().lower()


def uid_ok(uid):
    """Swiss company number: the ninth digit is a check digit (modulo 11)."""
    d = re.sub(r"\D", "", uid)
    if not re.fullmatch(r"CHE-\d{3}\.\d{3}\.\d{3}", uid):
        return False
    return (11 - sum(int(a) * b for a, b in zip(d, (5, 4, 3, 2, 7, 6, 5, 4))) % 11) % 11 == int(d[8])


def mentioned(mail, customers):
    """Accounts named in the e-mail, by number or by full name (the longest name wins)."""
    text, found = flat(mail), set()
    for c in sorted(customers.values(), key=lambda c: -len(c["name"])):
        if c["account"] in text or flat(c["name"]) in text:
            found.add(c["account"])
            text = text.replace(flat(c["name"]), " ")
    return found


def problems(change, mail, customers, others):
    """Reasons to stop one change. An empty list means that it can go through."""
    acc, field, value = change["account"], change["field"], change["value"]
    if acc not in customers:
        return ["unknown account"]
    if field not in FIELDS:
        return ["field that cannot be changed"]
    out = []
    if acc not in mentioned(mail, customers):
        out.append("account not named in the e-mail")
    if not flat(change["quote"]) or flat(change["quote"]) not in flat(mail):
        out.append("quote is not in the e-mail")
    if field in ALLOWED and value not in ALLOWED[field]:
        out.append("value not allowed")
    if field == "uid" and not uid_ok(value):
        out.append("wrong check digit")
    if field in ("city", "postcode", "uid") and flat(value) not in flat(mail):
        out.append("value not in the e-mail")
    if customers[acc][field] == value:
        out.append("nothing to change")
    if any(o is not change and (o["account"], o["field"]) == (acc, field) and o["value"] != value for o in others):
        out.append("two different values asked")
    return out


def review(changes, mail, customers):
    """Splits the proposals and lists the accounts that the model never mentioned."""
    passed, stopped = [], []
    for c in changes:
        why = problems(c, mail, customers, changes)
        (stopped if why else passed).append({**c, "why": why} if why else c)
    forgotten = sorted(mentioned(mail, customers) - {c["account"] for c in changes})
    return passed, stopped, forgotten
