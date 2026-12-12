from jobs import answer, check_answer

JOBS = ["claim-attachment-index", "export-claim-summary", "render-adjuster-packets"]
EXPECTED = answer("008", JOBS)


def check(run):
    return check_answer(run, EXPECTED)
