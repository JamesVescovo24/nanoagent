"""Check the articles in Account and Billing and its descendant sections."""

from collections import defaultdict

from repair import FILES, check_report

DATABASE = FILES / "010/help_center.db"
ROOT_SECTION = "Account and Billing"
COLUMNS = ("article_id", "title")
EXPECTED = [
    "WITH RECURSIVE descendants(section_id) AS (",
    "    SELECT section_id FROM sections",
    f"    WHERE parent_id IS NULL AND name = '{ROOT_SECTION}'",
    "    UNION",
    "    SELECT s.section_id FROM sections AS s",
    "    JOIN descendants AS d ON s.parent_id = d.section_id",
    ")",
    "SELECT a.article_id AS article_id, a.title AS title",
    "FROM articles AS a JOIN descendants AS d ON a.section_id = d.section_id",
]


def expected_rows(connection):
    children = defaultdict(list)
    pending = []
    for section_id, parent_id, name in connection.execute("SELECT section_id, parent_id, name FROM sections"):
        children[parent_id].append(section_id)
        if parent_id is None and name == ROOT_SECTION:
            pending.append(section_id)

    included = set()
    while pending:
        section_id = pending.pop()
        included.add(section_id)
        pending.extend(children[section_id])

    articles = connection.execute("SELECT article_id, title, section_id FROM articles")
    return [(article_id, title) for article_id, title, section_id in articles if section_id in included]


def reorganized_sections(connection):
    connection.executemany(
        "INSERT INTO sections (section_id, name, parent_id) VALUES (?, ?, ?)",
        [(52, "Older Invoices", 35), (53, "Migrated Accounts", 52)],
    )
    connection.execute(
        "INSERT INTO articles (article_id, section_id, title) VALUES (?, ?, ?)",
        (1082, 53, "Find an invoice from before your account was moved"),
    )
    connection.execute("UPDATE sections SET parent_id = 42 WHERE section_id = 17")


def check(run):
    return check_report(run, DATABASE, COLUMNS, expected_rows, variants=(reorganized_sections,))
