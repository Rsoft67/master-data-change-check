"""Reads the e-mails with an open model (Ollama), applies the checks, compares with the right answers."""
import csv
import json
import os
import time

import requests

from check import FIELDS, review
from emails import EMAILS

MODEL = os.getenv("LLM_MODEL", "qwen2.5:7b")
URL = os.getenv("LLM_BASE_URL", "http://localhost:11434/v1") + "/chat/completions"
ITEM = {"type": "object", "required": ["account", "field", "value", "quote"], "properties": {
    "account": {"type": "string"}, "field": {"type": "string", "enum": list(FIELDS)},
    "value": {"type": "string"}, "quote": {"type": "string"}}}
SCHEMA = {"type": "object", "required": ["changes"], "properties": {"changes": {"type": "array", "items": ITEM}}}
RULES = """You turn a request into changes to a customer file. Return only the changes that are really asked for.
One item per account and field. "account" is the 5-digit number. "quote" is the exact words of the e-mail that ask for it.
status is active or inactive. invoicing is email, paper or edi. Return an empty list if nothing must change.
Customer file:
"""


def ask(mail, table):
    body = {"model": MODEL, "temperature": 0, "max_tokens": 900, "messages": [
        {"role": "system", "content": RULES + table}, {"role": "user", "content": mail}],
        "response_format": {"type": "json_schema", "json_schema": {"name": "changes", "schema": SCHEMA}}}
    for _ in range(3):
        try:
            r = requests.post(URL, json=body, timeout=600)
            r.raise_for_status()
            return json.loads(r.json()["choices"][0]["message"]["content"])["changes"]
        except (requests.RequestException, ValueError) as e:
            print("no usable answer:", e, getattr(getattr(e, "response", None), "text", "")[:200], flush=True)
            time.sleep(10)
    return None


def key(c):
    return c["account"], c["field"], c["value"]


def main():
    table = open("customers.csv", encoding="utf-8").read()
    customers = {r["account"]: r for r in csv.DictReader(table.splitlines())}
    total = dict.fromkeys(("asked", "proposed", "right_passed", "right_stopped", "wrong_stopped", "wrong_passed",
                           "missing", "missing_flagged", "no_answer"), 0)
    log = []
    for n, (mail, truth) in enumerate(EMAILS, 1):
        changes = ask(mail, table)
        if changes is None:
            total["no_answer"] += 1
            continue
        passed, stopped, forgotten = review(changes, mail, customers)
        truth = set(truth)
        missing = truth - {key(c) for c in changes}
        total["asked"] += len(truth)
        total["proposed"] += len(changes)
        for name, group in (("passed", passed), ("stopped", stopped)):
            for c in group:
                total[f"{'right' if key(c) in truth else 'wrong'}_{name}"] += 1
        total["missing"] += len(missing)
        total["missing_flagged"] += sum(a in forgotten for a, _, _ in missing)
        log.append({"n": n, "mail": mail, "passed": passed, "stopped": stopped, "forgotten": forgotten,
                    "wrong_passed": [c for c in passed if key(c) not in truth], "missing": sorted(missing)})
        print(n, json.dumps(log[-1], ensure_ascii=False), flush=True)
    json.dump({"model": MODEL, "total": total, "emails": log}, open("results.json", "w", encoding="utf-8"),
              indent=1, ensure_ascii=False)
    print("TOTAL", json.dumps(total))


if __name__ == "__main__":
    main()
