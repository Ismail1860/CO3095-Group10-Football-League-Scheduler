# Technique: Category partition
# Tool(s): pytest, coverage.py
# Owner: Ismail Mahomed
# Function under test: check_clinched (Ismail-9)
#
# Categories and choices:
#   Inputs           valid | unknown team [error] | withdrawn team [error]
#                    | unknown target [error] | places do not fit [error]
#   Target           title | relegation
#   Title race       rival's maximum below | level, cannot overtake
#                    | level, can overtake | above
#   Withdrawn team   none | one at the bottom with many points
#   Position         bottom | just above the zone | top
#   Games left       none | 2 for every team
#
# Title: race x withdrawn (8 frames). Relegation: position x games left
# (6 frames). Each error is tested once.
#
# Win = 3 points. Table rows are given in table order.

import itertools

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


# For each title race: B's points and games left, and A's result
RACES = {
    "below": (26, 1, (CHAMPION, 0, [])),
    "level, cannot overtake": (30, 0, (CHAMPION, 0, [])),
    "level, can overtake": (27, 1, (NOT_DECIDED, 1, [])),
    "above": (28, 1, (NOT_DECIDED, 2, [])),
}


# Ismail-9 AC2-5, AC10 | Category partition (title, 8 frames)
# Input: A on 30 (goal difference 10) has finished; B as in RACES (goal
# difference 5); with or without withdrawn W on 99 points at the bottom
# Expected: A's result from RACES; W never counts
@pytest.mark.parametrize("race, withdrawn",
                         itertools.product(RACES, [False, True]))
def test_title_frames(race, withdrawn):
    b_points, b_games, expected = RACES[race]
    rows = table(("A", 30, 10), ("B", b_points, 5), ("C", 5, 0))
    if withdrawn:
        rows += table(("W", 99, 50, True))
    assert check("A", rows, {"B": b_games, "W": 5}, TITLE) == expected


# For each position and games left (0 or 2 each): the result
POSITIONS = {
    ("D", 0): (RELEGATED, 0, []),
    ("C", 0): (SAFE, 0, []),
    ("A", 0): (SAFE, 0, []),
    ("D", 2): (NOT_DECIDED, 9, []),
    ("C", 2): (NOT_DECIDED, 5, []),
    ("A", 2): (SAFE, 0, []),
}


# Ismail-9 AC6-8, AC11-12 | Category partition (relegation, 6 frames)
# Input: A 50, B 40, C 30, D 28 points, one relegation place; D (bottom), C
# (just above the zone) or A (top); every team with 0 or 2 games left
# Expected: the result from POSITIONS
@pytest.mark.parametrize("team_id, games", POSITIONS)
def test_relegation_frames(team_id, games):
    rows = table(("A", 50, 30), ("B", 40, 10), ("C", 30, 0), ("D", 28, -40))
    games_left = {row.team_id: games for row in rows}
    assert check(team_id, rows, games_left, RELEGATION) == (
        POSITIONS[(team_id, games)])


# Ismail-9 AC1, AC10 | Category partition (error frames)
# Input: one bad input at a time | Expected: rejected with that cause
@pytest.mark.parametrize("team_id, target, places, word", [
    ("X", TITLE, 1, "unknown"), ("W", TITLE, 1, "withdrawn"),
    ("A", "league", 1, "target"), ("A", RELEGATION, 3, "relegation")])
def test_error_frames(team_id, target, places, word):
    rows = table(("A", 9, 0), ("B", 6, 0), ("C", 3, 0), ("W", 0, 0, True))
    status, needed, errors = check(team_id, rows, {}, target, places)
    assert (status, needed) == (None, 0)
    assert len(errors) == 1 and word in errors[0].lower()
