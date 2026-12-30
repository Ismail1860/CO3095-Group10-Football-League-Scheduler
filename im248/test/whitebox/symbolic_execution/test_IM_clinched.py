# Technique: Symbolic execution
# Tool(s): pytest, coverage.py (path conditions solved by hand)
# Owner: Ismail Mahomed
# Function under test: check_clinched (Ismail-9)
#
# Bounded model: two teams in table order B, then A; A is checked; win = 3.
# Symbols: K A is known, T target, Wd A withdrawn, r relegation places,
# a and b points, x and y games left for A and B, ga and gb goal
# difference. mA = a + 3x and mB = b + 3y are the maximum points.
# L(P, Q): x = y = 0 and P's goal difference is better than Q's.

import pytest

from league.constants import ClinchStatus, ClinchTarget
from league.models import TableRow
from league.results.IM_clinched import check_clinched

CHAMPION, NOT_DECIDED = ClinchStatus.CHAMPION, ClinchStatus.NOT_DECIDED
RELEGATED, SAFE = ClinchStatus.RELEGATED, ClinchStatus.SAFE
TITLE, RELEGATION = ClinchTarget.TITLE, ClinchTarget.RELEGATION


def run(known=True, target=TITLE, withdrawn=False, places=1, a=0, b=0, x=0,
        y=0, ga=0, gb=0):
    """check_clinched for A, built from the symbols' values. Returns
    (status, points needed), or the error text in lower case."""
    rows = [TableRow("B", "Team B", points=b, goal_difference=gb),
            TableRow("A", "Team A", points=a, goal_difference=ga,
                     withdrawn=withdrawn)]
    status, needed, errors = check_clinched(
        "A" if known else "X", rows, {"A": x, "B": y}, 3, places, target)
    if errors:
        assert (status, needed) == (None, 0) and len(errors) == 1
        return errors[0].lower()
    return status, needed


def check(values, expected):
    """Compare run(**values) with a result or a word from the error."""
    result = run(**values)
    if isinstance(expected, str):
        assert expected in result
    else:
        assert result == expected


# Ismail-9 AC1-12 | Symbolic execution PC1 to PC15
# Input: a solution of each path condition (unlisted symbols are 0, True,
# title or 1 as in run())
# Expected: (status, points needed), or a word from the error
@pytest.mark.parametrize("values, expected", [
    # PC1: not K
    (dict(known=False), "unknown"),
    # PC2: T not title or relegation
    (dict(target="cup"), "target"),
    # PC3: Wd
    (dict(withdrawn=True), "withdrawn"),
    # Title, rival B
    (dict(a=5, b=10), (NOT_DECIDED, 6)),                  # PC4:  mB > a
    (dict(a=6, b=3, y=1), (NOT_DECIDED, 1)),              # PC5:  mB = a, not L(A, B)
    (dict(a=6, b=6, ga=2, gb=1), (CHAMPION, 0)),          # PC6:  mB = a, L(A, B)
    (dict(a=7, b=3, y=1), (CHAMPION, 0)),                 # PC7:  mB < a
    # Relegation
    (dict(target=RELEGATION, places=-1), "relegation"),   # PC8:  r < 0 or r >= 2
    (dict(target=RELEGATION, places=0), (SAFE, 0)),       # PC9:  r = 0
    (dict(target=RELEGATION, a=2, b=6, x=1),
     (RELEGATED, 0)),                                     # PC10: r = 1, mA < b
    (dict(target=RELEGATION, a=6, b=6, ga=1, gb=3),
     (RELEGATED, 0)),                                     # PC11: mA = b, L(B, A)
    (dict(target=RELEGATION, a=4, b=6, x=1),
     (NOT_DECIDED, 3)),                                   # PC12: mB > a
    (dict(target=RELEGATION, a=6, b=6),
     (NOT_DECIDED, 1)),                                   # PC13: mB = a, not L(A, B)
    (dict(target=RELEGATION, a=6, b=6, ga=2, gb=1),
     (SAFE, 0)),                                          # PC14: mB = a, L(A, B)
    (dict(target=RELEGATION, a=7, b=3), (SAFE, 0)),       # PC15: mB < a
])
def test_symbolic_pc1_to_pc15(values, expected):
    check(values, expected)
