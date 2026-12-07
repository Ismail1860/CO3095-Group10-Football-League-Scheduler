# Technique: Branch coverage
# Tool(s): pytest, coverage.py (run with --branch)
# Owner: Ismail Mahomed
# Function under test: compare_teams (Ismail-3)
# Goal: make every decision true and false. D1 and D2 join two conditions, so
# both teams withdrawn is also tested (first condition true, second false).
#
#   D1 only A withdrawn   D6 GD A < B            D11 H2H points A < B
#   D2 only B withdrawn   D7 goals A > B         D12 H2H away goals A > B
#   D3 points A > B       D8 goals A < B         D13 H2H away goals A < B
#   D4 points A < B       D9 H2H complete        D14 decides a place
#   D5 GD A > B           D10 H2H points A > B   D15 name A before name B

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


# Ismail-3 AC1-5, AC8 | Branch coverage (true side of D1 to D8, D10 to D13)
# Input: the one value that makes the decision true; all before it are false
# Expected: -1 when A is better, 1 when B is better
@pytest.mark.parametrize("values, expected", [
    (dict(withdrawn=(True, False)), 1),   # D1 true
    (dict(withdrawn=(False, True)), -1),  # D2 true
    (dict(points=(31, 30)), -1),          # D3 true
    (dict(points=(30, 31)), 1),           # D4 true
    (dict(difference=(11, 10)), -1),      # D5 true
    (dict(difference=(10, 11)), 1),       # D6 true
    (dict(goals=(26, 25)), -1),           # D7 true
    (dict(goals=(25, 26)), 1),            # D8 true
    (dict(h2h_points=(4, 1)), -1),        # D9 true, D10 true
    (dict(h2h_points=(1, 4)), 1),         # D11 true
    (dict(h2h_away=(2, 1)), -1),          # D12 true
    (dict(h2h_away=(1, 2)), 1),           # D13 true
])
def test_branch_decided_by_record(values, expected):
    assert run(**values) == expected


# Ismail-3 AC6-7, AC10 | Branch coverage (D9, D14, D15 and every false side)
# Input: level records | Expected: as listed
@pytest.mark.parametrize("values, expected", [
    (dict(complete=False, h2h_points=(1, 4)), -1),  # D9 false, D14 false
    (dict(decides=True), 0),                        # D13 false, D14 true
    (dict(names=("Ashford", "Barton")), -1),        # D15 true
    (dict(names=("Barton", "Ashford")), 1),         # D15 false
])
def test_branch_level_records(values, expected):
    assert run(**values) == expected


# Ismail-3 AC8 | Branch coverage (D1 and D2 false with both conditions mixed)
# Input: both teams withdrawn, B ahead on points | Expected: 1, points decide
def test_branch_both_withdrawn():
    assert run(withdrawn=(True, True), points=(30, 31)) == 1
