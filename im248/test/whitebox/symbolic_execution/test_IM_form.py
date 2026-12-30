# Technique: Symbolic execution
# Tool(s): pytest, coverage.py (path conditions solved by hand)
# Owner: Ismail Mahomed
# Function under test: get_form (Ismail-7)
#
# Bounded model: one match in the list; win 3 points, draw 1.
# Symbols: K team known, n form length, V venue, S the match is played with
# a result, R T001's role in the match (H home, A away, O not playing),
# g and h the home and away goals, B both teams forfeited.

import pytest

from league.constants import FormFlag, MatchStatus, ResultType
from league.models import Match, Result
from league.results.IM_form import get_form

TEAMS = ["T001", "T002", "T003"]
NO_FORM, IN_FORM, NORMAL, POOR = (FormFlag.NO_FORM, FormFlag.IN_FORM,
                                  FormFlag.NORMAL, FormFlag.POOR_FORM)
TEAMS_FOR_ROLE = {"H": ("T001", "T002"), "A": ("T002", "T001"),
                  "O": ("T002", "T003")}


def run(known, length, venue, played, role, goals, both_forfeit):
    """get_form for one match built from the symbols' values. Returns the
    number of errors, or (results, flag)."""
    home, away = TEAMS_FOR_ROLE[role]
    kind = ResultType.BOTH_FORFEIT if both_forfeit else ResultType.NORMAL
    status = MatchStatus.PLAYED if played else MatchStatus.SCHEDULED
    matches = [Match("M001", 1, home, away, status=status,
                     result=Result("M001", goals[0], goals[1], kind))]
    summary, errors = get_form("T001" if known else "T009", TEAMS, matches,
                               3, 1, length, venue)
    if errors:
        assert summary is None
        return len(errors)
    return summary.results, summary.form_flag


# Ismail-7 AC1-2, AC10 | Symbolic execution PC1 to PC7
# Input: a solution of each path condition that has at least one bad input
# Expected: one error for each bad input
@pytest.mark.parametrize("known, length, venue, errors", [
    (False, 5, "all", 1),   # PC1: not K
    (True, 0, "all", 1),    # PC2: n < 1 or n > 10
    (True, 5, "x", 1),      # PC3: V not valid
    (False, 11, "all", 2),  # PC4: not K, n bad
    (False, 5, "x", 2),     # PC5: not K, V bad
    (True, 0, "x", 2),      # PC6: n bad, V bad
    (False, 0, "x", 3),     # PC7: all three
])
def test_symbolic_pc1_to_pc7(known, length, venue, errors):
    assert run(known, length, venue, True, "H", (1, 0), False) == errors


# Ismail-7 AC3, AC5-6, AC10-11 | Symbolic execution PC8 to PC19
# Input: K, n = 5 and a solution of each path condition
# Expected: (results, flag)
@pytest.mark.parametrize("venue, played, role, goals, both, expected", [
    ("all", False, "H", (0, 0), False, ([], NO_FORM)),       # PC8:  not S
    ("all", True, "O", (0, 0), False, ([], NO_FORM)),        # PC9:  R = O
    ("away", True, "H", (0, 0), False, ([], NO_FORM)),       # PC10: H, V = away
    ("home", True, "A", (0, 0), False, ([], NO_FORM)),       # PC11: A, V = home
    ("home", True, "H", (0, 0), True, (["L"], POOR)),        # PC12: H, B
    ("all", True, "H", (1, 0), False, (["W"], IN_FORM)),     # PC13: H, g > h
    ("all", True, "H", (0, 1), False, (["L"], POOR)),        # PC14: H, g < h
    ("all", True, "H", (2, 2), False, (["D"], NORMAL)),      # PC15: H, g = h
    ("away", True, "A", (0, 0), True, (["L"], POOR)),        # PC16: A, B
    ("all", True, "A", (0, 1), False, (["W"], IN_FORM)),     # PC17: A, h > g
    ("all", True, "A", (1, 0), False, (["L"], POOR)),        # PC18: A, h < g
    ("away", True, "A", (3, 3), False, (["D"], NORMAL)),     # PC19: A, g = h
])
def test_symbolic_pc8_to_pc19(venue, played, role, goals, both, expected):
    assert run(True, 5, venue, played, role, goals, both) == expected
