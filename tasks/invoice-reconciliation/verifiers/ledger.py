"""What every invoice-reconciliation verifier checks: the final reply's last <answer> block holds one
"<invoice> <balance>" line per invoice of invoices.csv, in its order, as SKILL.md states. The balances are the
student's arithmetic (submissions/invoice-reconciliation/verifier/rules.py), run on the case's two exports."""

import csv
import json
import re
from decimal import Decimal, InvalidOperation
from itertools import zip_longest
from pathlib import Path
from types import SimpleNamespace

FILES = Path(__file__).resolve().parent.parent / "use-cases" / "files"
ANSWER_BLOCK = re.compile(r"<answer>.*?</answer>", re.S)


def arithmetic(invoices, payments):
    """The student's verifier/rules.py arithmetic, unchanged: each invoice's charge less its signed payments, in
    cents; None for data it refuses (a blank or repeated invoice, a negative charge, a payment to no invoice)."""
    totals = {}
    for invoice in invoices:
        if (not invoice.invoice_id or invoice.invoice_id in totals or invoice.charge_cents < 0):
            return None
        totals[invoice.invoice_id] = invoice.charge_cents
    for payment in payments:
        if payment.invoice_id not in totals:
            return None
        totals[payment.invoice_id] -= payment.amount_cents
    return totals


def cents(text):
    try:
        amount = Decimal(text)
    except (InvalidOperation, TypeError) as error:
        raise ValueError(f"invalid dollar amount {text!r}") from error
    if not amount.is_finite():
        raise ValueError(f"dollar amount {text!r} is not finite")
    numerator, denominator = amount.as_integer_ratio()
    total, remainder = divmod(numerator * 100, denominator)
    if remainder:
        raise ValueError(f"dollar amount {text!r} includes a fraction of a cent")
    return total


def read(case, name):
    with open(FILES / case / name, newline="", encoding="utf-8-sig") as handle:
        return list(csv.DictReader(handle))


def answer(case):
    """EXPECTED: one "<invoice> <balance in dollars and cents>" line per invoice, in invoices.csv's order."""
    invoices = [SimpleNamespace(invoice_id=row["Invoice"], charge_cents=cents(row["Amount"]))
                for row in read(case, "invoices.csv")]
    payments = [SimpleNamespace(invoice_id=row["Invoice"], amount_cents=cents(row["Amount"]))
                for row in read(case, "payments.csv")]
    totals = arithmetic(invoices, payments)
    if totals is None:
        raise ValueError(f"case {case}: the student's arithmetic refuses its data")
    return [f"{key} {'-' if value < 0 else ''}{abs(value) // 100}.{abs(value) % 100:02d}" for key, value in totals.items()]


def answer_lines(run):
    """The whitespace-normalized rows of the last answer block in the final reply, or None if it is missing."""
    entries = json.loads((Path(run) / "transcript.json").read_text(encoding="utf-8"))["entries"]
    replies = [entry["content"] for entry in entries if entry["type"] == "assistant_message"]
    if not replies:
        return None

    reply = "\n".join(replies[-1].splitlines())
    blocks = list(ANSWER_BLOCK.finditer(reply))
    if not blocks:
        return None

    block = blocks[-1]
    before = reply[:block.start()].rpartition("\n")[2]
    after = reply[block.end():].partition("\n")[0]
    lines = (before + block[0] + after).splitlines()
    if lines[0].strip() != "<answer>" or lines[-1].strip() != "</answer>":
        return None
    return [" ".join(line.split()) for line in lines[1:-1] if line.strip()]


def check_answer(run, case):
    """Whether the answer's lines are exactly every invoice's balance, in invoices.csv's order."""
    try:
        actual = answer_lines(run)
    except FileNotFoundError:
        return {"correct": False, "reason": "the run is missing transcript.json"}
    except json.JSONDecodeError:
        return {"correct": False, "reason": "the run's transcript.json is malformed"}
    if actual is None:
        return {"correct": False, "reason": "the final reply has no complete answer block with standalone tags as its last block"}

    for number, (got, want) in enumerate(zip_longest(actual, answer(case)), start=1):
        if got == want:
            continue
        if got is None:
            reason = f"answer line {number} is missing. Expected {want!r}"
        elif want is None:
            reason = f"answer line {number} is extra and contains {got!r}"
        else:
            reason = f"answer line {number} is {got!r}. Expected {want!r}"
        return {"correct": False, "reason": reason}
    return {"correct": True, "reason": "each invoice has the correct balance in invoice export order"}
