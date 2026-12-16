# Technique: Symbolic execution
# Tool(s): pytest, coverage.py (path conditions solved by hand)
# Owner: Ismail Mahomed
# Function under test: assign_zones (Ismail-6)
# Tree and path conditions: docs/symbolic/im248/IM_zones.md
#
# Bounded model: two teams; only the second can be withdrawn.
# Symbols: p, q, r promotion, play-off and relegation places; Z top division;
# W the second team is withdrawn. t is the number of top places: 1 when p = 0,
# otherwise p.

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


# Ismail-6 AC1-8, AC10 | Symbolic execution PC1 to PC18
# Input: a solution (p, q, r), Z, W of each path condition
# Expected: a word from the error, or the zones of the two teams
@pytest.mark.parametrize("sizes, top_division, withdrawn, expected", [
    ((-1, 0, 0), False, 0, "negative"),                  # PC1:  p < 0
    # p = 0 (Z is never read)
    ((0, 2, 0), False, 0, "overlap"),                    # PC2:  1+q+r > 2
    ((0, 0, 0), False, 1, [CHAMPION, RELEGATION]),       # PC3:  W
    ((0, 1, 0), False, 0, [CHAMPION, PLAYOFF]),          # PC4:  not W, q = 1
    ((0, 0, 1), False, 0, [CHAMPION, RELEGATION]),       # PC5:  not W, r = 1
    ((0, 0, 0), False, 0, [CHAMPION, SAFE]),             # PC6:  not W, q = r = 0
    # p > 0 and Z
    ((3, 0, 0), True, 0, "overlap"),                     # PC7:  p+q+r > 2
    ((1, 0, 0), True, 1, [QUALIFICATION, RELEGATION]),   # PC8:  W
    ((2, 0, 0), True, 0, [QUALIFICATION] * 2),           # PC9:  not W, p = 2
    ((1, 1, 0), True, 0, [QUALIFICATION, PLAYOFF]),      # PC10: not W, q = 1
    ((1, 0, 1), True, 0, [QUALIFICATION, RELEGATION]),   # PC11: not W, r = 1
    ((1, 0, 0), True, 0, [QUALIFICATION, SAFE]),         # PC12: not W, q = r = 0
    # p > 0 and not Z
    ((3, 0, 0), False, 0, "overlap"),                    # PC13: p+q+r > 2
    ((1, 0, 0), False, 1, [PROMOTION, RELEGATION]),      # PC14: W
    ((2, 0, 0), False, 0, [PROMOTION] * 2),              # PC15: not W, p = 2
    ((1, 1, 0), False, 0, [PROMOTION, PLAYOFF]),         # PC16: not W, q = 1
    ((1, 0, 1), False, 0, [PROMOTION, RELEGATION]),      # PC17: not W, r = 1
    ((1, 0, 0), False, 0, [PROMOTION, SAFE]),            # PC18: not W, q = r = 0
])
def test_symbolic_pc1_to_pc18(sizes, top_division, withdrawn, expected):
    result = run(2, withdrawn, *sizes, top_division)
    if expected in ("negative", "overlap"):
        assert expected in result
    else:
        assert result == expected
