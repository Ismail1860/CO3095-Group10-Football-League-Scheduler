# Technique: Random testing
# Tool(s): pytest, coverage.py, random (seeded so every run is the same)
# Owner: Ismail Mahomed
# Function under test: check_clinched (Ismail-9)

import copy
import random

from league.constants import ClinchStatus, ClinchTarget
from league.models import TableRow
from league.results.IM_clinched import check_clinched

CHAMPION, NOT_DECIDED = ClinchStatus.CHAMPION, ClinchStatus.NOT_DECIDED
RELEGATED, SAFE = ClinchStatus.RELEGATED, ClinchStatus.SAFE
TITLE, RELEGATION = ClinchTarget.TITLE, ClinchTarget.RELEGATION
WIN = 3


def random_table(rng):
    """2 to 8 active teams in table order, then up to 2 withdrawn teams."""
    rows = [TableRow("T%02d" % n, "Team %d" % n, points=rng.randint(0, 20),
                     goal_difference=rng.randint(-5, 5))
            for n in range(rng.randint(2, 8))]
    rows.sort(key=lambda row: (-row.points, -row.goal_difference))
    rows += [TableRow("W%d" % n, "Gone %d" % n, points=rng.randint(0, 30),
                      withdrawn=True) for n in range(rng.randint(0, 2))]
    return rows


def finish(rng, rows, games_left):
    """One random end of season: each game left gives 0, 1 or 3 points.
    Returns team ID -> (final points, final goal difference, finished)."""
    final = {}
    for row in rows:
        games = games_left.get(row.team_id, 0)
        gained = sum(rng.choice([0, 1, WIN]) for _ in range(games))
        swing = sum(rng.randint(-3, 3) for _ in range(games))
        final[row.team_id] = (row.points + gained,
                              row.goal_difference + swing, games == 0)
    return final


def ends_above(final, a, b):
    """True when a surely finishes above b: more points, or level with both
    finished and a better goal difference."""
    pa, ga, done_a = final[a]
    pb, gb, done_b = final[b]
    return pa > pb or (pa == pb and done_a and done_b and ga > gb)


# Ismail-9 AC2-12 | Random testing
# Input: 600 random tables with random games left (0 to 3), relegation
# places (-1 to 9) and target; every active team is checked
# Expected:
#   - rejected exactly for a withdrawn team or relegation places that do
#     not fit; the table is not changed
#   - at most one CHAMPION, which then finishes above every rival in 30
#     random ends of the season
#   - a RELEGATED team is in the zone and finishes below the team just
#     above it; a SAFE team is not in the zone and finishes above every
#     team in it
#   - "points needed" is 0 exactly when the outcome is decided
def test_random_tables():
    rng = random.Random(3095)
    decided = 0
    for _ in range(600):
        rows = random_table(rng)
        active = [row for row in rows if not row.withdrawn]
        games_left = {row.team_id: rng.randint(0, 3) for row in rows}
        places = rng.randint(-1, 9)
        target = rng.choice([TITLE, RELEGATION])
        before = copy.deepcopy(rows)
        results = {row.team_id: check_clinched(row.team_id, rows, games_left,
                                               WIN, places, target)
                   for row in rows}
        assert rows == before
        bad_places = target == RELEGATION and not 0 <= places < len(active)
        for row in rows:
            status, needed, errors = results[row.team_id]
            assert (status is None) is (row.withdrawn or bad_places)
            if status is not None:
                assert errors == [] and (needed == 0) is (
                    status != NOT_DECIDED)
        if bad_places:
            continue
        champions = [t for t, r in results.items() if r[0] == CHAMPION]
        assert len(champions) <= 1
        zone, line = [], None
        if target == RELEGATION:
            zone = [row.team_id for row in active[len(active) - places:]
                    ] if places else []
            line = active[len(active) - places - 1].team_id
        for _ in range(30):
            final = finish(rng, active, games_left)
            for t in champions:
                assert all(ends_above(final, t, r.team_id)
                           for r in active if r.team_id != t)
            for t, (status, _, _) in results.items():
                if status == RELEGATED:
                    assert t in zone and ends_above(final, line, t)
                elif status == SAFE:
                    assert t not in zone
                    assert all(ends_above(final, t, z) for z in zone)
        decided += sum(r[0] in (CHAMPION, RELEGATED, SAFE)
                       for r in results.values())
    assert decided > 300  # decided outcomes were really exercised
