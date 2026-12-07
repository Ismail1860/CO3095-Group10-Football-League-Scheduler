# Technique: Random testing
# Tool(s): pytest, coverage.py, random (seeded so every run is the same)
# Owner: Ismail Mahomed
# Function under test: compare_teams (Ismail-3)
# Values come from small ranges so that level teams turn up often.

import functools
import random

from league.models import TableRow
from league.results.IM_compare_teams import compare_teams


def random_row(rng, number):
    return TableRow("T%03d" % number, "Team %02d" % number,
                    points=rng.randint(0, 2), goal_difference=rng.randint(-1, 1),
                    goals_for=rng.randint(0, 1), withdrawn=rng.random() < 0.2)


# Ismail-3 AC6, AC11 | Random testing
# Input: 2000 random pairs of teams
# Expected: the result is -1, 0 or 1, swapping the teams reverses it, and 0
# only appears when a place is at stake; all three results turn up
def test_random_pairs_are_consistent():
    rng = random.Random(3095)
    seen = set()
    for _ in range(2000):
        a, b = random_row(rng, 1), random_row(rng, 2)
        points_a, points_b = rng.randint(0, 2), rng.randint(0, 2)
        away_a, away_b = rng.randint(0, 1), rng.randint(0, 1)
        complete, decides = rng.random() < 0.5, rng.random() < 0.5
        forward = compare_teams(a, b, points_a, points_b, away_a, away_b,
                                complete, decides)
        backward = compare_teams(b, a, points_b, points_a, away_b, away_a,
                                 complete, decides)
        assert forward in (-1, 0, 1)
        assert backward == -forward
        if forward == 0:
            assert decides
        seen.add(forward)
    assert seen == {-1, 0, 1}


# Ismail-3 AC1-3, AC7-8, AC11 | Random testing
# Input: 200 random tables of 12 teams, sorted with compare_teams
# Expected: withdrawn teams last, then points, goal difference and goals from
# high to low, then names from A to Z
def test_random_tables_sort_correctly():
    rng = random.Random(3096)
    for _ in range(200):
        rows = [random_row(rng, number) for number in range(12)]
        rng.shuffle(rows)
        rows.sort(key=functools.cmp_to_key(
            lambda a, b: compare_teams(a, b, 0, 0, 0, 0, False, False)))
        order = [(row.withdrawn, -row.points, -row.goal_difference,
                  -row.goals_for, row.team_name) for row in rows]
        assert order == sorted(order)
