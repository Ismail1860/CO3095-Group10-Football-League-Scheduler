# Technique: Path coverage
# Tool(s): pytest, coverage.py
# Owner: Ismail Mahomed
# Function under test: assign_zones (Ismail-6)
# Goal: cyclomatic complexity is 9 + 1 = 10, so at least 10 paths are needed.
# Because of the loop there is no limit to the number of full paths. The 13
# below take every decision outcome, with the loop run 1, 2 and 4 times. All
# were traced, and no two run the same lines.
#
#   D1 a zone size is negative     D6 team withdrawn
#   D2 no promotion places         D7 in the top places
#   D3 top division                D8 in the play-off places
#   D4 more places than teams      D9 below the last safe place
#   D5 for each place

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


# Ismail-6 AC1-8, AC10 | Path coverage P1 to P13
# Input: teams, how many are withdrawn, promotion, play-off and relegation
# places, top division
# Expected: a word from the error, or the zones in order
@pytest.mark.parametrize("values, expected", [
    ((2, 0, 1, 0, -1), "negative"),                # P1  D1T
    ((0, 0, 0, 0, 0), "overlap"),                  # P2  D2T D4T
    ((1, 0, 1, 1, 0), "overlap"),                  # P3  D2F D3F D4T
    ((1, 0, 1, 1, 0, True), "overlap"),            # P4  D2F D3T D4T
    ((1, 0, 0, 0, 0), [CHAMPION]),                 # P5  D2T, one team, D7T
    ((1, 0, 1, 0, 0), [PROMOTION]),                # P6  D3F, one team, D7T
    ((1, 0, 1, 0, 0, True), [QUALIFICATION]),      # P7  D3T, one team, D7T
    ((1, 1, 1, 0, 0), [RELEGATION]),               # P8  one team, D6T
    ((2, 0, 1, 1, 0), [PROMOTION, PLAYOFF]),       # P9  two teams, D8T
    ((2, 0, 1, 0, 1), [PROMOTION, RELEGATION]),    # P10 two teams, D9T
    ((2, 0, 1, 0, 0), [PROMOTION, SAFE]),          # P11 two teams, D9F
    ((2, 1, 1, 0, 1), [PROMOTION, RELEGATION]),    # P12 two teams, D6T
    ((4, 0, 1, 1, 1),                              # P13 four teams, every zone
     [PROMOTION, PLAYOFF, SAFE, RELEGATION]),
])
def test_paths(values, expected):
    result = run(*values)
    if expected in ("negative", "overlap"):
        assert expected in result
    else:
        assert result == expected
