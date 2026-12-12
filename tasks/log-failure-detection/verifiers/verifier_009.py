from jobs import answer, check_answer

JOBS = ["post-payouts", "refresh-balances", "notify-merchants", "fetch-settlement-files"]
EXPECTED = answer("009", JOBS)


def check(run):
    return check_answer(run, EXPECTED)
