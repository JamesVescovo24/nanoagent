"""Check the daily closing cash balance over the historical statement period."""

from collections import Counter
from datetime import date, timedelta

from repair import FILES, check_report

DATABASE = FILES / "009/cashbook.db"
COLUMNS = ("day", "closing_cents")
FIRST_DAY = date(2026, 9, 1)
LAST_DAY = date(2026, 9, 7)
EXPECTED = [
    "WITH RECURSIVE report_days(day) AS (",
    f"    VALUES ('{FIRST_DAY}')",
    f"    UNION ALL SELECT DATE(day, '+1 day') FROM report_days WHERE day < '{LAST_DAY}'",
    ")",
    "SELECT day AS day, COALESCE(SUM(e.amount_cents), 0) AS closing_cents",
    "FROM report_days",
    "LEFT JOIN cash_entries AS e ON e.posted_on <= day",
    "GROUP BY day",
]


def expected_rows(connection):
    postings = Counter()
    for posted_on, cents in connection.execute("SELECT posted_on, amount_cents FROM cash_entries"):
        postings[date.fromisoformat(posted_on)] += cents

    balance = sum(cents for posted_on, cents in postings.items() if posted_on < FIRST_DAY)
    for offset in range((LAST_DAY - FIRST_DAY).days + 1):
        day = FIRST_DAY + timedelta(days=offset)
        balance += postings[day]
        yield day.isoformat(), balance


def before_first_posting(connection):
    connection.execute("DELETE FROM cash_entries WHERE posted_on <= ?", (LAST_DAY.isoformat(),))


def check(run):
    return check_report(run, DATABASE, COLUMNS, expected_rows, variants=(before_first_posting,))
