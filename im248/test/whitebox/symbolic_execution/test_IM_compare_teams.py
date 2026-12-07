# Technique: Symbolic execution
# Tool(s): pytest, coverage.py (path conditions solved by hand)
# Owner: Ismail Mahomed
# Function under test: compare_teams (Ismail-3)
# Tree and path conditions: docs/symbolic/im248/IM_compare_teams.md
#
# Symbols (a for team A, b for team B): W withdrawn, P points, D goal
# difference, G goals scored, H head-to-head points, X head-to-head away goals,
# N name; C head-to-head complete; Z position decides a place

import pytest

from league.models import TableRow
from league.results.IM_compare_teams import compare_teams


def run(withdrawn=(False, False), points=(30, 30), difference=(10, 10),
        goals=(25, 25), h2h_points=(3, 3), h2h_away=(1, 1), complete=True,
        decides=False, names=("Ashford", "Barton")):
    """Compare A with B. Each pair is (value for A, value for B)."""
    row_a, row_b = [
        TableRow("T00%d" % (i + 1), names[i], points=points[i],
                 goal_difference=difference[i], goals_for=goals[i],
                 withdrawn=withdrawn[i])
        for i in (0, 1)]
    return compare_teams(row_a, row_b, *h2h_points, *h2h_away, complete,
                         decides)


# Ismail-3 AC1-11 | Symbolic execution PC1 to PC18
# Input: the smallest solution of each path condition. "Level" values are 0, so
# only the symbols in the last constraint are above 0
# Expected: the value returned at the end of that path
@pytest.mark.parametrize("values, expected", [
    (dict(withdrawn=(True, False)), 1),               # PC1:  Wa, not Wb
    (dict(withdrawn=(False, True)), -1),              # PC2:  Wb, not Wa
    (dict(points=(1, 0)), -1),                        # PC3:  Wa=Wb, Pa>Pb
    (dict(points=(0, 1)), 1),                         # PC4:  Wa=Wb, Pa<Pb
    (dict(difference=(1, 0)), -1),                    # PC5:  Pa=Pb, Da>Db
    (dict(difference=(0, 1)), 1),                     # PC6:  Pa=Pb, Da<Db
    (dict(goals=(1, 0)), -1),                         # PC7:  Da=Db, Ga>Gb
    (dict(goals=(0, 1)), 1),                          # PC8:  Da=Db, Ga<Gb
    (dict(h2h_points=(1, 0)), -1),                    # PC9:  Ga=Gb, C, Ha>Hb
    (dict(h2h_points=(0, 1)), 1),                     # PC10: Ga=Gb, C, Ha<Hb
    (dict(h2h_away=(1, 0)), -1),                      # PC11: Ha=Hb, Xa>Xb
    (dict(h2h_away=(0, 1)), 1),                       # PC12: Ha=Hb, Xa<Xb
    (dict(decides=True), 0),                          # PC13: Xa=Xb, Z
    (dict(names=("A", "B")), -1),                     # PC14: Xa=Xb, not Z, Na<Nb
    (dict(names=("B", "A")), 1),                      # PC15: Xa=Xb, not Z, Na>Nb
    (dict(complete=False, decides=True), 0),          # PC16: Ga=Gb, not C, Z
    (dict(complete=False, names=("A", "B")), -1),     # PC17: not C, not Z, Na<Nb
    (dict(complete=False, names=("B", "A")), 1),      # PC18: not C, not Z, Na>Nb
])
def test_symbolic_pc1_to_pc18(values, expected):
    level = dict(points=(0, 0), difference=(0, 0), goals=(0, 0),
                 h2h_points=(0, 0), h2h_away=(0, 0))
    level.update(values)
    assert run(**level) == expected
