# Technique: Random testing
# Tool(s): pytest, coverage.py, random (seeded so every run is the same)
# Owner: Ismail Mahomed
# Function under test: assign_zones (Ismail-6)

import copy
import random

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


# Ismail-6 AC1-8, AC10 | Random testing
# Input: 2000 random tables of 0 to 24 teams with random zone sizes (-1 to
# 8), division and withdrawn teams
# Expected:
#   - rejected exactly when a size is negative or the places (at least one at
#     the top) do not fit, with no places returned
#   - otherwise the zones run in order from top to bottom, every withdrawn
#     team is relegated and the number of teams in each zone is right
#   - the table itself is not changed
def test_random_tables():
    rng = random.Random(3095)
    order = [CHAMPION, PROMOTION, QUALIFICATION, PLAYOFF, SAFE, RELEGATION]
    accepted = 0
    for _ in range(2000):
        size = rng.randint(0, 24)
        withdrawn = min(size, rng.choice([0, 0, 1, 2, 5]))
        sizes = [rng.randint(-1, 8) for _ in range(3)]
        top_division = rng.random() < 0.5
        rows = table(size, withdrawn)
        before = copy.deepcopy(rows)
        places, errors = assign_zones(rows, *sizes, top_division)
        assert rows == before
        promotion, playoff, relegation = sizes
        top = max(promotion, 1)
        if min(sizes) < 0 or top + playoff + relegation > size:
            assert places == [] and len(errors) == 1
            continue
        accepted += 1
        result = zones(rows, *sizes, top_division)
        assert [order.index(zone) for zone in result] == sorted(
            order.index(zone) for zone in result)
        assert all(zone == RELEGATION
                   for row, zone in zip(rows, result) if row.withdrawn)
        active = size - withdrawn
        assert result.count(RELEGATION) == max(relegation, withdrawn)
        assert result.count(PLAYOFF) == max(0, min(playoff, active - top))
        top_zone = CHAMPION if promotion == 0 else (
            QUALIFICATION if top_division else PROMOTION)
        assert result.count(top_zone) == min(top, active)
    assert 200 < accepted < 1800  # both outcomes were really exercised
