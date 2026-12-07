# Technique: Boundary value analysis
# Tool(s): pytest, coverage.py
# Owner: Ismail Mahomed
# Function under test: compare_teams (Ismail-3)
#
# The boundary of every criterion is "level". Each one is tested one below
# level, level and one above, with every criterion before it level.

import pytest

from league.models import TableRow
from league.results.IM_compare_teams import compare_teams


def row(name, points=0, goal_difference=0, goals_for=0):
    return TableRow("T-" + name, name, points=points,
                    goal_difference=goal_difference, goals_for=goals_for)


# A is called Ashford and B Barton. When level, decides_place=True gives 0, so
# the three results below, level and above are all different.

# Ismail-3 AC1 | Boundary value analysis
# Input: A's points one below, level with and one above B's, around 30, around
# 0 and around -3 (points can be negative after a deduction)
# Expected: 1, 0, -1
@pytest.mark.parametrize("b_points", [30, 0, -3])
@pytest.mark.parametrize("step, expected", [(-1, 1), (0, 0), (1, -1)])
def test_points_boundary(b_points, step, expected):
    assert compare_teams(row("Ashford", b_points + step),
                         row("Barton", b_points),
                         0, 0, 0, 0, True, True) == expected


# Ismail-3 AC2 | Boundary value analysis
# Input: goal difference one below, level and one above, around 5, 0 and -5
# Expected: 1, 0, -1
@pytest.mark.parametrize("b_difference", [5, 0, -5])
@pytest.mark.parametrize("step, expected", [(-1, 1), (0, 0), (1, -1)])
def test_goal_difference_boundary(b_difference, step, expected):
    assert compare_teams(row("Ashford", 30, b_difference + step),
                         row("Barton", 30, b_difference),
                         0, 0, 0, 0, True, True) == expected


# Ismail-3 AC3 | Boundary value analysis
# Input: goals scored 19, 20 and 21 against 20 | Expected: 1, 0, -1
@pytest.mark.parametrize("goals, expected", [(19, 1), (20, 0), (21, -1)])
def test_goals_scored_boundary(goals, expected):
    assert compare_teams(row("Ashford", 30, 5, goals), row("Barton", 30, 5, 20),
                         0, 0, 0, 0, True, True) == expected


# Ismail-3 AC4 | Boundary value analysis
# Input: head-to-head points 2, 3 and 4 against 3 | Expected: 1, 0, -1
@pytest.mark.parametrize("points, expected", [(2, 1), (3, 0), (4, -1)])
def test_head_to_head_points_boundary(points, expected):
    assert compare_teams(row("Ashford"), row("Barton"),
                         points, 3, 0, 0, True, True) == expected


# Ismail-3 AC5 | Boundary value analysis
# Input: head-to-head away goals 0, 1 and 2 against 1 | Expected: 1, 0, -1
@pytest.mark.parametrize("goals, expected", [(0, 1), (1, 0), (2, -1)])
def test_head_to_head_away_goals_boundary(goals, expected):
    assert compare_teams(row("Ashford"), row("Barton"),
                         3, 3, goals, 1, True, True) == expected


# Ismail-3 AC7 | Boundary value analysis
# Input: names that differ only in the last letter, or only in length
# Expected: -1, then 1 with the teams swapped
@pytest.mark.parametrize("first, second", [
    ("Ashford A", "Ashford B"), ("Ashford", "Ashford A")])
def test_closest_names(first, second):
    assert compare_teams(row(first), row(second),
                         0, 0, 0, 0, True, False) == -1
    assert compare_teams(row(second), row(first),
                         0, 0, 0, 0, True, False) == 1
