# Technique: Path coverage
# Tool(s): pytest, coverage.py
# Owner: Ismail Mahomed
# Functions under test: update_team_records and its helper rebuild_table (Ismail-2)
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
#
# update_team_records: cyclomatic complexity 9 + 1 = 10, so a basis set has 10
# paths. Nine are feasible (B1 to B9). The tenth would skip the D6 loop, which
# cannot happen because there is always at least one step. All 24 feasible
# paths are run in the symbolic_execution package.
#
# rebuild_table: cyclomatic complexity 5 + 1 = 6, all six feasible (B10 to B15).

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


# Ismail-2 AC1 | Path coverage B1 to B3
# Input: rows missing as listed | Expected: one error per missing team
@pytest.mark.parametrize("home_missing, away_missing, count", [
    (True, False, 1),  # B1: D1T D2F D3T
    (False, True, 1),  # B2: D1F D2T D3T
    (True, True, 2),   # B3: D1T D2T D3T
])
def test_paths_b1_to_b3(home_missing, away_missing, count):
    home, away = start_rows()
    errors = update_team_records(None if home_missing else home,
                                 None if away_missing else away,
                                 HOME_WIN[0], 4, 2, 1)
    assert len(errors) == count
    assert totals(home) == totals(away) == (10,) * 7


# Ismail-2 AC7 | Path coverage B4: D1F D2F D3F D4T
# Input: both rows expunged | Expected: no errors, totals unchanged
def test_path_b4():
    home, away = start_rows(expunged=True)
    assert update_team_records(home, away, HOME_WIN[0], 4, 2, 1) == []
    assert totals(home) == totals(away) == (10,) * 7


# Ismail-2 AC2-6 | Path coverage B5 to B8 (D4F D5F, one pass of the loop)
# Input: one result of each outcome | Expected: that result is added
@pytest.mark.parametrize("new", [
    BOTH_LOSE,  # B5: D7T
    HOME_WIN,   # B6: D7F D8T
    AWAY_WIN,   # B7: D7F D8F D9T
    DRAW,       # B8: D7F D8F D9F
])
def test_paths_b5_to_b8(new):
    home, away = start_rows()
    assert update_team_records(home, away, new[0], 4, 2, 1) == []
    assert totals(home) == expected(new[1])
    assert totals(away) == expected(new[2])


# Ismail-2 AC8 | Path coverage B9: D5T, two passes of the loop
# Input: draw replaced by a home win | Expected: draw taken away, win added
def test_path_b9():
    home, away = start_rows()
    assert update_team_records(home, away, HOME_WIN[0], 4, 2, 1, DRAW[0]) == []
    assert totals(home) == expected(HOME_WIN[1], DRAW[1])
    assert totals(away) == expected(HOME_WIN[2], DRAW[2])


# Ismail-2 rebuild_table | Path coverage B10 to B15
# Input: teams, matches and deductions as listed, points 4/2/1
# Expected: points per row
@pytest.mark.parametrize("teams, matches, deductions, points", [
    # B10: every loop skipped
    ([], [], [], []),
    # B11: R1 loop only
    (TEAMS, [], [], [0, 0]),
    # B12: one match, R3 false
    (TEAMS, one_match(MatchStatus.POSTPONED), [], [0, 0]),
    # B13: one match, R3 true
    (TEAMS, one_match(MatchStatus.PLAYED), [], [4, 1]),
    # B14: one deduction, R5 false
    (TEAMS, [], one_deduction(DeductionStatus.SUSPENDED), [0, 0]),
    # B15: one deduction, R5 true
    (TEAMS, [], one_deduction(DeductionStatus.ACTIVE), [-5, 0]),
])
def test_rebuild_paths_b10_to_b15(teams, matches, deductions, points):
    table = rebuild_table(teams, matches, deductions, 4, 2, 1)
    assert [row.points for row in table] == points
