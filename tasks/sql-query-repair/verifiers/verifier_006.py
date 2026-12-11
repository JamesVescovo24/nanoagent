"""Invoices with no matched posted receipt in the receivables snapshot."""

from repair import FILES, check_report

DATABASE = FILES / "006/receivables.db"
COLUMNS = ("invoice_number", "customer_name")
POSTED = "posted"
EXPECTED = [
    f"SELECT i.invoice_number AS {COLUMNS[0]}, i.customer_name AS {COLUMNS[1]}",
    "FROM invoices AS i",
    "WHERE NOT EXISTS (",
    "    SELECT r.invoice_id FROM receipts AS r",
    f"    WHERE r.invoice_id = i.invoice_id AND r.status = '{POSTED}'",
    ")",
]


def expected_rows(connection):
    matched = {
        invoice_id
        for invoice_id, status in connection.execute("SELECT invoice_id, status FROM receipts")
        if invoice_id is not None and status == POSTED
    }
    return [
        (number, customer)
        for invoice_id, number, customer in connection.execute("SELECT invoice_id, invoice_number, customer_name FROM invoices")
        if invoice_id not in matched
    ]


def post_all_receipts(connection):
    connection.execute(
        "INSERT INTO receipts (receipt_number, invoice_id, received_on, amount_cents, status) "
        "SELECT 'ACH-MATCH-' || invoice_id, invoice_id, '2026-08-24', total_cents, ? FROM invoices AS i "
        "WHERE NOT EXISTS (SELECT 1 FROM receipts AS r WHERE r.invoice_id = i.invoice_id AND r.status = ?)",
        (POSTED, POSTED),
    )


def check(run):
    return check_report(run, DATABASE, COLUMNS, expected_rows, variants=(post_all_receipts,))
