# Technique: Statement coverage
# Tool(s): pytest, coverage.py
# Owner: Ismail Mahomed
# Function under test: compare_teams (Ismail-3)
# Goal: run every statement at least once. There are 15 return statements and
# each call reaches one of them, so 15 cases are the fewest possible.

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


# Ismail-3 AC1-8, AC10-11 | Statement coverage
# Input: the one value that leads to each return; everything else is level
# Expected: the value of that return statement
@pytest.mark.parametrize("values, expected", [
    (dict(withdrawn=(True, False)), 1),
    (dict(withdrawn=(False, True)), -1),
    (dict(points=(31, 30)), -1),
    (dict(points=(30, 31)), 1),
    (dict(difference=(11, 10)), -1),
    (dict(difference=(10, 11)), 1),
    (dict(goals=(26, 25)), -1),
    (dict(goals=(25, 26)), 1),
    (dict(h2h_points=(4, 1)), -1),
    (dict(h2h_points=(1, 4)), 1),
    (dict(h2h_away=(2, 1)), -1),
    (dict(h2h_away=(1, 2)), 1),
    (dict(decides=True), 0),
    (dict(names=("Ashford", "Barton")), -1),
    (dict(names=("Barton", "Ashford")), 1),
])
def test_statement_each_return(values, expected):
    assert run(**values) == expected
