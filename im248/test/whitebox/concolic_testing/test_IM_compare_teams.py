# Technique: Concolic testing
# Tool(s): pytest, coverage.py (constraints negated and solved by hand)
# Owner: Ismail Mahomed
# Function under test: compare_teams (Ismail-3)
# Run table: docs/symbolic/im248/IM_compare_teams.md
#
# Start from a concrete seed, record the path condition, negate the last
# constraint whose other side has not been explored, solve it, and run again.
# Inputs the kept constraints do not mention go back to their seed value.

import pytest

from league.models import TableRow
from league.results.IM_compare_teams import compare_teams


# Ismail-3 AC1-11 | Concolic testing runs 1 to 18
# Input: seed has A withdrawn and A ahead on everything else. Columns:
# withdrawn, points, goal difference, goals, H2H points, H2H away goals (each
# as A, B), H2H complete, decides a place, name of A (B is always Barton)
# Expected: the last column
@pytest.mark.parametrize(
    "wa, wb, pa, pb, da, db, ga, gb, ha, hb, xa, xb, c, z, name, expected", [
        # Run 1, seed: A withdrawn
        (1, 0, 12, 10, 5, 3, 20, 18, 4, 1, 2, 1, 1, 1, "Ashford", 1),
        # Run 2, negate "only A withdrawn": both withdrawn, so points decide
        (1, 1, 12, 10, 5, 3, 20, 18, 4, 1, 2, 1, 1, 1, "Ashford", -1),
        # Run 3, negate Pa > Pb: Pa = 10, level, so goal difference decides
        (1, 1, 10, 10, 5, 3, 20, 18, 4, 1, 2, 1, 1, 1, "Ashford", -1),
        # Run 4, negate Da > Db: Da = 3
        (1, 1, 10, 10, 3, 3, 20, 18, 4, 1, 2, 1, 1, 1, "Ashford", -1),
        # Run 5, negate Ga > Gb: Ga = 18
        (1, 1, 10, 10, 3, 3, 18, 18, 4, 1, 2, 1, 1, 1, "Ashford", -1),
        # Run 6, negate Ha > Hb: Ha = 1
        (1, 1, 10, 10, 3, 3, 18, 18, 1, 1, 2, 1, 1, 1, "Ashford", -1),
        # Run 7, negate Xa > Xb: Xa = 1, level on everything, play-off
        (1, 1, 10, 10, 3, 3, 18, 18, 1, 1, 1, 1, 1, 1, "Ashford", 0),
        # Run 8, negate Z: no place at stake, alphabetical
        (1, 1, 10, 10, 3, 3, 18, 18, 1, 1, 1, 1, 1, 0, "Ashford", -1),
        # Run 9, negate Na < Nb: A is called Corby
        (1, 1, 10, 10, 3, 3, 18, 18, 1, 1, 1, 1, 1, 0, "Corby", 1),
        # Run 10, negate "not Xa < Xb": Xa = 0
        (1, 1, 10, 10, 3, 3, 18, 18, 1, 1, 0, 1, 1, 1, "Ashford", 1),
        # Run 11, negate "not Ha < Hb": Ha = 0
        (1, 1, 10, 10, 3, 3, 18, 18, 0, 1, 2, 1, 1, 1, "Ashford", 1),
        # Run 12, negate C: head-to-head skipped, play-off
        (1, 1, 10, 10, 3, 3, 18, 18, 4, 1, 2, 1, 0, 1, "Ashford", 0),
        # Run 13, negate Z
        (1, 1, 10, 10, 3, 3, 18, 18, 4, 1, 2, 1, 0, 0, "Ashford", -1),
        # Run 14, negate Na < Nb
        (1, 1, 10, 10, 3, 3, 18, 18, 4, 1, 2, 1, 0, 0, "Corby", 1),
        # Run 15, negate "not Ga < Gb": Ga = 17
        (1, 1, 10, 10, 3, 3, 17, 18, 4, 1, 2, 1, 1, 1, "Ashford", 1),
        # Run 16, negate "not Da < Db": Da = 2
        (1, 1, 10, 10, 2, 3, 20, 18, 4, 1, 2, 1, 1, 1, "Ashford", 1),
        # Run 17, negate "not Pa < Pb": Pa = 9
        (1, 1, 9, 10, 5, 3, 20, 18, 4, 1, 2, 1, 1, 1, "Ashford", 1),
        # Run 18, negate "not only B withdrawn": Wa = False, Wb = True
        (0, 1, 12, 10, 5, 3, 20, 18, 4, 1, 2, 1, 1, 1, "Ashford", -1),
    ])
def test_concolic_runs_1_to_18(wa, wb, pa, pb, da, db, ga, gb, ha, hb, xa, xb,
                               c, z, name, expected):
    row_a = TableRow("T001", name, points=pa, goal_difference=da, goals_for=ga,
                     withdrawn=bool(wa))
    row_b = TableRow("T002", "Barton", points=pb, goal_difference=db,
                     goals_for=gb, withdrawn=bool(wb))
    assert compare_teams(row_a, row_b, ha, hb, xa, xb, bool(c),
                         bool(z)) == expected
