# Technique: Symbolic execution
# Tool(s): pytest, coverage.py (path conditions solved by hand)
# Owner: Ismail Mahomed
# Functions under test: update_team_records and its helper rebuild_table (Ismail-2)
# Trees and path conditions: docs/symbolic/im248/IM_update_records.md
#
# Symbols: RH, RA rows; EH, EA expunged flags; P previous result;
#          K, H, A type, home goals and away goals of the new result;
#          KP, HP, AP the same for the previous result
# Each test input is a solution of one path condition (PC).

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


# Ismail-2 AC1 | Symbolic execution PC1 to PC3
# Input: PC1 RH=None, RA=None | PC2 RH=None, RA exists | PC3 RH exists, RA=None
# Expected: 2, 1 and 1 errors, totals unchanged
@pytest.mark.parametrize("home_missing, away_missing, count", [
    (True, True, 2), (True, False, 1), (False, True, 1)])
def test_symbolic_pc1_to_pc3(home_missing, away_missing, count):
    home, away = start_rows()
    errors = update_team_records(None if home_missing else home,
                                 None if away_missing else away,
                                 HOME_WIN[0], 4, 2, 1)
    assert len(errors) == count
    assert totals(home) == totals(away) == (10,) * 7


# Ismail-2 AC7 | Symbolic execution PC4: rows exist, EH or EA
# Input: EH=True, EA=False | Expected: no errors, totals unchanged
def test_symbolic_pc4():
    home, away = start_rows()
    home.expunged = True
    assert update_team_records(home, away, HOME_WIN[0], 4, 2, 1) == []
    assert totals(home) == totals(away) == (10,) * 7


# Ismail-2 AC2-6 | Symbolic execution PC5 to PC8 (rows valid, P=None)
# Input: PC5 K=BOTH_FORFEIT | PC6 H>A: 1-0 | PC7 H<A: 0-1 | PC8 H=A: 0-0
# Expected: the new result is added
@pytest.mark.parametrize("new", [BOTH_LOSE, HOME_WIN, AWAY_WIN, DRAW])
def test_symbolic_pc5_to_pc8(new):
    home, away = start_rows()
    assert update_team_records(home, away, new[0], 4, 2, 1) == []
    assert totals(home) == expected(new[1])
    assert totals(away) == expected(new[2])


# Ismail-2 AC8 | Symbolic execution PC9 to PC24 (rows valid, P given)
# Input: each of the 4 conditions on (KP, HP, AP) with each on (K, H, A)
# Expected: the previous result is taken away and the new one added
@pytest.mark.parametrize("previous", [BOTH_LOSE, HOME_WIN, AWAY_WIN, DRAW])
@pytest.mark.parametrize("new", [BOTH_LOSE, HOME_WIN, AWAY_WIN, DRAW])
def test_symbolic_pc9_to_pc24(previous, new):
    home, away = start_rows()
    assert update_team_records(home, away, new[0], 4, 2, 1, previous[0]) == []
    assert totals(home) == expected(new[1], previous[1])
    assert totals(away) == expected(new[2], previous[2])


# Ismail-2 rebuild_table | Symbolic execution PC1 to PC9
# Input: two teams, then 0 or 1 match and 0 or 1 deduction (loops limited to 1)
# Expected: points of T001 = match points - active deduction
@pytest.mark.parametrize("match_status, deduction_status, points", [
    (None, None, 0),                                              # PC1
    (None, DeductionStatus.SUSPENDED, 0),                         # PC2
    (None, DeductionStatus.ACTIVE, -5),                           # PC3
    (MatchStatus.SCHEDULED, None, 0),                             # PC4
    (MatchStatus.SCHEDULED, DeductionStatus.SUSPENDED, 0),        # PC5
    (MatchStatus.SCHEDULED, DeductionStatus.ACTIVE, -5),          # PC6
    (MatchStatus.PLAYED, None, 4),                                # PC7
    (MatchStatus.PLAYED, DeductionStatus.SUSPENDED, 4),           # PC8
    (MatchStatus.PLAYED, DeductionStatus.ACTIVE, -1),             # PC9
])
def test_symbolic_rebuild_pc1_to_pc9(match_status, deduction_status, points):
    matches = one_match(match_status) if match_status else []
    deductions = one_deduction(deduction_status) if deduction_status else []
    table = rebuild_table(TEAMS, matches, deductions, 4, 2, 1)
    assert table[0].points == points
