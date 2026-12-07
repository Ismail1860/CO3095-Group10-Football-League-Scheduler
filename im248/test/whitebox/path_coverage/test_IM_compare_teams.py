# Technique: Path coverage
# Tool(s): pytest, coverage.py
# Owner: Ismail Mahomed
# Function under test: compare_teams (Ismail-3)
# Goal: run every path. Cyclomatic complexity is 15 + 1 = 16, so a basis set
# has 16 paths. There are only 18 in total, so all of them are run.
#
#   D1 only A withdrawn   D6 GD A < B            D11 H2H points A < B
#   D2 only B withdrawn   D7 goals A > B         D12 H2H away goals A > B
#   D3 points A > B       D8 goals A < B         D13 H2H away goals A < B
#   D4 points A < B       D9 H2H complete        D14 decides a place
#   D5 GD A > B           D10 H2H points A > B   D15 name A before name B
#
# P16 to P18 (head-to-head not complete) go from D9 false straight to D14.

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


# Ismail-3 AC1-11 | Path coverage P1 to P18
# Input: the values that steer down each path; everything else is level
# Expected: the value returned at the end of that path
@pytest.mark.parametrize("values, expected", [
    (dict(withdrawn=(True, False)), 1),                     # P1  D1T
    (dict(withdrawn=(False, True)), -1),                    # P2  D2T
    (dict(points=(45, 30)), -1),                            # P3  D3T
    (dict(points=(30, 45)), 1),                             # P4  D4T
    (dict(difference=(20, 10)), -1),                        # P5  D5T
    (dict(difference=(-20, 10)), 1),                        # P6  D6T
    (dict(goals=(50, 25)), -1),                             # P7  D7T
    (dict(goals=(5, 25)), 1),                               # P8  D8T
    (dict(h2h_points=(6, 0)), -1),                          # P9  D9T D10T
    (dict(h2h_points=(0, 6)), 1),                           # P10 D9T D11T
    (dict(h2h_away=(3, 0)), -1),                            # P11 D9T D12T
    (dict(h2h_away=(0, 3)), 1),                             # P12 D9T D13T
    (dict(decides=True), 0),                                # P13 D9T D14T
    (dict(), -1),                                           # P14 D9T D14F D15T
    (dict(names=("Barton", "Ashford")), 1),                 # P15 D9T D14F D15F
    (dict(complete=False, decides=True), 0),                # P16 D9F D14T
    (dict(complete=False), -1),                             # P17 D9F D14F D15T
    (dict(complete=False, names=("Barton", "Ashford")), 1),  # P18 D9F D14F D15F
])
def test_every_path(values, expected):
    assert run(**values) == expected
