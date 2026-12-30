# Technique: Branch coverage
# Tool(s): pytest, coverage.py (run with --branch)
# Owner: Ismail Mahomed
# Function under test: assign_zones (Ismail-6)
# Goal: take both sides of every decision. D1 joins three conditions, so each
# of them is made true on its own. An accepted table always has at least one
# team, so the D5 loop always runs before it ends.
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


# Ismail-6 AC1 | Branch coverage
# Input: one negative size at a time, then sizes that do not fit
# Expected: D1 true through each condition, then D1 false and D4 true
@pytest.mark.parametrize("sizes, word", [
    ((-1, 0, 0), "negative"), ((0, -1, 0), "negative"),
    ((0, 0, -1), "negative"), ((1, 1, 1), "overlap")])
def test_branch_d1_d4(sizes, word):
    assert word in run(2, 0, *sizes)


# Ismail-6 AC2, AC6, AC8 | Branch coverage
# Input: promotion 0, then 1 in the top division, then 1 in a lower one
# Expected: D2 true; D2 false with D3 true; D2 and D3 false
@pytest.mark.parametrize("promotion, top_division, zone", [
    (0, True, CHAMPION), (1, True, QUALIFICATION), (1, False, PROMOTION)])
def test_branch_d2_d3(promotion, top_division, zone):
    assert run(1, 0, promotion, 0, 0, top_division) == [zone]


# Ismail-6 AC7 | Branch coverage
# Input: 4 teams, last one withdrawn, 0 then 2 relegation places
# Expected: D6 both ways; the withdrawn team is relegated either way and
# takes one of the 2 places
@pytest.mark.parametrize("relegation, expected", [
    (0, [PROMOTION, SAFE, SAFE, RELEGATION]),
    (2, [PROMOTION, SAFE, RELEGATION, RELEGATION])])
def test_branch_d6(relegation, expected):
    assert run(4, 1, 1, 0, relegation) == expected


# Ismail-6 AC2-5 | Branch coverage
# Input: 4 teams, one place in each zone
# Expected: D7, D8 and D9 true in turn, and all false for the safe team
def test_branch_d7_d8_d9():
    assert run(4, 0, 1, 1, 1) == [PROMOTION, PLAYOFF, SAFE, RELEGATION]
