"""The caller and its reusable workflow use the same job IDs independently."""

from workflows import check_order, expected

EXPECTED = expected("008", "site.yml")


def check(run):
    return check_order(run, "008", "site.yml")
