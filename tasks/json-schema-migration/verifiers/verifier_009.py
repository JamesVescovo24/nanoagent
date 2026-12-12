"""Migrate a tenant export with only its CSV header."""

from migrate import check_file, expected

EXPECTED = expected("009", "pilot_tenant.csv")


def check(run):
    return check_file(run, EXPECTED)
