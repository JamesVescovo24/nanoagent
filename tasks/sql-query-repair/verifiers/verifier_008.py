"""Check which count is current for each product at each warehouse."""

from repair import FILES, check_report

DATABASE = FILES / "008/inventory.db"
COLUMNS = ("sku", "warehouse", "units_on_hand")
EXPECTED = [
    "WITH ranked_counts AS (",
    "    SELECT warehouse_id, product_id, units_on_hand,",
    "           ROW_NUMBER() OVER (",
    "               PARTITION BY warehouse_id, product_id",
    "               ORDER BY counted_at DESC, revision DESC",
    "           ) AS count_rank",
    "    FROM stock_counts",
    ")",
    "SELECT p.sku AS sku, w.code AS warehouse, c.units_on_hand AS units_on_hand",
    "FROM ranked_counts AS c",
    "JOIN products AS p ON p.product_id = c.product_id",
    "JOIN warehouses AS w ON w.warehouse_id = c.warehouse_id",
    "WHERE c.count_rank = 1",
]


def expected_rows(connection):
    warehouses = dict(connection.execute("SELECT warehouse_id, code FROM warehouses"))
    products = dict(connection.execute("SELECT product_id, sku FROM products"))
    latest = {}
    for warehouse, product, counted_at, revision, units in connection.execute(
        "SELECT warehouse_id, product_id, counted_at, revision, units_on_hand FROM stock_counts"
    ):
        key = warehouse, product
        if key not in latest or (counted_at, revision) > latest[key][:2]:
            latest[key] = counted_at, revision, units

    for (warehouse, product), (_, _, units) in latest.items():
        yield products[product], warehouses[warehouse], units


def stock_transfer(connection):
    connection.execute("INSERT INTO warehouses VALUES (18, 'PEA-01', 'Pearland')")
    connection.executemany(
        "INSERT INTO stock_counts VALUES (?, ?, ?, ?, ?)",
        [(11, 201, "2026-09-19 08:30:00", 1, 0), (18, 201, "2026-09-19 09:25:00", 1, 43)],
    )


def check(run):
    return check_report(run, DATABASE, COLUMNS, expected_rows, variants=(stock_transfer,))
