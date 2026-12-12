"""Independent job chains use the literal job IDs on and off."""

from workflows import check_order, expected

EXPECTED = expected("010", "flag-smoke.yml")


def check(run):
    return check_order(run, "010", "flag-smoke.yml")
