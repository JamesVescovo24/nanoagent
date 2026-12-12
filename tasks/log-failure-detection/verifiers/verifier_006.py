from jobs import answer, check_answer

JOBS = ["warehouse-receipts", "allocation-run", "carrier-labels", "stock-ledger-snapshot"]
EXPECTED = answer("006", JOBS)


def check(run):
    return check_answer(run, EXPECTED)
