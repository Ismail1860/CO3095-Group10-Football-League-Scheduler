# Technique: Concolic testing
# Tool(s): pytest, coverage.py (constraints negated and solved by hand)
# Owner: Ismail Mahomed
# Function under test: assign_zones (Ismail-6)
# Run table: docs/symbolic/im248/IM_zones.md
#
# Bounded model: two teams; only the second can be withdrawn.
# Symbols: p, q, r promotion, play-off and relegation places; Z top division;
# W the second team is withdrawn. t is the number of top places: 1 when p = 0,
# otherwise p.
#
# Seed: p = -1, q = 0, r = 0, Z = True, W = True. Each run negates the last
# constraint whose other side is not explored yet. Inputs that the kept
# constraints do not mention go back to their seed value.

import pytest

from league.constants import Zone
from league.models import TableRow
from league.results.IM_zones import assign_zones

CHAMPION, PROMOTION, QUALIFICATION = (Zone.CHAMPION, Zone.PROMOTION,
                                      Zone.QUALIFICATION)
PLAYOFF, SAFE, RELEGATION = Zone.PLAYOFF, Zone.SAFE, Zone.RELEGATION


def run(size, withdrawn, promotion, playoff, relegation, top_division=False):
    """Zones for a table with the last few teams withdrawn, or the error."""
    rows = [TableRow("T%03d" % n, "Team %d" % n, withdrawn=n > size - withdrawn)
            for n in range(1, size + 1)]
    places, errors = assign_zones(rows, promotion, playoff, relegation,
                                  top_division)
    if errors:
        assert places == [] and len(errors) == 1
        return errors[0].lower()
    assert [(position, team_id) for position, team_id, _ in places] == [
        (n, row.team_id) for n, row in enumerate(rows, start=1)]
    return [zone for _, _, zone in places]


# Ismail-6 AC1-8, AC10 | Concolic testing runs 1 to 18
# Input: (p, q, r), Z, W solved from the constraint negated after the run before
# Expected: a word from the error, or the zones of the two teams
@pytest.mark.parametrize("sizes, top_division, withdrawn, expected", [
    # Run 1, seed. Negate p < 0 -> p = 0
    ((-1, 0, 0), True, 1, "negative"),
    # Run 2: second team withdrawn. Negate W -> W = False
    ((0, 0, 0), True, 1, [CHAMPION, RELEGATION]),
    # Run 3: second team safe. Negate "not below last safe" -> r = 1
    ((0, 0, 0), True, 0, [CHAMPION, SAFE]),
    # Run 4: Negate "not in the play-offs" -> q = 1
    ((0, 0, 1), True, 0, [CHAMPION, RELEGATION]),
    # Run 5: Negate "places fit" -> q = 2
    ((0, 1, 0), True, 0, [CHAMPION, PLAYOFF]),
    # Run 6: Negate p = 0 -> p = 1
    ((0, 2, 0), True, 1, "overlap"),
    # Runs 7 to 12: p > 0, Z = True, the same constraints negated in turn
    ((1, 0, 0), True, 1, [QUALIFICATION, RELEGATION]),
    ((1, 0, 0), True, 0, [QUALIFICATION, SAFE]),
    ((1, 0, 1), True, 0, [QUALIFICATION, RELEGATION]),
    ((1, 1, 0), True, 0, [QUALIFICATION, PLAYOFF]),
    # Run 11: negate "second place not in the top places" -> p = 2
    ((2, 0, 0), True, 0, [QUALIFICATION] * 2),
    # Run 12: negate "places fit" -> p = 3. Then negate Z -> Z = False
    ((3, 0, 0), True, 1, "overlap"),
    # Runs 13 to 18: p > 0, Z = False, the same again; then nothing is left
    ((1, 0, 0), False, 1, [PROMOTION, RELEGATION]),
    ((1, 0, 0), False, 0, [PROMOTION, SAFE]),
    ((1, 0, 1), False, 0, [PROMOTION, RELEGATION]),
    ((1, 1, 0), False, 0, [PROMOTION, PLAYOFF]),
    ((2, 0, 0), False, 0, [PROMOTION] * 2),
    ((3, 0, 0), False, 1, "overlap"),
])
def test_concolic_runs_1_to_18(sizes, top_division, withdrawn, expected):
    result = run(2, withdrawn, *sizes, top_division)
    if expected in ("negative", "overlap"):
        assert expected in result
    else:
        assert result == expected
