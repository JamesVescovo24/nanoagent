"""Whole-percent on-time delivery rates among completed deliveries by depot."""

from collections import Counter

from repair import FILES, check_report

DATABASE = FILES / "007/dispatch.db"
COLUMNS = ("depot", "on_time_pct")
EXPECTED = [
    f"SELECT d.name AS {COLUMNS[0]},",
    f"       (100 * SUM(s.delivered_at <= s.promised_by) + COUNT(*) / 2) / COUNT(*) AS {COLUMNS[1]}",
    "FROM depots AS d",
    "JOIN deliveries AS s ON s.depot_id = d.depot_id",
    "WHERE s.delivered_at IS NOT NULL",
    "GROUP BY d.depot_id",
]


def expected_rows(connection):
    names = dict(connection.execute("SELECT depot_id, name FROM depots"))
    completed, on_time = Counter(), Counter()
    for depot, promised, delivered in connection.execute("SELECT depot_id, promised_by, delivered_at FROM deliveries"):
        if delivered is not None:
            completed[depot] += 1
            on_time[depot] += delivered <= promised

    rows = []
    for depot, count in completed.items():
        whole, remainder = divmod(100 * on_time[depot], count)
        rows.append((names[depot], whole + (2 * remainder >= count)))
    return rows


def finish_deliveries_at_promised_time(connection):
    connection.execute(
        "UPDATE deliveries SET delivered_at = promised_by WHERE tracking_number IN (?, ?)",
        ("GL-84016", "GL-84031"),
    )


def check(run):
    return check_report(run, DATABASE, COLUMNS, expected_rows, variants=(finish_deliveries_at_promised_time,))
