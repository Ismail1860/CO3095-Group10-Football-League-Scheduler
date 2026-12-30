# Technique: Boundary value analysis
# Tool(s): pytest, coverage.py
# Owner: Ismail Mahomed
# Function under test: assign_zones (Ismail-6)
#
# Boundaries:
#   total places     one below, equal to and one above the number of teams
#   each zone size   -1, 0, 1
#   zone edges       last place of one zone and first place of the next
#   withdrawn teams  one below, equal to and one above the relegation places
#   table size       0 and 1 teams

import pytest

from league.constants import Zone
from league.models import TableRow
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


# Ismail-6 AC1 | Boundary value analysis
# Input: 6 teams; 5, 6 and 7 places in total
# Expected: accepted, accepted (nobody is safe), rejected
@pytest.mark.parametrize("relegation, accepted", [(1, True), (2, True),
                                                  (3, False)])
def test_total_places(relegation, accepted):
    places, errors = assign_zones(table(6), 2, 2, relegation, False)
    assert (errors == []) == accepted
    assert len(places) == (6 if accepted else 0)


# Ismail-6 AC1, AC6 | Boundary value analysis
# Input: no promotion places, so the champion takes one place; 4 teams with
# 3 and then 4 other places | Expected: accepted, rejected
@pytest.mark.parametrize("relegation, accepted", [(2, True), (3, False)])
def test_champion_counts_as_a_place(relegation, accepted):
    _, errors = assign_zones(table(4), 0, 1, relegation, False)
    assert (errors == []) == accepted


# Ismail-6 AC1 | Boundary value analysis
# Input: one zone size of -1, the others 1 | Expected: rejected
@pytest.mark.parametrize("sizes", [(-1, 1, 1), (1, -1, 1), (1, 1, -1)])
def test_size_just_below_zero(sizes):
    places, errors = assign_zones(table(6), *sizes, False)
    assert places == [] and len(errors) == 1


# Ismail-6 AC2-6 | Boundary value analysis
# Input: 4 teams, each zone size at 0 and then 1 with the others at 1
# Expected: the zone disappears at 0 and has one team at 1
@pytest.mark.parametrize("sizes, expected", [
    ((0, 1, 1), [CHAMPION, PLAYOFF, SAFE, RELEGATION]),
    ((1, 0, 1), [PROMOTION, SAFE, SAFE, RELEGATION]),
    ((1, 1, 0), [PROMOTION, PLAYOFF, SAFE, SAFE]),
    ((1, 1, 1), [PROMOTION, PLAYOFF, SAFE, RELEGATION]),
])
def test_zone_size_zero_and_one(sizes, expected):
    assert zones(table(4), *sizes) == expected


# Ismail-6 AC2-5 | Boundary value analysis
# Input: 20 teams, 2 promotion, 4 play-off and 3 relegation places
# Expected: the zone changes exactly at 2/3, 6/7 and 17/18
@pytest.mark.parametrize("position, zone", [
    (1, PROMOTION), (2, PROMOTION), (3, PLAYOFF), (6, PLAYOFF), (7, SAFE),
    (17, SAFE), (18, RELEGATION), (20, RELEGATION)])
def test_zone_edges(position, zone):
    assert zones(table(20), 2, 4, 3)[position - 1] == zone


# Ismail-6 AC7 | Boundary value analysis
# Input: 2 relegation places with 1, 2 and 3 teams withdrawn
# Expected: 2, 2 and 3 teams relegated
@pytest.mark.parametrize("withdrawn, relegated", [(1, 2), (2, 2), (3, 3)])
def test_withdrawn_around_relegation_places(withdrawn, relegated):
    result = zones(table(8, withdrawn), 1, 1, 2)
    assert result == [PROMOTION, PLAYOFF] + [SAFE] * (
        6 - relegated) + [RELEGATION] * relegated


# Ismail-6 AC1 | Boundary value analysis
# Input: an empty table, then one team, no zone places
# Expected: rejected (no team to be champion), then CHAMPION
def test_smallest_tables():
    places, errors = assign_zones([], 0, 0, 0, False)
    assert places == [] and len(errors) == 1
    assert zones(table(1), 0, 0, 0) == [CHAMPION]
