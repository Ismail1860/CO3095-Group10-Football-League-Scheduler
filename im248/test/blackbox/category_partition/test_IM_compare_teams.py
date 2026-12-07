# Technique: Category partition
# Tool(s): pytest, coverage.py
# Owner: Ismail Mahomed
# Function under test: compare_teams (Ismail-3)
#
# Categories and choices:
#   Withdrawn     neither | A | B | both
#   Table record  A better on points | GD | goals; B better on each; level
#   Head-to-head  A better on points | away goals; B better on each; level
#   H2H complete  yes | no
#   Place decided yes | no
#   Name order    A first | B first
#
# Constraints used to cut the frames down:
#   one team withdrawn       -> nothing else matters
#   table record not level   -> head-to-head, place and name do not matter
#   head-to-head decides only if complete; names only if no place is decided

import pytest

from league.models import TableRow
from league.results.IM_compare_teams import compare_teams

LEVEL = (30, 10, 25)  # points, goal difference, goals scored


def run(a, b, h2h=(3, 3, 1, 1), complete=True, decides=False, withdrawn="",
        names=("Ashford", "Barton")):
    row_a = TableRow("T001", names[0], points=a[0], goal_difference=a[1],
                     goals_for=a[2], withdrawn="A" in withdrawn)
    row_b = TableRow("T002", names[1], points=b[0], goal_difference=b[1],
                     goals_for=b[2], withdrawn="B" in withdrawn)
    return compare_teams(row_a, row_b, *h2h, complete, decides)


# Ismail-3 AC8 | Category partition (withdrawn frames)
# Input: A, B or both withdrawn; A has the better record
# Expected: the withdrawn team is last; if both are, the record decides
@pytest.mark.parametrize("withdrawn, expected", [
    ("A", 1),    # F1
    ("B", -1),   # F2
    ("AB", -1),  # F3
])
def test_withdrawn_frames(withdrawn, expected):
    assert run((40, 10, 25), LEVEL, withdrawn=withdrawn) == expected


# Ismail-3 AC8 | Category partition (withdrawn frame F4)
# Input: both withdrawn, B has the better record | Expected: 1
def test_both_withdrawn_b_better():
    assert run(LEVEL, (40, 10, 25), withdrawn="AB") == 1


# Ismail-3 AC1-3 | Category partition (table record frames)
# Input: A's record against a level B, with and without a place at stake
# Expected: decided by the record, never a play-off
@pytest.mark.parametrize("decides", [True, False])
@pytest.mark.parametrize("record, expected", [
    ((31, 10, 25), -1), ((29, 10, 25), 1),  # F5, F6 points
    ((30, 11, 25), -1), ((30, 9, 25), 1),   # F7, F8 goal difference
    ((30, 10, 26), -1), ((30, 10, 24), 1),  # F9, F10 goals scored
])
def test_table_record_frames(record, expected, decides):
    assert run(record, LEVEL, decides=decides) == expected


# Ismail-3 AC4-7, AC10 | Category partition (level record frames)
# Input: head-to-head (points A, B, away goals A, B), complete, place, names
# Expected: as listed
@pytest.mark.parametrize("h2h, complete, decides, names, expected", [
    # F11 to F14: head-to-head complete and decisive
    ((4, 1, 1, 1), True, True, ("Barton", "Ashford"), -1),
    ((1, 4, 1, 1), True, True, ("Ashford", "Barton"), 1),
    ((3, 3, 2, 1), True, False, ("Barton", "Ashford"), -1),
    ((3, 3, 1, 2), True, False, ("Ashford", "Barton"), 1),
    # F15 to F17: head-to-head complete and level
    ((3, 3, 1, 1), True, True, ("Ashford", "Barton"), 0),
    ((3, 3, 1, 1), True, False, ("Ashford", "Barton"), -1),
    ((3, 3, 1, 1), True, False, ("Barton", "Ashford"), 1),
    # F18 to F20: head-to-head would decide, but is not complete
    ((3, 0, 1, 0), False, True, ("Ashford", "Barton"), 0),
    ((0, 3, 0, 1), False, False, ("Ashford", "Barton"), -1),
    ((3, 0, 1, 0), False, False, ("Barton", "Ashford"), 1),
])
def test_level_record_frames(h2h, complete, decides, names, expected):
    assert run(LEVEL, LEVEL, h2h, complete, decides, names=names) == expected
