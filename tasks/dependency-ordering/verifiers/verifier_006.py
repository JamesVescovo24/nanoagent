"""The localization lint job needs itself."""

from workflows import check_order, expected

EXPECTED = expected("006", "localization.yml")


def check(run):
    return check_order(run, "006", "localization.yml")
