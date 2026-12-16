# Technique: Statement coverage
# Tool(s): pytest, coverage.py
# Owner: Ismail Mahomed
# Function under test: assign_zones (Ismail-6)
# Goal: run every statement at least once with as few tests as possible (4).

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


# Ismail-6 AC1 | Statement coverage
# Input: play-off size -1 | Expected: the "negative" return
def test_statement_negative():
    assert "negative" in run(4, 0, 1, -1, 1)


# Ismail-6 AC1 | Statement coverage
# Input: 2 teams, 3 places | Expected: the "overlap" return
def test_statement_overlap():
    assert "overlap" in run(2, 0, 1, 1, 1)


# Ismail-6 AC2-5, AC7-8, AC10 | Statement coverage
# Input: top division, 5 teams, 1 promotion, 1 play-off, 2 relegation places,
# last team withdrawn
# Expected: every zone statement except champion; 2 teams relegated
def test_statement_every_zone():
    assert run(5, 1, 1, 1, 2, True) == [
        QUALIFICATION, PLAYOFF, SAFE, RELEGATION, RELEGATION]


# Ismail-6 AC6-7 | Statement coverage
# Input: 2 teams, no places at all, last team withdrawn
# Expected: the champion statement, and the withdrawn team is relegated
def test_statement_champion():
    assert run(2, 1, 0, 0, 0) == [CHAMPION, RELEGATION]
