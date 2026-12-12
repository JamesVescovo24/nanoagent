"""Preserve large integer IDs, replay order and names containing Unicode whitespace in JSON Lines."""

from migrate import check_file, expected

EXPECTED = expected("008", "loyalty_signup_replay.jsonl")


def check(run):
    return check_file(run, EXPECTED)
