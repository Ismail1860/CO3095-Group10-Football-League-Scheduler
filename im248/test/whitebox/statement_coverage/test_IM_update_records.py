# Technique: Statement coverage
# Tool(s): pytest, coverage.py
# Owner: Ismail Mahomed
# Functions under test: update_team_records and its helper rebuild_table (Ismail-2)
# Goal: run every statement at least once with as few tests as possible.

from league.constants import MatchStatus, ResultType
from league.models import Match, PointsDeduction, Result, TableRow, Team
from league.results.IM_update_records import rebuild_table, update_team_records


# Ismail-2 AC1 | Statement coverage
# Input: both rows None
# Expected: both error statements and "return errors" run, two errors
def test_statement_missing_teams():
    errors = update_team_records(None, None, Result("M001", 1, 0), 3, 1, 0)
    assert len(errors) == 2


# Ismail-2 AC7 | Statement coverage
# Input: home row expunged | Expected: early "return []", rows unchanged
def test_statement_expunged():
    home = TableRow("T001", "Ashford", expunged=True)
    away = TableRow("T002", "Barton")
    assert update_team_records(home, away, Result("M001", 1, 0), 3, 1, 0) == []
    assert away == TableRow("T002", "Barton")


# Ismail-2 AC2, AC4, AC8 | Statement coverage
# Input: 1-0 already counted, overridden by 0-0
# Expected: the home win, draw and "take away" statements run; 1 point each
def test_statement_override_home_win_with_draw():
    home = TableRow("T001", "Ashford", played=1, won=1, goals_for=1,
                    goal_difference=1, points=3, home_won=1)
    away = TableRow("T002", "Barton", played=1, lost=1, goals_against=1,
                    goal_difference=-1, away_lost=1)
    assert update_team_records(home, away, Result("M001", 0, 0), 3, 1, 0,
                               Result("M001", 1, 0)) == []
    assert home == TableRow("T001", "Ashford", played=1, drawn=1, points=1,
                            home_drawn=1)
    assert away == TableRow("T002", "Barton", played=1, drawn=1, points=1,
                            away_drawn=1)


# Ismail-2 AC3, AC6, rebuild_table | Statement coverage
# Input: a 0-1 away win, a match both teams forfeited, and a 2-point deduction
# for T002
# Expected: the away win, both-forfeit and every rebuild_table statement run;
# T001 has 0 points, T002 has 3 - 2 = 1
def test_statement_rebuild():
    teams = [Team("T001", "Ashford", "ASH"), Team("T002", "Barton", "BAR")]
    matches = [
        Match("M001", 1, "T001", "T002", status=MatchStatus.PLAYED,
              result=Result("M001", 0, 1)),
        Match("M002", 2, "T002", "T001", status=MatchStatus.PLAYED,
              result=Result("M002", 0, 0, ResultType.BOTH_FORFEIT)),
    ]
    deductions = [PointsDeduction("D001", "T002", 2, "Late accounts")]
    assert rebuild_table(teams, matches, deductions, 3, 1, 0) == [
        TableRow("T001", "Ashford", played=2, lost=2, goals_against=1,
                 goal_difference=-1, home_lost=1, away_lost=1),
        TableRow("T002", "Barton", played=2, won=1, lost=1, goals_for=1,
                 goal_difference=1, points=1, points_deducted=2, away_won=1,
                 home_lost=1),
    ]
