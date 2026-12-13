# Technique: Concolic testing
# Tool(s): pytest, coverage.py (constraints negated and solved by hand)
# Owner: Ismail Mahomed
# Function under test: process_deduction (Ismail-5)
# Run table: docs/symbolic/im248/IM_points_deduction.md
#
# Symbols: T team row (None or a row), W withdrawn, A action, P points,
# R reason, S suspended, I deduction ID; the list holds 0 or 1 deduction
# with ID J, team U and status Q (the loop is bounded to 1 entry).
#
# Seed: T = None, A = apply, W = True, P = 0, R = None, S = True, I = None,
# list = [D001 of this team, REVERSED]. Each run negates the last constraint
# whose other side is not explored yet. Inputs that the kept constraints do
# not mention go back to their seed value.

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


def seed_list():
    return [deduction(status=REVERSED)]


# Ismail-5 AC1-10 | Concolic testing runs 1 to 13
# Input: solved from the constraint negated after the run before
# Expected: the ID returned (or None) and a word from the error
@pytest.mark.parametrize("action, team, deductions, values, expected_id, word", [
    # Run 1, seed: T = None. Negate -> T is a row (W = True from the seed)
    (APPLY, None, seed_list(), dict(points=0, suspended=True), None, "league"),
    # Run 2: W. Negate -> W = False
    (APPLY, row(True), seed_list(), dict(points=0, suspended=True), None,
     "withdrawn"),
    # Run 3: P = 0 < 1. Negate -> P = 1
    (APPLY, row(), seed_list(), dict(points=0, suspended=True), None,
     "at least 1"),
    # Run 4: P = 1, R = None. Negate -> R = "x"
    (APPLY, row(), seed_list(), dict(points=1, suspended=True), None,
     "reason"),
    # Run 5: S. Negate -> S = False
    (APPLY, row(), seed_list(), dict(points=1, reason="x", suspended=True),
     "D002", ""),
    # Run 6: not S. Back to "not P > 30", negate -> P = 31 (R back to None)
    (APPLY, row(), seed_list(), dict(points=1, reason="x"), "D002", ""),
    # Run 7: P = 31. Back to "A = apply", negate -> A = reverse
    (APPLY, row(), seed_list(), dict(points=31, suspended=True), None, "30"),
    # Run 8: I = None. Negate -> I = "D001"
    (REVERSE, row(), seed_list(), dict(points=0, suspended=True), None, "id"),
    # Run 9: found, Q = REVERSED. Negate -> Q = ACTIVE
    (REVERSE, row(), seed_list(), dict(deduction_id="D001"), None, "already"),
    # Run 10: reversed. Back to "J = I and U = team", negate -> I = "D002"
    (REVERSE, row(), [deduction()], dict(deduction_id="D001"), "D001", ""),
    # Run 11: not found after one entry. Negate "one entry" -> empty list
    (REVERSE, row(), seed_list(), dict(deduction_id="D002"), None,
     "no deduction"),
    # Run 12: not found, empty list. Back to "A = reverse", negate -> "other"
    (REVERSE, row(), [], dict(deduction_id="D002"), None, "no deduction"),
    # Run 13: unknown action. Nothing left to negate, stop
    ("other", row(), seed_list(), dict(), None, "action"),
])
def test_concolic_runs_1_to_13(action, team, deductions, values, expected_id,
                               word):
    deduction_id, errors, _ = run(action, team, deductions, **values)
    assert deduction_id == expected_id
    assert word in errors
