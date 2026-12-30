# Technique: Concolic testing
# Tool(s): pytest, coverage.py (constraints negated and solved by hand)
# Owner: Ismail Mahomed
# Function under test: check_clinched (Ismail-9)
#
# Bounded model: two teams in table order B, then A; A is checked; win = 3.
# Symbols: K A is known, T target, Wd A withdrawn, r relegation places,
# a and b points, x and y games left for A and B, ga and gb goal
# difference. mA = a + 3x and mB = b + 3y are the maximum points.
# L(P, Q): x = y = 0 and P's goal difference is better than Q's.
#
# Seed: K = False, T = title, Wd = False, r = 1, and every number 0. Each
# run negates the last constraint whose other side is not explored yet.
# Inputs that the kept constraints do not mention go back to their seed
# value.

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


# Ismail-9 AC1-12 | Concolic testing runs 1 to 15
# Input: the seed with the values listed, solved from the constraint negated
# after the run before
# Expected: (status, points needed), or a word from the error
@pytest.mark.parametrize("values, expected", [
    # Run 1, seed: PC1. Negate "not K"
    (dict(known=False), "unknown"),
    # Run 2: PC5. Negate "not L(A, B)" -> ga = 1
    (dict(), (NOT_DECIDED, 1)),
    # Run 3: PC6. Negate "mB = a" -> a = 1
    (dict(ga=1), (CHAMPION, 0)),
    # Run 4: PC7. Negate "not mB > a" -> b = 1
    (dict(a=1), (CHAMPION, 0)),
    # Run 5: PC4. Negate "T = title" -> T = relegation
    (dict(b=1), (NOT_DECIDED, 2)),
    # Run 6: PC13. Negate "not L(A, B)" -> ga = 1
    (dict(target=RELEGATION), (NOT_DECIDED, 1)),
    # Run 7: PC14. Negate "mB = a" -> a = 1
    (dict(target=RELEGATION, ga=1), (SAFE, 0)),
    # Run 8: PC15. Negate "not mB > a" -> y = 1, keeping mA >= b
    (dict(target=RELEGATION, a=1), (SAFE, 0)),
    # Run 9: PC12. Negate "the loop runs" -> r = 0
    (dict(target=RELEGATION, y=1), (NOT_DECIDED, 4)),
    # Run 10: PC9. Negate "not (mA = b and L(B, A))" -> gb = 1
    (dict(target=RELEGATION, places=0), (SAFE, 0)),
    # Run 11: PC11. Negate "not mA < b" -> b = 1
    (dict(target=RELEGATION, gb=1), (RELEGATED, 0)),
    # Run 12: PC10. Negate "places fit" -> r = 2
    (dict(target=RELEGATION, b=1), (RELEGATED, 0)),
    # Run 13: PC8. Negate "not Wd" -> Wd
    (dict(target=RELEGATION, places=2), "relegation"),
    # Run 14: PC3. Negate "T is valid" -> T = cup
    (dict(withdrawn=True), "withdrawn"),
    # Run 15: PC2. Nothing is left to negate
    (dict(target="cup"), "target"),
])
def test_concolic_runs_1_to_15(values, expected):
    check(values, expected)
