# Technique: Statement coverage
# Tool(s): pytest, coverage.py
# Owner: Ismail Mahomed
# Function under test: check_clinched (Ismail-9), with its helper locked
# Goal: run every statement at least once with as few tests as possible
# (one per return statement, 9).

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


# Ismail-9 AC1, AC10 and target | Statement coverage
# Input: unknown team; unknown target; withdrawn team; 4 relegation places
# for 4 teams
# Expected: each error return
@pytest.mark.parametrize("team_id, target, places, word", [
    ("X", TITLE, 1, "unknown"), ("A", "cup", 1, "target"),
    ("W", TITLE, 1, "withdrawn"), ("A", RELEGATION, 4, "relegation")])
def test_statement_errors(team_id, target, places, word):
    rows = LEAGUE + table(("W", 0, 0, True))
    assert word in run(team_id, rows, {}, target, places)


# Ismail-9 AC6 | Statement coverage
# Input: D can reach 23, C is on 25 | Expected: RELEGATED
def test_statement_relegated():
    assert run("D", LEAGUE, {"D": 1}, RELEGATION) == (RELEGATED, 0)


# Ismail-9 AC7 | Statement coverage
# Input: C and D level on 25, finished, C's goal difference better
# Expected: RELEGATED
def test_statement_relegated_on_goal_difference():
    rows = table(("A", 40, 20), ("B", 30, 5), ("C", 25, 0), ("D", 25, -9))
    assert run("D", rows, {}, RELEGATION) == (RELEGATED, 0)


# Ismail-9 AC3 | Statement coverage
# Input: A on 40, nobody with a game left | Expected: CHAMPION
def test_statement_champion():
    assert run("A", LEAGUE, {}, TITLE) == (CHAMPION, 0)


# Ismail-9 AC8 | Statement coverage
# Input: B on 30, D can reach 20 | Expected: SAFE
def test_statement_safe():
    assert run("B", LEAGUE, {}, RELEGATION) == (SAFE, 0)


# Ismail-9 AC5, AC12 | Statement coverage
# Input: B can reach 30 + 5 x 3 = 45 | Expected: A NOT_DECIDED, needs 6
def test_statement_not_decided():
    assert run("A", LEAGUE, {"B": 5}, TITLE) == (NOT_DECIDED, 6)
