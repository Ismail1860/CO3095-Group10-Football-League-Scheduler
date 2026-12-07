# Technique: Boundary value analysis
# Tool(s): pytest, coverage.py
# Owner: Ismail Mahomed
# Functions under test: update_team_records and its helper rebuild_table (Ismail-2)
#
# Boundaries:
#   goal margin   -1, 0, +1 (away win, draw, home win meet at 0)
#   score size    0-0 (smallest), 30-0 and 0-30 (largest allowed by Ismail-1)
#   counters      an override that brings a counter back to 0
#   list sizes    rebuild_table with 0 and 1 teams
#   net points    deduction one below, equal to and one above the points won

import pytest

from league.constants import MatchStatus
from league.models import Match, PointsDeduction, Result, TableRow, Team
from league.results.IM_update_records import rebuild_table, update_team_records


def new_rows():
    return TableRow("T001", "Ashford"), TableRow("T002", "Barton")


# Ismail-2 AC2-4 | Boundary value analysis
# Input: margins of -1, 0 and +1 at low and high scores, points 3/1/0
# Expected: points change over exactly at a margin of 0
@pytest.mark.parametrize("home_goals, away_goals, home_pts, away_pts", [
    (0, 1, 0, 3), (0, 0, 1, 1), (1, 0, 3, 0),
    (29, 30, 0, 3), (30, 30, 1, 1), (30, 29, 3, 0),
])
def test_points_around_zero_margin(home_goals, away_goals, home_pts, away_pts):
    home, away = new_rows()
    update_team_records(home, away, Result("M001", home_goals, away_goals),
                        3, 1, 0)
    assert (home.points, away.points) == (home_pts, away_pts)


# Ismail-2 AC9 | Boundary value analysis
# Input: smallest and largest scores | Expected: goals for, against, difference
@pytest.mark.parametrize("home_goals, away_goals, home_gd, away_gd", [
    (0, 0, 0, 0), (5, 0, 5, -5), (30, 0, 30, -30), (0, 30, -30, 30),
])
def test_goal_difference_limits(home_goals, away_goals, home_gd, away_gd):
    home, away = new_rows()
    update_team_records(home, away, Result("M001", home_goals, away_goals),
                        3, 1, 0)
    assert (home.goals_for, home.goals_against) == (home_goals, away_goals)
    assert (away.goals_for, away.goals_against) == (away_goals, home_goals)
    assert (home.goal_difference, away.goal_difference) == (home_gd, away_gd)


# Ismail-2 AC8 | Boundary value analysis
# Input: a single 1-0 result replaced by the smallest change, 0-0
# Expected: still 1 match played, the win counter is back to exactly 0
def test_override_returns_counter_to_zero():
    home, away = new_rows()
    old = Result("M001", 1, 0)
    update_team_records(home, away, old, 3, 1, 0)
    update_team_records(home, away, Result("M001", 0, 0), 3, 1, 0, old)
    assert home == TableRow("T001", "Ashford", played=1, drawn=1, points=1,
                            home_drawn=1)
    assert away == TableRow("T002", "Barton", played=1, drawn=1, points=1,
                            away_drawn=1)


# Ismail-2 rebuild_table | Boundary value analysis
# Input: no teams, no matches, no deductions | Expected: empty table
def test_rebuild_with_nothing():
    assert rebuild_table([], [], [], 3, 1, 0) == []


# Ismail-2 rebuild_table | Boundary value analysis
# Input: one team and nothing else | Expected: one blank row
def test_rebuild_with_one_team():
    table = rebuild_table([Team("T001", "Ashford", "ASH")], [], [], 3, 1, 0)
    assert table == [TableRow("T001", "Ashford")]


# Ismail-2 rebuild_table | Boundary value analysis
# Input: one win (3 points) and one deduction of 2, 3 or 4 points
# Expected: net points 1, 0 and -1
@pytest.mark.parametrize("deducted, net", [(2, 1), (3, 0), (4, -1)])
def test_rebuild_net_points_around_zero(deducted, net):
    teams = [Team("T001", "Ashford", "ASH"), Team("T002", "Barton", "BAR")]
    match = Match("M001", 1, "T001", "T002", status=MatchStatus.PLAYED,
                  result=Result("M001", 1, 0))
    deduction = PointsDeduction("D001", "T001", deducted, "Late accounts")
    table = rebuild_table(teams, [match], [deduction], 3, 1, 0)
    assert (table[0].points, table[0].points_deducted) == (net, deducted)
    assert (table[1].points, table[1].points_deducted) == (0, 0)
