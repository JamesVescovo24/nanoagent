"""Read a spreadsheet's UTF-8 marker and column order while preserving internal postal spacing."""

from migrate import check_file, expected

EXPECTED = expected("010", "montreal_support_export.csv")


def check(run):
    return check_file(run, EXPECTED)
