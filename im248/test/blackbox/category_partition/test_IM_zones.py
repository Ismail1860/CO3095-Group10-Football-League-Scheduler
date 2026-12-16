# Technique: Category partition
# Tool(s): pytest, coverage.py
# Owner: Ismail Mahomed
# Function under test: assign_zones (Ismail-6)
#
# Categories and choices:
#   Promotion   0 | 1 | 2
#   Play-off    0 | 1
#   Relegation  0 | 2
#   Division    lower | top
#   Withdrawn   none | 1 | 3
#   Sizes       fit | do not fit [error] | negative [error]
#
# Division only matters when there are promotion places, so it is combined
# with promotion. Play-off, relegation and withdrawn are combined in full.

import itertools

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


# Ismail-6 AC2, AC6, AC8 | Category partition (top of the table, 6 frames)
# Input: promotion x division, 8 teams, 1 play-off and 2 relegation places
# Expected: the top zone as listed, then one PLAYOFF
@pytest.mark.parametrize("promotion, top_division, top", [
    (0, False, [CHAMPION]), (0, True, [CHAMPION]),
    (1, False, [PROMOTION]), (1, True, [QUALIFICATION]),
    (2, False, [PROMOTION] * 2), (2, True, [QUALIFICATION] * 2),
])
def test_top_frames(promotion, top_division, top):
    result = zones(table(8), promotion, 1, 2, top_division)
    assert result == top + [PLAYOFF] + [SAFE] * (5 - len(top)) + [
        RELEGATION] * 2


# For each (relegation places, withdrawn teams): how many are relegated
RELEGATED = {(0, 0): 0, (0, 1): 1, (0, 3): 3, (2, 0): 2, (2, 1): 2, (2, 3): 3}


# Ismail-6 AC3-5, AC7 | Category partition (rest of the table, 12 frames)
# Input: play-off x (relegation, withdrawn), 8 teams, 1 promotion place
# Expected: the number relegated from the table above, the rest SAFE
@pytest.mark.parametrize("playoff, case", itertools.product([0, 1], RELEGATED))
def test_bottom_frames(playoff, case):
    relegation, withdrawn = case
    relegated = RELEGATED[case]
    assert zones(table(8, withdrawn), 1, playoff, relegation) == (
        [PROMOTION] + [PLAYOFF] * playoff
        + [SAFE] * (7 - playoff - relegated) + [RELEGATION] * relegated)


# Ismail-6 AC7 | Category partition (withdrawn team in a top place)
# Input: 4 teams, 2 promotion and 1 play-off place, last 3 withdrawn
# Expected: a withdrawn team is relegated even in a promotion place
def test_withdrawn_in_top_places_frame():
    assert zones(table(4, withdrawn=3), 2, 1, 0) == [
        PROMOTION, RELEGATION, RELEGATION, RELEGATION]


# Ismail-6 AC1 | Category partition (error frames)
# Input: sizes that do not fit 8 teams, and a negative size
# Expected: rejected with that cause
@pytest.mark.parametrize("sizes, word", [((4, 3, 2), "overlap"),
                                         ((2, 1, -1), "negative")])
def test_error_frames(sizes, word):
    places, errors = assign_zones(table(8), *sizes, True)
    assert places == []
    assert word in errors[0].lower()
