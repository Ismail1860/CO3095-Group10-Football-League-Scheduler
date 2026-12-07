# Technique: Branch coverage
# Tool(s): pytest, coverage.py (run with --branch)
# Owner: Ismail Mahomed
# Functions under test: update_team_records and its helper rebuild_table (Ismail-2)
# Goal: make every decision true and false. D4 and R5 join two conditions, so
# each condition is also made true and false.
#
# update_team_records decisions       rebuild_table decisions
#   D1 home_row is None                 R1 for each team
#   D2 away_row is None                 R2 for each match
#   D3 errors found                     R3 match PLAYED
#   D4 home or away row expunged        R4 for each deduction
#   D5 previous_result given            R5 team found and deduction ACTIVE
#   D6 for each step
#   D7 both teams forfeit
#   D8 home goals > away goals
#   D9 home goals < away goals

import pytest

from league.constants import DeductionStatus, MatchStatus, ResultType
from league.models import Match, PointsDeduction, Result, TableRow, Team
from league.results.IM_update_records import rebuild_table, update_team_records


BOTH = ResultType.BOTH_FORFEIT
# For each outcome: the result, then what it is worth with points 4/2/1 as
# (played, won, drawn, lost, goals for, goals against, points) home and away.
HOME_WIN = (Result("M001", 1, 0), (1, 1, 0, 0, 1, 0, 4), (1, 0, 0, 1, 0, 1, 1))
AWAY_WIN = (Result("M001", 0, 1), (1, 0, 0, 1, 0, 1, 1), (1, 1, 0, 0, 1, 0, 4))
DRAW = (Result("M001", 0, 0), (1, 0, 1, 0, 0, 0, 2), (1, 0, 1, 0, 0, 0, 2))
BOTH_LOSE = (Result("M001", 0, 0, BOTH), (1, 0, 0, 1, 0, 0, 0),
             (1, 0, 0, 1, 0, 0, 0))


def start_rows(**values):
    """Rows with 10 in every total, so taking a result away stays positive."""
    start = dict(played=10, won=10, drawn=10, lost=10, goals_for=10,
                 goals_against=10, points=10)
    start.update(values)
    return TableRow("T001", "Ashford", **start), TableRow("T002", "Barton", **start)


def totals(row):
    return (row.played, row.won, row.drawn, row.lost, row.goals_for,
            row.goals_against, row.points)


def expected(new, previous=(0,) * 7):
    """10 in every total, minus the previous result, plus the new one."""
    return tuple(10 - old + add for old, add in zip(previous, new))


TEAMS = [Team("T001", "Ashford", "ASH"), Team("T002", "Barton", "BAR")]


def one_match(status):
    """One 1-0 home win for T001, in the given status."""
    return [Match("M001", 1, "T001", "T002", status=status,
                  result=Result("M001", 1, 0))]


def one_deduction(status):
    """One 5-point deduction for T001, in the given status."""
    return [PointsDeduction("D001", "T001", 5, "Late accounts", status)]


# Ismail-2 AC1 | Branch coverage
# Input: one row missing at a time
# Expected: D1 true / D2 false, then D1 false / D2 true, D3 true, one error
@pytest.mark.parametrize("home_missing, word", [(True, "home"), (False, "away")])
def test_branch_d1_d2_d3(home_missing, word):
    home, away = start_rows()
    if home_missing:
        home = None
    else:
        away = None
    errors = update_team_records(home, away, HOME_WIN[0], 4, 2, 1)
    assert len(errors) == 1
    assert word in errors[0].lower()


# Ismail-2 AC7 | Branch coverage
# Input: home expunged, then away expunged
# Expected: D4 true through each condition, totals unchanged
@pytest.mark.parametrize("home_out, away_out", [(True, False), (False, True)])
def test_branch_d4_true(home_out, away_out):
    home, away = start_rows()
    home.expunged, away.expunged = home_out, away_out
    assert update_team_records(home, away, HOME_WIN[0], 4, 2, 1) == []
    assert totals(home) == totals(away) == (10,) * 7


# Ismail-2 AC2-6 | Branch coverage
# Input: one result of each outcome, no previous result
# Expected: D4 and D5 false, D6 entered once then left, and
#   both forfeit: D7 true     home win: D7 false, D8 true
#   away win: D8 false, D9 true     draw: D9 false
@pytest.mark.parametrize("new", [BOTH_LOSE, HOME_WIN, AWAY_WIN, DRAW])
def test_branch_d7_d8_d9(new):
    home, away = start_rows()
    assert update_team_records(home, away, new[0], 4, 2, 1) == []
    assert totals(home) == expected(new[1])
    assert totals(away) == expected(new[2])


# Ismail-2 AC8 | Branch coverage
# Input: away win replaced by a home win | Expected: D5 true, D6 repeated
def test_branch_d5_true():
    home, away = start_rows()
    assert update_team_records(home, away, HOME_WIN[0], 4, 2, 1,
                               AWAY_WIN[0]) == []
    assert totals(home) == expected(HOME_WIN[1], AWAY_WIN[1])
    assert totals(away) == expected(HOME_WIN[2], AWAY_WIN[2])


# Ismail-2 rebuild_table | Branch coverage
# Input: nothing at all | Expected: R1, R2 and R4 loops skipped, empty table
def test_branch_rebuild_loops_skipped():
    assert rebuild_table([], [], [], 4, 2, 1) == []


# Ismail-2 rebuild_table | Branch coverage
# Input: match PLAYED (R3 true) or SCHEDULED (R3 false)
# Expected: T001 has the 4 win points only when PLAYED
@pytest.mark.parametrize("status, points", [
    (MatchStatus.PLAYED, 4), (MatchStatus.SCHEDULED, 0)])
def test_branch_rebuild_r3(status, points):
    table = rebuild_table(TEAMS, one_match(status), [], 4, 2, 1)
    assert table[0].points == points


# Ismail-2 rebuild_table | Branch coverage
# Input: ACTIVE deduction (R5 true), REVERSED deduction (R5 false), then an
# ACTIVE deduction when the team is not in the league (R5 false)
# Expected: -5 points only in the first case
@pytest.mark.parametrize("teams, status, points", [
    (TEAMS, DeductionStatus.ACTIVE, [-5, 0]),
    (TEAMS, DeductionStatus.REVERSED, [0, 0]),
    (TEAMS[1:], DeductionStatus.ACTIVE, [0]),
])
def test_branch_rebuild_r5(teams, status, points):
    table = rebuild_table(teams, [], one_deduction(status), 4, 2, 1)
    assert [row.points for row in table] == points
