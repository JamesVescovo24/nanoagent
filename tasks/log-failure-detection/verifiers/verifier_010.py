from jobs import answer, check_answer

JOBS = ["publish-course-catalog", "export-course-search", "refresh-campus-map"]
EXPECTED = answer("010", JOBS)


def check(run):
    return check_answer(run, EXPECTED)
