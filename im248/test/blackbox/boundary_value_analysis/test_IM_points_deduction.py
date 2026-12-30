# Technique: Boundary value analysis
# Tool(s): pytest, coverage.py
# Owner: Ismail Mahomed
# Function under test: process_deduction (Ismail-5)
#
# Boundaries:
#   points        lower limit 1: 0, 1, 2   upper limit 30: 29, 30, 31
#   reason        empty, one space, one character
#   new ID        0, 1 and 9 deductions already recorded (D001, D002, D010)
#   net points    a deduction one below, equal to and one above the points won

import pytest

from league.constants import DeductionAction, DeductionStatus, MatchStatus
from league.models import Match, PointsDeduction, Result, TableRow, Team
from league.results.IM_points_deduction import process_deduction
from league.results.IM_update_records import rebuild_table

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


# Ismail-5 AC2-3 | Boundary value analysis
# Input: points 1, 2, 29 and 30 | Expected: recorded with those points
@pytest.mark.parametrize("points", [1, 2, 29, 30])
def test_points_inside_limits(points):
    deductions = []
    assert process_deduction(APPLY, row(), deductions, points, "Crowd") == (
        "D001", [])
    assert deductions[0].points == points


# Ismail-5 AC2-3 | Boundary value analysis
# Input: points 0 and 31, just outside the limits | Expected: rejected
@pytest.mark.parametrize("points, word", [(0, "at least 1"), (31, "30")])
def test_points_outside_limits(points, word):
    deductions = []
    assert_rejected(process_deduction(APPLY, row(), deductions, points,
                                      "Crowd"), word)
    assert deductions == []


# Ismail-5 AC4 | Boundary value analysis
# Input: reason "" and " " (rejected), then "x" (shortest accepted)
# Expected: as listed
@pytest.mark.parametrize("reason, accepted", [("", False), (" ", False),
                                              ("x", True)])
def test_reason_length(reason, accepted):
    deduction_id, errors = process_deduction(APPLY, row(), [], 4, reason)
    assert (deduction_id is not None) == accepted
    assert (errors == []) == accepted


# Ismail-5 AC9 | Boundary value analysis
# Input: 0, 1 and 9 deductions already recorded
# Expected: new IDs D001, D002 and D010
@pytest.mark.parametrize("count, new_id", [(0, "D001"), (1, "D002"),
                                           (9, "D010")])
def test_new_id_follows_count(count, new_id):
    deductions = [deduction("D%03d" % (n + 1)) for n in range(count)]
    assert process_deduction(APPLY, row(), deductions, 4, "Crowd") == (
        new_id, [])
    assert deductions[-1].deduction_id == new_id


# Ismail-5 AC6 | Boundary value analysis
# Input: a team with 3 points from a win; deduction of 2, 3 and 4
# Expected: net points 1, 0 and -1 after the table is rebuilt
@pytest.mark.parametrize("points, net", [(2, 1), (3, 0), (4, -1)])
def test_net_points_around_zero(points, net):
    deductions = []
    process_deduction(APPLY, row(points=3), deductions, points, "Crowd")
    teams = [Team("T001", "Ashford", "ASH"), Team("T002", "Barton", "BAR")]
    match = Match("M001", 1, "T001", "T002", status=MatchStatus.PLAYED,
                  result=Result("M001", 1, 0))
    table = rebuild_table(teams, [match], deductions, 3, 1, 0)
    assert table[0].points == net
