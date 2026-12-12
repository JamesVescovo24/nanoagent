"""The release's build and test matrices each count as a single job."""

from workflows import check_order, expected

EXPECTED = expected("009", "wheels.yml")


def check(run):
    return check_order(run, "009", "wheels.yml")
