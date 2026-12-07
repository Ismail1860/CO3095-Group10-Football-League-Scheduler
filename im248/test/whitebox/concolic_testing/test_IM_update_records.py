# Technique: Concolic testing
# Tool(s): pytest, coverage.py (constraints negated and solved by hand)
# Owner: Ismail Mahomed
# Functions under test: update_team_records and its helper rebuild_table (Ismail-2)
# Run tables: docs/symbolic/im248/IM_update_records.md
#
# Start from a concrete seed, record the path condition, negate the last
# constraint whose other side has not been explored, solve it, and run again.
# Inputs the kept constraints do not mention go back to their seed value.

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


# Ismail-2 AC1 | Concolic testing runs 1 to 3
# Input: run 1 (seed) both rows None
#        run 2 negate RA=None -> away row exists
#        run 3 negate RH=None -> home row exists, away back to None
# Expected: 2, 1 and 1 errors, totals unchanged
@pytest.mark.parametrize("home_missing, away_missing, count", [
    (True, True, 2), (True, False, 1), (False, True, 1)])
def test_concolic_runs_1_to_3(home_missing, away_missing, count):
    home, away = start_rows(expunged=True)
    errors = update_team_records(None if home_missing else home,
                                 None if away_missing else away,
                                 BOTH_LOSE[0], 4, 2, 1, BOTH_LOSE[0])
    assert len(errors) == count
    assert totals(home) == totals(away) == (10,) * 7


# Ismail-2 AC7 | Concolic testing run 4
# Input: negate RA=None -> both rows exist (both expunged, from the seed)
# Expected: no errors, totals unchanged
def test_concolic_run_4():
    home, away = start_rows(expunged=True)
    assert update_team_records(home, away, BOTH_LOSE[0], 4, 2, 1,
                               BOTH_LOSE[0]) == []
    assert totals(home) == totals(away) == (10,) * 7


# Ismail-2 AC2-6, AC8 | Concolic testing runs 5 to 20
# Input: run 5 negates the expunged check; then the new result goes through
# both forfeit, draw 0-0, away win 0-1, home win 1-0 as its constraints are
# negated, and the previous result then moves on in the same order
# Expected: the previous result is taken away and the new one added
@pytest.mark.parametrize("previous, new", [
    (BOTH_LOSE, BOTH_LOSE), (BOTH_LOSE, DRAW),      # runs 5, 6
    (BOTH_LOSE, AWAY_WIN), (BOTH_LOSE, HOME_WIN),   # runs 7, 8
    (DRAW, BOTH_LOSE), (DRAW, DRAW),                # runs 9, 10
    (DRAW, AWAY_WIN), (DRAW, HOME_WIN),             # runs 11, 12
    (AWAY_WIN, BOTH_LOSE), (AWAY_WIN, DRAW),        # runs 13, 14
    (AWAY_WIN, AWAY_WIN), (AWAY_WIN, HOME_WIN),     # runs 15, 16
    (HOME_WIN, BOTH_LOSE), (HOME_WIN, DRAW),        # runs 17, 18
    (HOME_WIN, AWAY_WIN), (HOME_WIN, HOME_WIN),     # runs 19, 20
])
def test_concolic_runs_5_to_20(previous, new):
    home, away = start_rows()
    assert update_team_records(home, away, new[0], 4, 2, 1, previous[0]) == []
    assert totals(home) == expected(new[1], previous[1])
    assert totals(away) == expected(new[2], previous[2])


# Ismail-2 AC2-6 | Concolic testing runs 21 to 24
# Input: negate "previous result given" -> None, then the new result goes
# through the same four outcomes
# Expected: only the new result is added; nothing is left to negate
@pytest.mark.parametrize("new", [BOTH_LOSE, DRAW, AWAY_WIN, HOME_WIN])
def test_concolic_runs_21_to_24(new):
    home, away = start_rows()
    assert update_team_records(home, away, new[0], 4, 2, 1) == []
    assert totals(home) == expected(new[1])
    assert totals(away) == expected(new[2])


# Ismail-2 rebuild_table | Concolic testing runs 1 to 9
# Input: two teams; seed has no match and no deduction (loops limited to 1)
# Expected: points of T001 as listed, points 4/2/1
@pytest.mark.parametrize("match_status, deduction_status, points", [
    (None, None, 0),                                        # run 1, seed
    (None, DeductionStatus.SUSPENDED, 0),                   # run 2, add a deduction
    (None, DeductionStatus.ACTIVE, -5),                     # run 3, make it ACTIVE
    (MatchStatus.SCHEDULED, None, 0),                       # run 4, add a match
    (MatchStatus.SCHEDULED, DeductionStatus.SUSPENDED, 0),  # run 5
    (MatchStatus.SCHEDULED, DeductionStatus.ACTIVE, -5),    # run 6
    (MatchStatus.PLAYED, None, 4),                          # run 7, make it PLAYED
    (MatchStatus.PLAYED, DeductionStatus.SUSPENDED, 4),     # run 8
    (MatchStatus.PLAYED, DeductionStatus.ACTIVE, -1),       # run 9
])
def test_concolic_rebuild_runs_1_to_9(match_status, deduction_status, points):
    matches = one_match(match_status) if match_status else []
    deductions = one_deduction(deduction_status) if deduction_status else []
    table = rebuild_table(TEAMS, matches, deductions, 4, 2, 1)
    assert table[0].points == points
