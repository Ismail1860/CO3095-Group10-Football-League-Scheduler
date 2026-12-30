# Technique: Category partition
# Tool(s): pytest, coverage.py
# Owner: Ismail Mahomed
# Function under test: process_deduction (Ismail-5)
#
# Categories and choices:
#   Action          apply | reverse | other [error]
#   Team            known | unknown [error]
#   Withdrawn       no | yes [error when applying]
#   Points          1 | 15 | 30 | 0 [error] | 31 [error]
#   Reason          given | missing [error]
#   Suspended       no | yes
#   Target status   ACTIVE | SUSPENDED | REVERSED [error]
#   Target team     this team | another team [error]
#   Deduction ID    given | missing [error]
#
# Constraints: points, reason and suspended only matter when applying; the
# target choices only when reversing. Error choices are tested once each.

import pytest

from league.constants import DeductionAction, DeductionStatus
from league.models import PointsDeduction, TableRow
from league.results.IM_points_deduction import process_deduction

APPLY, REVERSE = DeductionAction.APPLY, DeductionAction.REVERSE
ACTIVE = DeductionStatus.ACTIVE
SUSPENDED = DeductionStatus.SUSPENDED
REVERSED = DeductionStatus.REVERSED


def row(**values):
    return TableRow("T001", "Ashford", **values)


def deduction(deduction_id, status=ACTIVE, team_id="T001", points=5):
    return PointsDeduction(deduction_id, team_id, points, "Late accounts",
                           status)


def assert_rejected(outcome, word):
    """No ID is returned and the single error mentions the cause."""
    deduction_id, errors = outcome
    assert deduction_id is None
    assert len(errors) == 1
    assert word in errors[0].lower()


# Ismail-5 AC2-6, AC8 | Category partition (apply frames)
# Input: points x suspended, team not withdrawn, reason given
# Expected: recorded with the right status
@pytest.mark.parametrize("points", [1, 15, 30])
@pytest.mark.parametrize("suspended, status", [(False, ACTIVE),
                                               (True, SUSPENDED)])
def test_apply_frames(points, suspended, status):
    deductions = [deduction("D001", REVERSED)]
    assert process_deduction(APPLY, row(), deductions, points, "Crowd",
                             suspended) == ("D002", [])
    assert deductions[1] == PointsDeduction("D002", "T001", points, "Crowd",
                                            status)


# Ismail-5 AC7, AC9 | Category partition (reverse frames)
# Input: target status x team withdrawn or not, target is this team's
# Expected: reversed
@pytest.mark.parametrize("status", [ACTIVE, SUSPENDED])
@pytest.mark.parametrize("withdrawn", [False, True])
def test_reverse_frames(status, withdrawn):
    deductions = [deduction("D001", status)]
    assert process_deduction(REVERSE, row(withdrawn=withdrawn), deductions,
                             deduction_id="D001") == ("D001", [])
    assert deductions[0].status == REVERSED


# Ismail-5 AC1-4, AC7, AC9-10 | Category partition (error frames)
# Input: one error choice per frame, everything else valid
# Expected: rejected with that cause, list unchanged
@pytest.mark.parametrize("action, team, values, word", [
    (APPLY, None, dict(points=4, reason="Crowd"), "league"),
    (APPLY, row(withdrawn=True), dict(points=4, reason="Crowd"), "withdrawn"),
    (APPLY, row(), dict(points=0, reason="Crowd"), "at least 1"),
    (APPLY, row(), dict(points=31, reason="Crowd"), "30"),
    (APPLY, row(), dict(points=4, suspended=True), "reason"),
    (REVERSE, None, dict(deduction_id="D001"), "league"),
    (REVERSE, row(), dict(), "id"),
    (REVERSE, row(), dict(deduction_id="D002"), "no deduction"),
    (REVERSE, row(), dict(deduction_id="D003"), "already"),
    ("suspend", row(), dict(deduction_id="D001"), "action"),
])
def test_error_frames(action, team, values, word):
    deductions = [deduction("D001"), deduction("D002", team_id="T002"),
                  deduction("D003", REVERSED)]
    before = [deduction("D001"), deduction("D002", team_id="T002"),
              deduction("D003", REVERSED)]
    assert_rejected(process_deduction(action, team, deductions, **values), word)
    assert deductions == before
