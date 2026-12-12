from jobs import answer, check_answer

JOBS = ["rebuild-rate-card", "push-rate-card", "price-probe"]
EXPECTED = answer("007", JOBS)


def check(run):
    return check_answer(run, EXPECTED)
