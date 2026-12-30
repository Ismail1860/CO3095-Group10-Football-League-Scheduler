# Technique: Equivalence partitioning
# Tool(s): pytest, coverage.py
# Owner: Ismail Mahomed
# Function under test: assign_zones (Ismail-6)
#
# Partitions:
#   zone sizes    E1 fit the table  E2 more places than teams (invalid)
#                 E3 negative (invalid)
#   promotion     E4 1 or more  E5 zero (champion only)
#   division      E6 lower  E7 top
#   withdrawn     E8 none  E9 fewer than the relegation places
#                 E10 more than the relegation places
#   place         E11 promotion  E12 play-off  E13 safe  E14 relegation

import functools

import pytest

from league.constants import Zone
from league.models import TableRow
from league.results.IM_compare_teams import compare_teams
from league.results.IM_zones import assign_zones

CHAMPION, PROMOTION, QUALIFICATION = (Zone.CHAMPION, Zone.PROMOTION,
                                      Zone.QUALIFICATION)
PLAYOFF, SAFE, RELEGATION = Zone.PLAYOFF, Zone.SAFE, Zone.RELEGATION


def table(size, withdrawn=0):
    """Teams T001, T002, ... in order, with the last few withdrawn."""
    return [TableRow("T%03d" % n, "Team %d" % n, withdrawn=n > size - withdrawn)
            for n in range(1, size + 1)]


def zones(rows, promotion, playoff, relegation, top_division=False):
    """Check the positions, team IDs and errors, then return the zones."""
    places, errors = assign_zones(rows, promotion, playoff, relegation,
                                  top_division)
    assert errors == []
    assert [(position, team_id) for position, team_id, _ in places] == [
        (n, row.team_id) for n, row in enumerate(rows, start=1)]
    return [zone for _, _, zone in places]


# Ismail-6 AC2-5, AC10 | Equivalence partitioning (E1, E4, E6, E8, E11-E14)
# Input: 8 teams, 2 promotion, 2 play-off and 2 relegation places
# Expected: 2 PROMOTION, 2 PLAYOFF, 2 SAFE, 2 RELEGATION, in table order
def test_every_zone():
    assert assign_zones(table(8), 2, 2, 2, False) == ([
        (1, "T001", PROMOTION), (2, "T002", PROMOTION),
        (3, "T003", PLAYOFF), (4, "T004", PLAYOFF),
        (5, "T005", SAFE), (6, "T006", SAFE),
        (7, "T007", RELEGATION), (8, "T008", RELEGATION)], [])


# Ismail-6 AC1 | Equivalence partitioning (E2)
# Input: 6 teams but 3 + 3 + 3 places | Expected: rejected, no places
def test_zones_do_not_fit():
    places, errors = assign_zones(table(6), 3, 3, 3, False)
    assert places == []
    assert len(errors) == 1
    assert "overlap" in errors[0].lower()


# Ismail-6 AC1 | Equivalence partitioning (E3)
# Input: one zone size of -2 | Expected: rejected, no places
@pytest.mark.parametrize("sizes", [(-2, 1, 1), (1, -2, 1), (1, 1, -2)])
def test_negative_zone_size(sizes):
    places, errors = assign_zones(table(6), *sizes, False)
    assert places == []
    assert len(errors) == 1
    assert "negative" in errors[0].lower()


# Ismail-6 AC3, AC6 | Equivalence partitioning (E5)
# Input: no promotion places, 2 play-off and 1 relegation place
# Expected: the top team is CHAMPION only and the play-offs start in 2nd
def test_no_promotion_gives_champion():
    assert zones(table(6), 0, 2, 1) == [
        CHAMPION, PLAYOFF, PLAYOFF, SAFE, SAFE, RELEGATION]


# Ismail-6 AC8 | Equivalence partitioning (E7)
# Input: top division, 2 promotion, 1 play-off and 1 relegation place
# Expected: QUALIFICATION instead of PROMOTION, the rest unchanged
def test_top_division_qualification():
    assert zones(table(6), 2, 1, 1, True) == [
        QUALIFICATION, QUALIFICATION, PLAYOFF, SAFE, SAFE, RELEGATION]


# Ismail-6 AC6, AC8 | Equivalence partitioning (E5, E7)
# Input: top division with no promotion places | Expected: still CHAMPION
def test_top_division_champion():
    assert zones(table(4), 0, 0, 1, True) == [CHAMPION, SAFE, SAFE, RELEGATION]


# Ismail-6 AC7 | Equivalence partitioning (E9)
# Input: 3 relegation places, last team withdrawn
# Expected: 3 relegated in total: the withdrawn team and 2 others
def test_withdrawn_team_uses_a_relegation_place():
    assert zones(table(8, withdrawn=1), 1, 1, 3) == [
        PROMOTION, PLAYOFF, SAFE, SAFE, SAFE,
        RELEGATION, RELEGATION, RELEGATION]


# Ismail-6 AC7 | Equivalence partitioning (E10)
# Input: 1 relegation place, last 3 teams withdrawn
# Expected: only the 3 withdrawn teams are relegated
def test_more_withdrawn_than_places():
    assert zones(table(8, withdrawn=3), 1, 1, 1) == [
        PROMOTION, PLAYOFF, SAFE, SAFE, SAFE,
        RELEGATION, RELEGATION, RELEGATION]


# Ismail-6 AC9 | Equivalence partitioning (E1)
# Input: the same teams before and after Team 1 loses 8 points, sorted with
# Ismail-3 each time
# Expected: Team 1 drops from PROMOTION to RELEGATION
def test_points_deduction_moves_zone():
    rows = [TableRow("T%03d" % n, "Team %d" % n, points=12 - 2 * n)
            for n in range(1, 5)]

    def zone_of_team_1():
        ranked = sorted(rows, key=functools.cmp_to_key(
            lambda a, b: compare_teams(a, b, 0, 0, 0, 0, False, False)))
        places, _ = assign_zones(ranked, 1, 1, 1, False)
        return {team_id: zone for _, team_id, zone in places}["T001"]

    assert zone_of_team_1() == PROMOTION
    rows[0].points -= 8
    assert zone_of_team_1() == RELEGATION
