# Technique: Equivalence partitioning
# Tool(s): pytest, coverage.py
# Owner: Ismail Mahomed
# Function under test: process_deduction (Ismail-5)
#
# Partitions:
#   action        E1 apply  E2 reverse  E3 anything else (invalid)
#   team          E4 in the league  E5 unknown (invalid)
#   withdrawn     E6 no  E7 yes, applying (invalid)  E8 yes, reversing (valid)
#   points        E9 1 to 30  E10 below 1 (invalid)  E11 over 30 (invalid)
#   reason        E12 given  E13 missing or blank (invalid)
#   suspended     E14 no  E15 yes
#   deduction ID  E16 an ACTIVE deduction of this team  E17 a SUSPENDED one
#                 E18 missing (invalid)  E19 unknown (invalid)
#                 E20 another team's (invalid)  E21 already REVERSED (invalid)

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


# Ismail-5 AC1, AC11 | Equivalence partitioning (E1, E4, E6, E9, E12, E14)
# Input: apply 4 points for "Late accounts" to Ashford, no deductions yet
# Expected: ID D001, an ACTIVE deduction recorded; the rebuilt table shows -4
def test_apply_records_active_deduction():
    deductions = []
    assert process_deduction(APPLY, row(), deductions, 4, "Late accounts") == (
        "D001", [])
    assert deductions == [PointsDeduction("D001", "T001", 4, "Late accounts")]
    table = rebuild_table([Team("T001", "Ashford", "ASH")], [], deductions,
                          3, 1, 0)
    assert (table[0].points, table[0].points_deducted) == (-4, 4)


# Ismail-5 AC1 | Equivalence partitioning (E5)
# Input: row None | Expected: rejected, nothing recorded
def test_unknown_team_rejected():
    deductions = []
    assert_rejected(process_deduction(APPLY, None, deductions, 4, "Crowd"),
                    "league")
    assert deductions == []


# Ismail-5 AC2 | Equivalence partitioning (E10)
# Input: 0 points, then -3 points | Expected: rejected, nothing recorded
@pytest.mark.parametrize("points", [0, -3])
def test_points_below_one_rejected(points):
    deductions = []
    assert_rejected(process_deduction(APPLY, row(), deductions, points,
                                      "Crowd"), "at least 1")
    assert deductions == []


# Ismail-5 AC3 | Equivalence partitioning (E11)
# Input: 45 points | Expected: rejected
def test_points_over_thirty_rejected():
    assert_rejected(process_deduction(APPLY, row(), [], 45, "Crowd"), "30")


# Ismail-5 AC4 | Equivalence partitioning (E13)
# Input: no reason, then a reason of only spaces | Expected: rejected
@pytest.mark.parametrize("reason", [None, "   "])
def test_reason_required(reason):
    assert_rejected(process_deduction(APPLY, row(), [], 4, reason), "reason")


# Ismail-5 AC5-6 | Equivalence partitioning (E9)
# Input: 9 points from a team that has not played yet (season not started),
# then 12 points from a team that has won one game (3 points)
# Expected: both accepted; the rebuilt tables show -9 each time
@pytest.mark.parametrize("games, points", [(0, 9), (1, 12)])
def test_total_can_go_negative(games, points):
    deductions = []
    deduction_id, errors = process_deduction(APPLY, row(points=3 * games),
                                             deductions, points, "Crowd")
    assert (deduction_id, errors) == ("D001", [])
    teams = [Team("T001", "Ashford", "ASH"), Team("T002", "Barton", "BAR")]
    matches = [Match("M001", 1, "T001", "T002", status=MatchStatus.PLAYED,
                     result=Result("M001", 1, 0))][:games]
    assert rebuild_table(teams, matches, deductions, 3, 1, 0)[0].points == -9


# Ismail-5 AC7 | Equivalence partitioning (E7)
# Input: apply to a withdrawn team | Expected: rejected
def test_withdrawn_team_cannot_be_deducted():
    assert_rejected(process_deduction(APPLY, row(withdrawn=True), [], 4,
                                      "Crowd"), "withdrawn")


# Ismail-5 AC8 | Equivalence partitioning (E15)
# Input: apply 6 points, suspended | Expected: recorded as SUSPENDED and the
# rebuilt table is not changed
def test_suspended_deduction_recorded_not_applied():
    deductions = []
    assert process_deduction(APPLY, row(), deductions, 6, "Crowd", True) == (
        "D001", [])
    assert deductions[0].status == SUSPENDED
    table = rebuild_table([Team("T001", "Ashford", "ASH")], [], deductions,
                          3, 1, 0)
    assert (table[0].points, table[0].points_deducted) == (0, 0)


# Ismail-5 AC9, AC11 | Equivalence partitioning (E2, E16)
# Input: reverse Ashford's ACTIVE deduction D002
# Expected: D002 returned and now REVERSED; D001 untouched; the rebuilt
# table no longer takes the points off
def test_reverse_active_deduction():
    deductions = [deduction("D001", team_id="T002"), deduction("D002")]
    assert process_deduction(REVERSE, row(), deductions,
                             deduction_id="D002") == ("D002", [])
    assert [d.status for d in deductions] == [ACTIVE, REVERSED]
    table = rebuild_table([Team("T001", "Ashford", "ASH")], [], deductions,
                          3, 1, 0)
    assert table[0].points == 0


# Ismail-5 AC8-9 | Equivalence partitioning (E17)
# Input: reverse a SUSPENDED deduction | Expected: REVERSED
def test_reverse_suspended_deduction():
    deductions = [deduction("D001", SUSPENDED)]
    assert process_deduction(REVERSE, row(), deductions,
                             deduction_id="D001") == ("D001", [])
    assert deductions[0].status == REVERSED


# Ismail-5 AC7, AC9 | Equivalence partitioning (E8)
# Input: reverse a deduction of a withdrawn team | Expected: allowed
def test_withdrawn_team_can_appeal():
    deductions = [deduction("D001")]
    assert process_deduction(REVERSE, row(withdrawn=True), deductions,
                             deduction_id="D001") == ("D001", [])


# Ismail-5 AC9 | Equivalence partitioning (E18)
# Input: reverse with no ID | Expected: rejected, list unchanged
def test_reverse_needs_id():
    deductions = [deduction("D001")]
    assert_rejected(process_deduction(REVERSE, row(), deductions), "id")
    assert deductions == [deduction("D001")]


# Ismail-5 AC9 | Equivalence partitioning (E19, E20)
# Input: an ID that does not exist, then another team's deduction
# Expected: rejected, list unchanged
@pytest.mark.parametrize("deduction_id", ["D009", "D002"])
def test_reverse_unknown_id(deduction_id):
    deductions = [deduction("D001"), deduction("D002", team_id="T002")]
    before = [deduction("D001"), deduction("D002", team_id="T002")]
    assert_rejected(process_deduction(REVERSE, row(), deductions,
                                      deduction_id=deduction_id), "no deduction")
    assert deductions == before


# Ismail-5 AC10 | Equivalence partitioning (E21)
# Input: reverse a deduction that is already REVERSED | Expected: rejected
def test_reverse_twice_rejected():
    deductions = [deduction("D001", REVERSED)]
    assert_rejected(process_deduction(REVERSE, row(), deductions,
                                      deduction_id="D001"), "already")


# Ismail-5 | Equivalence partitioning (E3)
# Input: action "cancel" | Expected: rejected as an unknown action
def test_unknown_action_rejected():
    assert_rejected(process_deduction("cancel", row(), [], 4, "Crowd"),
                    "action")


# Ismail-5 AC2 | Equivalence partitioning (E10)
# Input: apply with the points left out (default 0)
# Expected: rejected, nothing recorded
def test_points_left_out_rejected():
    deductions = []
    assert_rejected(process_deduction(APPLY, row(), deductions,
                                      reason="Crowd"), "at least 1")
    assert deductions == []
