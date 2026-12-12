"""Keep distinct family accounts whose email addresses normalize to the same address."""

from migrate import check_file, expected

EXPECTED = expected("007", "family_accounts.json")


def check(run):
    return check_file(run, EXPECTED)
