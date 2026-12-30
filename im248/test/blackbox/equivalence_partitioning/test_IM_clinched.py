# Technique: Equivalence partitioning
# Tool(s): pytest, coverage.py
# Owner: Ismail Mahomed
# Function under test: check_clinched (Ismail-9)
#
# Partitions:
#   team         E1 in the table  E2 unknown (invalid)  E3 withdrawn (invalid)
#   target       E4 title  E5 relegation  E6 anything else (invalid)
#   relegation   E7 fits the table  E8 negative, or no team above the zone
#   places       (invalid, relegation only)
#   title        E9 points above every rival's maximum
#                E10 equal to a rival's maximum, rival cannot overtake
#                E11 equal to a rival's maximum, rival can overtake
#                E12 below a rival's maximum
#   relegation   E13 maximum below the team just above the zone
#                E14 maximum equal to it, cannot overtake it
#                E15 maximum equal to it, can overtake it
#                E16 points above every maximum in the zone
#                E17 none of these
#   other rows   E18 a withdrawn team  E19 a team with points deducted
#                E20 a team with a postponed match still to play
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


LEAGUE = table(("A", 40, 20), ("B", 30, 5), ("C", 25, 0), ("D", 20, -25))


# Ismail-9 AC1 | Equivalence partitioning (E2)
# Input: team X, not in the table | Expected: rejected
def test_unknown_team():
    status, needed, errors = check("X", LEAGUE, {}, TITLE)
    assert (status, needed) == (None, 0)
    assert len(errors) == 1 and "X" in errors[0]


# Ismail-9 AC10 | Equivalence partitioning (E3)
# Input: team E, which has withdrawn | Expected: rejected
def test_withdrawn_team():
    rows = LEAGUE + table(("E", 0, 0, True))
    status, _, errors = check("E", rows, {}, TITLE)
    assert status is None
    assert len(errors) == 1 and "withdrawn" in errors[0]


# Ismail-9 AC12 | Equivalence partitioning (E6)
# Input: target "cup" | Expected: rejected
def test_unknown_target():
    status, _, errors = check("A", LEAGUE, {}, "cup")
    assert status is None
    assert len(errors) == 1 and "target" in errors[0]


# Ismail-9 AC6-8 | Equivalence partitioning (E8)
# Input: 4 teams with -1 and with 4 relegation places
# Expected: rejected
@pytest.mark.parametrize("places", [-1, 4])
def test_relegation_places_do_not_fit(places):
    status, _, errors = check("D", LEAGUE, {}, RELEGATION, places)
    assert status is None
    assert len(errors) == 1 and "relegation" in errors[0]


# Ismail-9 AC2-3, AC12 | Equivalence partitioning (E1, E4, E9)
# Input: A on 40; B can reach 30 + 3 x 3 = 39
# Expected: CHAMPION, nothing more needed
def test_champion():
    assert check("A", LEAGUE, {"A": 3, "B": 3, "C": 3, "D": 3}, TITLE) == (
        CHAMPION, 0, [])


# Ismail-9 AC4 | Equivalence partitioning (E10)
# Input: A and B both on 30 with no games left, A's goal difference better
# Expected: CHAMPION, as B cannot overtake on goal difference
def test_level_but_cannot_be_overtaken():
    rows = table(("A", 30, 12), ("B", 30, 4), ("C", 10, 0))
    assert check("A", rows, {}, TITLE) == (CHAMPION, 0, [])


# Ismail-9 AC4-5, AC11-12 | Equivalence partitioning (E11, E20)
# Input: A on 30 has finished; B on 27 has one postponed match left
# Expected: NOT_DECIDED, A would need 1 more point
def test_level_and_can_be_overtaken():
    rows = table(("A", 30, 12), ("B", 27, 4), ("C", 10, 0))
    assert check("A", rows, {"B": 1}, TITLE) == (NOT_DECIDED, 1, [])


# Ismail-9 AC5, AC12 | Equivalence partitioning (E12)
# Input: A on 40; B can reach 30 + 5 x 3 = 45
# Expected: NOT_DECIDED, A needs 6 points to pass 45
def test_title_not_decided():
    assert check("A", LEAGUE, {"A": 5, "B": 5}, TITLE) == (
        NOT_DECIDED, 6, [])


# Ismail-9 AC3, AC5 | Equivalence partitioning (E12)
# Input: B, second, asks about the title; A on 40 with 1 game left (43)
# Expected: NOT_DECIDED, B needs 14 points to pass 43
def test_title_for_team_not_top():
    assert check("B", LEAGUE, {"A": 1, "B": 5}, TITLE) == (
        NOT_DECIDED, 14, [])


# Ismail-9 AC6, AC12 | Equivalence partitioning (E5, E7, E13)
# Input: D on 20 with 1 game left (23); C, just above the zone, on 25
# Expected: RELEGATED
def test_relegated():
    assert check("D", LEAGUE, {"D": 1}, RELEGATION) == (RELEGATED, 0, [])


# Ismail-9 AC7 | Equivalence partitioning (E14)
# Input: C and D both on 25 with no games left, C's goal difference better
# Expected: RELEGATED, as D cannot overtake C
def test_relegated_on_goal_difference():
    rows = table(("A", 40, 20), ("B", 30, 5), ("C", 25, 0), ("D", 25, -9))
    assert check("D", rows, {}, RELEGATION) == (RELEGATED, 0, [])


# Ismail-9 AC7, AC12 | Equivalence partitioning (E15)
# Input: D on 22 with 1 game left can reach C's 25
# Expected: NOT_DECIDED, D needs 4 points to pass C
def test_relegation_level_and_can_overtake():
    rows = table(("A", 40, 20), ("B", 30, 5), ("C", 25, 0), ("D", 22, -9))
    assert check("D", rows, {"D": 1}, RELEGATION) == (NOT_DECIDED, 4, [])


# Ismail-9 AC8 | Equivalence partitioning (E16)
# Input: B on 30; D, the only team in the zone, can reach 20 + 3 x 3 = 29
# Expected: SAFE
def test_safe():
    assert check("B", LEAGUE, {"D": 3}, RELEGATION) == (SAFE, 0, [])


# Ismail-9 AC8, AC12 | Equivalence partitioning (E17)
# Input: C on 25; D can reach 20 + 3 x 3 = 29
# Expected: NOT_DECIDED, C needs 5 points to pass 29
def test_not_safe_yet():
    assert check("C", LEAGUE, {"C": 3, "D": 3}, RELEGATION) == (
        NOT_DECIDED, 5, [])


# Ismail-9 AC10 | Equivalence partitioning (E18)
# Input: E has withdrawn and sits at the bottom; one relegation place
# Expected: E is left out, so D is in the zone and is RELEGATED
def test_withdrawn_team_left_out():
    rows = LEAGUE + table(("E", 0, 0, True))
    assert check("D", rows, {"D": 1}, RELEGATION) == (RELEGATED, 0, [])


# Ismail-9 AC9 | Equivalence partitioning (E19)
# Input: B's 30 points less a 3-point deduction is 27, its last game played
# Expected: A on 28 is CHAMPION, because the deduction is in B's points
def test_points_deduction_counted():
    rows = table(("A", 28, 3), ("B", 27, 9), ("C", 10, 0))
    rows[1].points_deducted = 3
    assert check("A", rows, {}, TITLE) == (CHAMPION, 0, [])
