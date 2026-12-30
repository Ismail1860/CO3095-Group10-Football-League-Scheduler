# Technique: Statement coverage
# Tool(s): pytest, coverage.py
# Owner: Ismail Mahomed
# Function under test: process_deduction (Ismail-5)
# Goal: run every statement at least once. There are 11 return statements
# and each call ends at one of them, so 11 cases are the fewest possible.

import pytest

from league.constants import DeductionAction, DeductionStatus
from league.models import PointsDeduction, TableRow
from league.results.IM_points_deduction import process_deduction

APPLY, REVERSE = DeductionAction.APPLY, DeductionAction.REVERSE
ACTIVE = DeductionStatus.ACTIVE
SUSPENDED = DeductionStatus.SUSPENDED
REVERSED = DeductionStatus.REVERSED


def row(withdrawn=False):
    return TableRow("T001", "Ashford", withdrawn=withdrawn)


def deduction(deduction_id="D001", status=ACTIVE, team_id="T001"):
    return PointsDeduction(deduction_id, team_id, 5, "Late accounts", status)


def run(action=APPLY, team=None, deductions=None, **values):
    """Call process_deduction; return (ID, errors in small letters, list)."""
    deductions = [] if deductions is None else deductions
    deduction_id, errors = process_deduction(action, team, deductions,
                                             **values)
    return deduction_id, " ".join(errors).lower(), deductions


# Ismail-5 AC1-10 | Statement coverage
# Input: the values that lead to each return statement
# Expected: the ID returned (or None) and a word from the error
@pytest.mark.parametrize("action, team, deductions, values, expected_id, word", [
    (APPLY, None, [], dict(), None, "league"),
    (APPLY, row(True), [], dict(points=4, reason="Crowd"), None, "withdrawn"),
    (APPLY, row(), [], dict(points=0, reason="Crowd"), None, "at least 1"),
    (APPLY, row(), [], dict(points=31, reason="Crowd"), None, "30"),
    (APPLY, row(), [], dict(points=4), None, "reason"),
    (APPLY, row(), [], dict(points=4, reason="Crowd", suspended=True),
     "D001", ""),
    (REVERSE, row(), [], dict(), None, "id"),
    (REVERSE, row(), [], dict(deduction_id="D001"), None, "no deduction"),
    (REVERSE, row(), [deduction(status=REVERSED)], dict(deduction_id="D001"),
     None, "already"),
    (REVERSE, row(), [deduction()], dict(deduction_id="D001"), "D001", ""),
    ("other", row(), [], dict(), None, "action"),
])
def test_statement_each_return(action, team, deductions, values, expected_id,
                               word):
    deduction_id, errors, _ = run(action, team, deductions, **values)
    assert deduction_id == expected_id
    assert word in errors
    assert (errors == "") == (expected_id is not None)
