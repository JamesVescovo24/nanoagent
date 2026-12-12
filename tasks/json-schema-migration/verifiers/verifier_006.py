"""Migrate a tenant export containing a quoted line break, escaped quotes and a comma in names."""

from migrate import check_file, expected

EXPECTED = expected("006", "tenant_portal.csv")


def check(run):
    return check_file(run, EXPECTED)
