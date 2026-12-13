# Technique: Branch coverage
# Tool(s): pytest, coverage.py (run with --branch)
# Owner: Ismail Mahomed
# Function under test: process_deduction (Ismail-5)
# Goal: take both sides of every decision, and each condition inside D6 and
# D11 both ways. The D10 loop is run 0 times and more than once.
#
#   D1 row is None           D8  action is reverse
#   D2 action is apply       D9  deduction ID missing
#   D3 team withdrawn        D10 for each deduction
#   D4 points < 1            D11 same ID and same team
#   D5 points > 30           D12 nothing found
#   D6 reason missing/blank  D13 already REVERSED
#   D7 suspended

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


# Ismail-5 AC1-4, AC7 | Branch coverage
# Input: apply, with the one value that makes each check true
# Expected: rejected (D1, D3, D4, D5 true; D6 true through each condition)
@pytest.mark.parametrize("team, values, word", [
    (None, dict(points=4, reason="Crowd"), "league"),          # D1 true
    (row(True), dict(points=4, reason="Crowd"), "withdrawn"),  # D3 true
    (row(), dict(points=0, reason="Crowd"), "at least 1"),     # D4 true
    (row(), dict(points=31, reason="Crowd"), "30"),            # D5 true
    (row(), dict(points=4, reason=None), "reason"),            # D6 true, None
    (row(), dict(points=4, reason=" "), "reason"),             # D6 true, blank
])
def test_branch_apply_rejected(team, values, word):
    deduction_id, errors, deductions = run(APPLY, team, **values)
    assert (deduction_id, deductions) == (None, [])
    assert word in errors


# Ismail-5 AC8 | Branch coverage
# Input: valid apply, suspended or not
# Expected: D1-D6 false; D7 true gives SUSPENDED, false gives ACTIVE
@pytest.mark.parametrize("suspended, status", [(True, SUSPENDED),
                                               (False, ACTIVE)])
def test_branch_d7(suspended, status):
    deduction_id, errors, deductions = run(APPLY, row(), points=4,
                                           reason="Crowd", suspended=suspended)
    assert (deduction_id, errors) == ("D001", "")
    assert deductions[0].status == status


# Ismail-5 AC9-10 | Branch coverage
# Input: reverse, with the deductions and ID listed
# Expected: as listed
@pytest.mark.parametrize("deductions, deduction_id, expected_id, word", [
    # D2 false, D8 true, D9 true
    ([deduction()], None, None, "id"),
    # D10 run 0 times, D12 true
    ([], "D001", None, "no deduction"),
    # D11 false through the ID, then through the team; D12 true
    ([deduction("D002"), deduction("D001", team_id="T002")], "D001", None,
     "no deduction"),
    # D10 run twice, D11 true on the second, D12 false, D13 true
    ([deduction("D002"), deduction("D001", REVERSED)], "D001", None,
     "already"),
    # D13 false: reversed
    ([deduction("D002"), deduction("D001")], "D001", "D001", ""),
])
def test_branch_reverse(deductions, deduction_id, expected_id, word):
    result_id, errors, _ = run(REVERSE, row(), deductions,
                               deduction_id=deduction_id)
    assert result_id == expected_id
    assert word in errors


# Ismail-5 | Branch coverage
# Input: action "other" | Expected: D2 false, D8 false, rejected
def test_branch_d8_false():
    assert run("other", row())[:2] == (None,
                                       "unknown action 'other': use apply or reverse.")
