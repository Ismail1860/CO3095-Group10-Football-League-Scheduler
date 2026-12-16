# Technique: Symbolic execution
# Tool(s): pytest, coverage.py (path conditions solved by hand)
# Owner: Ismail Mahomed
# Function under test: process_deduction (Ismail-5)
# Tree and path conditions: docs/symbolic/im248/IM_points_deduction.md
#
# Symbols: T team row (None or a row), W withdrawn, A action, P points,
# R reason, S suspended, I deduction ID; the list holds 0 or 1 deduction
# with ID J, team U and status Q (the loop is bounded to 1 entry).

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


# Ismail-5 AC1-10 | Symbolic execution PC1 to PC13
# Input: a solution of each path condition
# Expected: the ID returned (or None) and a word from the error
@pytest.mark.parametrize("action, team, deductions, values, expected_id, word", [
    # PC1: T = None
    (APPLY, None, [], dict(), None, "league"),
    # PC2: T, A = apply, W
    (APPLY, row(True), [], dict(), None, "withdrawn"),
    # PC3: ... not W, P < 1. Solution P = 0
    (APPLY, row(), [], dict(points=0), None, "at least 1"),
    # PC4: ... 1 <= P, P > 30. Solution P = 31
    (APPLY, row(), [], dict(points=31), None, "30"),
    # PC5: ... 1 <= P <= 30, R missing or blank. Solution P = 1, R = None
    (APPLY, row(), [], dict(points=1), None, "reason"),
    # PC6: ... R given, S. Solution R = "x"
    (APPLY, row(), [], dict(points=1, reason="x", suspended=True), "D001", ""),
    # PC7: ... R given, not S
    (APPLY, row(), [], dict(points=1, reason="x"), "D001", ""),
    # PC8: T, A = reverse, I = None
    (REVERSE, row(), [], dict(), None, "id"),
    # PC9: ... I given, list empty
    (REVERSE, row(), [], dict(deduction_id="D001"), None, "no deduction"),
    # PC10: ... one deduction, not (J = I and U = team). Solution J != I
    (REVERSE, row(), [deduction("D002")], dict(deduction_id="D001"), None,
     "no deduction"),
    # PC11: ... J = I and U = team, Q = REVERSED
    (REVERSE, row(), [deduction(status=REVERSED)], dict(deduction_id="D001"),
     None, "already"),
    # PC12: ... J = I and U = team, Q != REVERSED
    (REVERSE, row(), [deduction()], dict(deduction_id="D001"), "D001", ""),
    # PC13: T, A not apply and not reverse
    ("other", row(), [], dict(), None, "action"),
])
def test_symbolic_pc1_to_pc13(action, team, deductions, values, expected_id,
                              word):
    deduction_id, errors, _ = run(action, team, deductions, **values)
    assert deduction_id == expected_id
    assert word in errors
