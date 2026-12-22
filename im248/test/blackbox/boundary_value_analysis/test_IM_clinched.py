# Technique: Boundary value analysis
# Tool(s): pytest, coverage.py
# Owner: Ismail Mahomed
# Function under test: check_clinched (Ismail-9)
#
# Boundaries:
#   rival's maximum     one below, equal to and one above the team's points
#   team's maximum      one below, equal to and one above the points of the
#                       team just above the relegation zone
#   games left          0 and 1
#   goal difference     equal, and one better (deciding a level finish)
#   relegation places   -1, 0, 1, and one below and equal to the teams left
#   table size          1 and 2 teams
#
# Win = 3 points. Table rows are given in table order.

import pytest

from league.constants import ClinchStatus, ClinchTarget
from league.models import TableRow
from league.results.IM_clinched import check_clinched

CHAMPION, NOT_DECIDED = ClinchStatus.CHAMPION, ClinchStatus.NOT_DECIDED
RELEGATED, SAFE = ClinchStatus.RELEGATED, ClinchStatus.SAFE
TITLE, RELEGATION = ClinchTarget.TITLE, ClinchTarget.RELEGATION


def table(*rows):
    """Rows from (team ID, points, goal difference[, withdrawn])."""
    return [TableRow(row[0], "Team " + row[0], points=row[1],
                     goal_difference=row[2],
                     withdrawn=len(row) > 3 and row[3])
            for row in rows]


def check(team_id, rows, games_left, target, relegation=1):
    """check_clinched with a win worth 3 points."""
    return check_clinched(team_id, rows, games_left, 3, relegation, target)


# Ismail-9 AC3-5, AC12 | Boundary value analysis
# Input: A on 30 with no games left; B with 1 game left can reach 29, 30
# or 31
# Expected: CHAMPION; NOT_DECIDED needing 1; NOT_DECIDED needing 2
@pytest.mark.parametrize("b_points, expected", [
    (26, (CHAMPION, 0, [])), (27, (NOT_DECIDED, 1, [])),
    (28, (NOT_DECIDED, 2, []))])
def test_rival_maximum_around_points(b_points, expected):
    rows = table(("A", 30, 10), ("B", b_points, 0), ("C", 0, 0))
    assert check("A", rows, {"B": 1}, TITLE) == expected


# Ismail-9 AC4 | Boundary value analysis
# Input: A and B level on 30; goal difference level or A one better; 0 or 1
# games left for one of them
# Expected: CHAMPION only when A is one better and nobody has a game left
@pytest.mark.parametrize("a_gd, games_left, expected", [
    (5, {}, (NOT_DECIDED, 1, [])),
    (6, {}, (CHAMPION, 0, [])),
    (6, {"A": 1}, (NOT_DECIDED, 1, [])),
])
def test_goal_difference_edges(a_gd, games_left, expected):
    rows = table(("A", 30, a_gd), ("B", 30, 5))
    assert check("A", rows, games_left, TITLE) == expected


# Ismail-9 AC6-7 | Boundary value analysis
# Input: C just above the zone on 25; D with 1 game left can reach 24, 25
# or 26
# Expected: RELEGATED; NOT_DECIDED (it can still draw level and overtake on
# goal difference); NOT_DECIDED
@pytest.mark.parametrize("d_points, expected", [
    (21, (RELEGATED, 0, [])), (22, (NOT_DECIDED, 4, [])),
    (23, (NOT_DECIDED, 3, []))])
def test_team_maximum_around_line(d_points, expected):
    rows = table(("A", 40, 20), ("B", 30, 5), ("C", 25, 0),
                 ("D", d_points, -9))
    assert check("D", rows, {"D": 1}, RELEGATION) == expected


# Ismail-9 AC7 | Boundary value analysis
# Input: C and D both on 25, nobody with a game left; C's goal difference
# level with D's or one better
# Expected: NOT_DECIDED, then RELEGATED
@pytest.mark.parametrize("c_gd, expected", [
    (-9, (NOT_DECIDED, 1, [])), (-8, (RELEGATED, 0, []))])
def test_level_with_line_goal_difference(c_gd, expected):
    rows = table(("A", 40, 20), ("B", 30, 5), ("C", 25, c_gd), ("D", 25, -9))
    assert check("D", rows, {}, RELEGATION) == expected


# Ismail-9 AC8, AC12 | Boundary value analysis
# Input: C on 25; D in the zone with 1 game left can reach 24, 25 or 26
# Expected: SAFE; NOT_DECIDED needing 1; NOT_DECIDED needing 2
@pytest.mark.parametrize("d_points, expected", [
    (21, (SAFE, 0, [])), (22, (NOT_DECIDED, 1, [])),
    (23, (NOT_DECIDED, 2, []))])
def test_zone_maximum_around_points(d_points, expected):
    rows = table(("A", 40, 20), ("B", 30, 5), ("C", 25, 0),
                 ("D", d_points, -9))
    assert check("C", rows, {"D": 1}, RELEGATION) == expected


# Ismail-9 AC6-8 | Boundary value analysis
# Input: 4 teams, relegation places -1, 0, 1, 3 and 4, nobody with a game
# left, checking D (bottom)
# Expected: -1 and 4 rejected; 0 SAFE; 1 and 3 RELEGATED
@pytest.mark.parametrize("places, status", [
    (-1, None), (0, SAFE), (1, RELEGATED), (3, RELEGATED), (4, None)])
def test_relegation_places_edges(places, status):
    rows = table(("A", 40, 20), ("B", 30, 5), ("C", 25, 0), ("D", 20, -9))
    result, _, errors = check("D", rows, {}, RELEGATION, places)
    assert result == status
    assert (errors == []) is (status is not None)


# Ismail-9 AC3, AC6 | Boundary value analysis
# Input: a table of 1 team, then 2 teams level with no games left
# Expected: the only team is CHAMPION; the second of two is RELEGATED with
# one relegation place
def test_smallest_tables():
    assert check("A", table(("A", 0, 0)), {}, TITLE) == (CHAMPION, 0, [])
    rows = table(("A", 3, 1), ("B", 3, 0))
    assert check("B", rows, {}, RELEGATION) == (RELEGATED, 0, [])
