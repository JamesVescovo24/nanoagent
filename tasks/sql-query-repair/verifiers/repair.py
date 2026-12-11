"""Check a read-only report query against the original SQLite snapshot and same-schema variants."""

import json
import re
import sqlite3
from collections import Counter
from contextlib import closing
from functools import partial
from pathlib import Path
from reprlib import repr as short_repr

FILES = Path(__file__).resolve().parent.parent / "use-cases/files"
STEP_BUDGET = 10_000  # progress-handler calls, each 1000 SQLite VM steps
SQL_BYTES = 64 * 1024
VALUE_BYTES = 1024 * 1024
ANSWER_TAG = re.compile(r"^[ \t]*(</?answer>)[ \t]*\r?$", re.M)
SELECT = re.compile(r"(?:[ \t\r\n\f\ufeff]+|--[^\n]*\n|/\*.*?\*/)*+(?:SELECT|WITH)\b", re.I | re.S)
BLOCKED_FUNCTIONS = {
    "changes", "current_date", "current_time", "current_timestamp", "last_insert_rowid",
    "load_extension", "random", "randomblob", "sqlite_log", "total_changes",
}
DATE_FUNCTIONS = ("date", "datetime", "julianday", "strftime", "time", "timediff", "unixepoch")

COLUMNS = {"region-revenue": ["region", "total_cents"], "overdue-count": ["region", "overdue_orders"]}
# The overdue report's terms, as its prompts state them: open orders due before October 1, 2026.
OPEN = "OPEN"
DUE_BEFORE = "2026-10-01"


def solution(report):
    """The right query's lines, built from the report the prompt describes: its measure per customer region, over
    inner joins so that only regions that have some appear, each payment joined to its own order once."""
    region, value = COLUMNS[report]
    joins = ["JOIN orders AS o ON o.customer_id = c.customer_id"]
    if report == "region-revenue":
        measure, where = "SUM(p.amount_cents)", []
        joins.append("JOIN payments AS p ON p.order_id = o.order_id")
    else:
        measure, where = "COUNT(*)", [f"WHERE o.status = '{OPEN}' AND o.due_date < '{DUE_BEFORE}'"]
    return [f"SELECT c.{region} AS {region}, {measure} AS {value}", "FROM customers AS c", *joins, *where,
            f"GROUP BY c.{region} ORDER BY c.{region}"]


def fixtures(seed):
    """The original three alternate snapshots for this seed, followed by the date boundary."""
    found = []
    for index in range(3):
        off = index * 100 + ((seed * 37) % 25) * 10
        customers = [(1, "East"), (2, "West"), (3, "East"), (4, "Central"), (5, "West")]
        orders = [
            (off + 1, 1, "CLOSED" if index == 2 else "OPEN", "2026-09-20"),
            (off + 2, 2, "OPEN", "2026-11-20"),
            (off + 3, 1, "CLOSED", "2026-09-10"),
            (off + 4, 3, "CLOSED" if index == 2 else "OPEN", "2026-08-15"),
            (off + 5, 4, "CLOSED" if index == 2 else "OPEN", "2026-10-15" if index == 1 else "2026-09-01"),
            (off + 6, 5, "OPEN", "2026-11-01" if index == 2 else "2026-09-14"),
        ]
        n = ((seed * (index + 3)) % 71) * 7
        payments = [(1, off + 1, 1000 + n), (2, off + 1, 500 + index * 15), (3, off + 2, 750 + n),
                    (4, off + 3, 90 + index * 20), (5, off + 4, 800 + n), (6, off + 6, 250 + index * 10)]
        found.append((customers, orders, payments))
    # A fourth database, added here: the first with one open order due exactly on 2026-10-01 and one the day
    # before, so that "before October 1" read as "on or before" is caught.
    customers, orders, payments = found[0]
    edge = [(o, c, s, "2026-10-01" if i == 1 else "2026-09-30" if i == 5 else d) for i, (o, c, s, d) in enumerate(orders)]
    found.append((customers, edge, payments))
    return found


def load_shop_rows(fixture, connection):
    customers, orders, payments = fixture
    connection.executescript("DELETE FROM payments; DELETE FROM orders; DELETE FROM customers;")
    connection.executemany("INSERT INTO customers (customer_id, region) VALUES (?, ?)", customers)
    connection.executemany("INSERT INTO orders (order_id, customer_id, status, due_date) VALUES (?, ?, ?, ?)", orders)
    connection.executemany("INSERT INTO payments (payment_id, order_id, amount_cents) VALUES (?, ?, ?)", payments)


def shop_rows(report, connection):
    """Compute the starter report's rows from the database, independently of its SQL solution."""
    regions = dict(connection.execute("SELECT customer_id, region FROM customers"))
    orders = list(connection.execute("SELECT order_id, customer_id, status, due_date FROM orders"))
    totals = Counter()
    if report == "region-revenue":
        order_regions = {order_id: regions[customer] for order_id, customer, _, _ in orders if customer in regions}
        for order_id, cents in connection.execute("SELECT order_id, amount_cents FROM payments"):
            if order_id in order_regions:
                totals[order_regions[order_id]] += cents
    else:
        for _, customer, status, due in orders:
            if customer in regions and status == OPEN and due < DUE_BEFORE:
                totals[regions[customer]] += 1
    return totals.items()


def date_word(value):
    if isinstance(value, bytes):
        value = value.decode("ascii", errors="replace")
    return value.partition("\0")[0].lower() if isinstance(value, str) else None


def fixed_date(connection, function, *arguments):
    """Evaluate SQLite date arithmetic with explicit times and without host time-zone conversions."""
    if function == "timediff":
        dates, modifiers = arguments, ()
    else:
        start = int(function == "strftime")
        dates, modifiers = arguments[start:start + 1], arguments[start + 1:]
    if (not dates or any(date_word(date) in ("now", "subsec", "subsecond") for date in dates)
            or any(date_word(modifier) in ("utc", "localtime") for modifier in modifiers)):
        raise ValueError("date and time functions require fixed inputs")
    parameters = ", ".join("?" for _ in arguments)
    return connection.execute(f"SELECT {function}({parameters})", arguments).fetchone()[0]


def query_problem(connection, sql, columns, remaining):
    """Return the first result mismatch, running candidate SQL with local, read-only access."""
    tables = {name for name, in connection.execute("SELECT name FROM sqlite_schema WHERE type IN ('table', 'view') AND name NOT GLOB 'sqlite_*'")}
    connection.execute("PRAGMA query_only = ON")
    connection.setconfig(sqlite3.SQLITE_DBCONFIG_DEFENSIVE, True)
    connection.setconfig(sqlite3.SQLITE_DBCONFIG_TRUSTED_SCHEMA, False)
    connection.setlimit(sqlite3.SQLITE_LIMIT_SQL_LENGTH, SQL_BYTES)
    connection.setlimit(sqlite3.SQLITE_LIMIT_LENGTH, VALUE_BYTES)

    def authorize(action, name, detail, database, _):
        if action == sqlite3.SQLITE_READ:
            allowed = name in tables and database in (None, "main")
        elif action == sqlite3.SQLITE_FUNCTION:
            allowed = detail.lower() not in BLOCKED_FUNCTIONS
        else:
            allowed = action in (sqlite3.SQLITE_SELECT, sqlite3.SQLITE_RECURSIVE)
        return sqlite3.SQLITE_OK if allowed else sqlite3.SQLITE_DENY

    steps = 0

    def budget():
        nonlocal steps
        steps += 1
        return steps > STEP_BUDGET

    with closing(sqlite3.connect(":memory:")) as dates:
        for function in DATE_FUNCTIONS:
            connection.create_function(function, -1, partial(fixed_date, dates, function), deterministic=True)
        connection.set_authorizer(authorize)
        connection.set_progress_handler(budget, 1000)
        try:
            cursor = connection.execute(sql)
            names = tuple(column[0] for column in cursor.description)
            if names != tuple(columns):
                return f"expected columns {tuple(columns)!r}, got {names!r}"
            for row in cursor:
                if remaining[row] <= 0:
                    return f"unexpected row {short_repr(row)}"
                remaining[row] -= 1
            for row, count in remaining.items():
                if count:
                    return f"missing {count} occurrence(s) of row {short_repr(row)}"
        except (sqlite3.Error, ValueError) as error:
            if steps > STEP_BUDGET:
                return f"the query ran past {STEP_BUDGET * 1000} SQLite steps and was stopped"
            return f"SQLite says: {error}"
    return None


def read_answer(run):
    """Read only the last answer block in the final assistant message, preserving SQL literals."""
    try:
        transcript = json.loads((Path(run) / "transcript.json").read_text(encoding="utf-8"))
    except (OSError, ValueError) as error:
        return "", f"cannot read the transcript: {error}"
    entries = transcript.get("entries") if isinstance(transcript, dict) else None
    if not isinstance(entries, list) or any(not isinstance(entry, dict) for entry in entries):
        return "", "the transcript must contain a list of entries"
    reply = next((entry.get("content") for entry in reversed(entries) if entry.get("type") == "assistant_message"), None)
    if not isinstance(reply, str):
        return "", "the transcript has no final assistant reply in text"
    tags = list(ANSWER_TAG.finditer(reply))[-2:]
    if [tag[1] for tag in tags] != ["<answer>", "</answer>"]:
        return "", "the final reply needs <answer> and </answer> on their own lines"
    sql = reply[tags[0].end():tags[1].start()].strip()
    try:
        size = len(sql.encode("utf-8"))
    except UnicodeError:
        return "", "the query is not valid UTF-8"
    if size > SQL_BYTES:
        return "", f"the query exceeds {SQL_BYTES} bytes"
    if not SELECT.match(sql):
        return "", "the answer block must contain one read-only SELECT query without a code fence"
    return sql, ""


def check_report(run, database, columns, expected_rows, variants=()):
    sql, issue = read_answer(run)
    if issue:
        return {"correct": False, "reason": issue}
    with closing(sqlite3.connect(f"{database.as_uri()}?mode=ro&immutable=1", uri=True)) as original:
        for index, change in enumerate((None, *variants)):
            with closing(sqlite3.connect(":memory:")) as connection:
                original.backup(connection)
                if change is not None:
                    change(connection)
                    connection.commit()
                issue = query_problem(connection, sql, columns, Counter(expected_rows(connection)))
            if issue:
                label = database.name if index == 0 else f"fixture-{index}"
                return {"correct": False, "reason": f"{issue} (on {label}). Query: {sql!r}"}
    return {"correct": True, "reason": "the query returns the right columns and rows on the attached database and alternate fixtures"}


def check_answer(run, report, seed, case):
    """Check one of the five starter cases with its original report rules and fixtures."""
    shop_fixtures = fixtures(seed)
    if report == "region-revenue":
        customers = [(1, "North"), (2, "South"), (3, "West")]
        orders = [(101, 1, "OPEN", "2026-09-20"), (102, 2, "CLOSED", "2026-09-10")]
        payments = [(1, 101, 1500), (2, 101, 1500), (3, 102, 0)]
        shop_fixtures.extend([(customers, orders, payments), (customers, orders, [])])
    variants = [partial(load_shop_rows, fixture) for fixture in shop_fixtures]
    return check_report(run, FILES / case / "shop.db", COLUMNS[report], partial(shop_rows, report), variants)
