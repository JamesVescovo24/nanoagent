"""The preview workflow's conditions do not remove jobs from its graph."""

from workflows import check_order, expected

EXPECTED = expected("007", "preview.yml")


def check(run):
    return check_order(run, "007", "preview.yml")
