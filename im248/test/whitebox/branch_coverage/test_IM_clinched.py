# Technique: Branch coverage
# Tool(s): pytest, coverage.py (run with --branch)
# Owner: Ismail Mahomed
# Function under test: check_clinched (Ismail-9), with its helper locked
# Goal: take both sides of every decision. D5, D7, D9 and locked join
# conditions, so each condition is made to decide on its own.
#
#   D1 team unknown                 D7 maximum level with that team
#   D2 target not title/relegation     and it cannot be overtaken
#   D3 team withdrawn                D8 for each rival
#   D4 target is the title           D9 rival can reach more points, or
#   D5 relegation places negative       level and can overtake
#      or no team above the zone     D10 no points needed
#   D6 maximum below the team just   D11 target is the title
#      above the zone
#   locked: neither team has a game left and the one ahead has the
#   better goal difference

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


def run(team_id, rows, games_left, target, relegation=1):
    """(status, points needed), or the error text in lower case."""
    status, needed, errors = check_clinched(team_id, rows, games_left, 3,
                                            relegation, target)
    if errors:
        assert (status, needed) == (None, 0) and len(errors) == 1
        return errors[0].lower()
    return status, needed


LEAGUE = table(("A", 40, 20), ("B", 30, 5), ("C", 25, 0), ("D", 20, -9))


# Ismail-9 AC1, AC10 and target | Branch coverage
# Input: one bad input at a time; D5 through each condition
# Expected: D1, D2, D3 and D5 true
@pytest.mark.parametrize("team_id, target, places, word", [
    ("X", TITLE, 1, "unknown"), ("A", "cup", 1, "target"),
    ("W", TITLE, 1, "withdrawn"), ("A", RELEGATION, -1, "relegation"),
    ("A", RELEGATION, 4, "relegation")])
def test_branch_d1_to_d5_true(team_id, target, places, word):
    rows = LEAGUE + table(("W", 0, 0, True))
    assert word in run(team_id, rows, {}, target, places)


# Ismail-9 AC3-5 | Branch coverage
# Input: title for A, with B reaching more than 40; level and able to
# overtake; level and locked (all finished, A better); below 40; and a table
# of A alone (D8 never entered)
# Expected: D4 true, D9 true through each condition and false through each,
# D10 and D11 both ways
@pytest.mark.parametrize("rows, games_left, expected", [
    (LEAGUE, {"B": 5}, (NOT_DECIDED, 6)),
    (table(("A", 30, 9), ("B", 27, 9)), {"B": 1}, (NOT_DECIDED, 1)),
    (table(("A", 30, 9), ("B", 30, 4)), {}, (CHAMPION, 0)),
    (LEAGUE, {}, (CHAMPION, 0)),
    (table(("A", 0, 0)), {}, (CHAMPION, 0)),
])
def test_branch_title(rows, games_left, expected):
    assert run("A", rows, games_left, TITLE) == expected


# Ismail-9 AC4, AC7 | Branch coverage
# Input: A and B level on 30, A's goal difference better, with A, then B,
# still to play; then both finished with goal difference level
# Expected: locked false through each condition, so NOT_DECIDED
@pytest.mark.parametrize("games_left, a_gd", [({"A": 1}, 9), ({"B": 1}, 9),
                                               ({}, 4)])
def test_branch_locked_false(games_left, a_gd):
    rows = table(("A", 30, a_gd), ("B", 27 if "B" in games_left else 30, 4))
    assert run("A", rows, games_left, TITLE)[0] == NOT_DECIDED


# Ismail-9 AC6-8 | Branch coverage
# Input: relegation checks: D below C's 25; D level and locked; D level and
# not locked; C with D below; C with D able to pass it
# Expected: D4 false, D6 both ways, D7 both ways, D10 and D11 false
@pytest.mark.parametrize("team_id, rows, games_left, expected", [
    ("D", LEAGUE, {}, (RELEGATED, 0)),
    ("D", table(("A", 40, 9), ("B", 30, 5), ("C", 25, 0), ("D", 25, -9)), {},
     (RELEGATED, 0)),
    ("D", table(("A", 40, 9), ("B", 30, 5), ("C", 25, 0), ("D", 22, -9)),
     {"D": 1}, (NOT_DECIDED, 4)),
    ("C", LEAGUE, {}, (SAFE, 0)),
    ("C", LEAGUE, {"D": 3}, (NOT_DECIDED, 5)),
])
def test_branch_relegation(team_id, rows, games_left, expected):
    assert run(team_id, rows, games_left, RELEGATION) == expected
