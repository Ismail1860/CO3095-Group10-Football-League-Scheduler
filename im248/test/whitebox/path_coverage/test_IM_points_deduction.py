# Technique: Path coverage
# Tool(s): pytest, coverage.py
# Owner: Ismail Mahomed
# Function under test: process_deduction (Ismail-5)
# Goal: cyclomatic complexity is 13 + 1 = 14, so a basis set has 14 paths.
# The only loop (D10) searches the list, so the paths below run it 0, 1 and
# 2 times. All 14 are feasible and no two run the same lines.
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


# Ismail-5 AC1-10 | Path coverage P1 to P14
# Input: action, team, deductions and other values as listed
# Expected: the ID returned (or None), a word from the error, and the
# statuses in the list afterwards
@pytest.mark.parametrize(
    "action, team, deductions, values, expected_id, word, statuses", [
        # P1: D1T
        (APPLY, None, [], dict(points=4, reason="Crowd"), None, "league", []),
        # P2: D1F D2T D3T
        (APPLY, row(True), [], dict(points=4, reason="Crowd"), None,
         "withdrawn", []),
        # P3: ... D4T
        (APPLY, row(), [], dict(points=-1, reason="Crowd"), None,
         "at least 1", []),
        # P4: ... D5T
        (APPLY, row(), [], dict(points=40, reason="Crowd"), None, "30", []),
        # P5: ... D6T
        (APPLY, row(), [], dict(points=4, reason=""), None, "reason", []),
        # P6: ... D6F D7T
        (APPLY, row(), [], dict(points=4, reason="Crowd", suspended=True),
         "D001", "", [SUSPENDED]),
        # P7: ... D6F D7F
        (APPLY, row(), [deduction()], dict(points=4, reason="Crowd"), "D002",
         "", [ACTIVE, ACTIVE]),
        # P8: D2F D8T D9T
        (REVERSE, row(), [deduction()], dict(), None, "id", [ACTIVE]),
        # P9: D9F, D10 run 0 times, D12T
        (REVERSE, row(), [], dict(deduction_id="D001"), None, "no deduction",
         []),
        # P10: D10 once, D11F, D12T
        (REVERSE, row(), [deduction("D002")], dict(deduction_id="D001"),
         None, "no deduction", [ACTIVE]),
        # P11: D10 once, D11T, D12F, D13T
        (REVERSE, row(), [deduction(status=REVERSED)],
         dict(deduction_id="D001"), None, "already", [REVERSED]),
        # P12: D10 once, D11T, D12F, D13F
        (REVERSE, row(), [deduction()], dict(deduction_id="D001"), "D001", "",
         [REVERSED]),
        # P13: D10 twice, D11F then D11T, D13F
        (REVERSE, row(), [deduction("D002"), deduction()],
         dict(deduction_id="D001"), "D001", "", [ACTIVE, REVERSED]),
        # P14: D2F D8F
        ("other", row(), [deduction()], dict(), None, "action", [ACTIVE]),
    ])
def test_paths(action, team, deductions, values, expected_id, word, statuses):
    deduction_id, errors, after = run(action, team, deductions, **values)
    assert deduction_id == expected_id
    assert word in errors
    assert [d.status for d in after] == statuses
