# Technique: Concolic testing
# Tool(s): pytest, coverage.py (constraints negated and solved by hand)
# Owner: Ismail Mahomed
# Function under test: get_form (Ismail-7)
#
# Bounded model: one match in the list; win 3 points, draw 1.
# Symbols: K team known, n form length, V venue, S the match is played with
# a result, R T001's role in the match (H home, A away, O not playing),
# g and h the home and away goals, B both teams forfeited.
#
# Seed: K = False, n = 0, V = "x", S = False, R = H, g = h = 0, B = False.
# Each run negates the last constraint whose other side is not explored
# yet. Inputs that the kept constraints do not mention go back to their
# seed value.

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


# Ismail-7 AC1-11 | Concolic testing runs 1 to 19
# Input: K, n, V, S, R, (g, h), B solved from the constraint negated after
# the run before
# Expected: the number of errors, or (results, flag)
@pytest.mark.parametrize("values, expected", [
    # Run 1, seed: PC7. Negate "V not valid" -> V = all
    ((False, 0, "x", False, "H", (0, 0), False), 3),
    # Run 2: PC4. Negate "n bad" -> n = 5, V back to the seed
    ((False, 0, "all", False, "H", (0, 0), False), 2),
    # Run 3: PC5. Negate "V not valid" -> V = all
    ((False, 5, "x", False, "H", (0, 0), False), 2),
    # Run 4: PC1. Negate "not K" -> K, n and V back to the seed
    ((False, 5, "all", False, "H", (0, 0), False), 1),
    # Run 5: PC6. Negate "V not valid"
    ((True, 0, "x", False, "H", (0, 0), False), 2),
    # Run 6: PC2. Negate "n bad"
    ((True, 0, "all", False, "H", (0, 0), False), 1),
    # Run 7: PC3. Negate "V not valid"
    ((True, 5, "x", False, "H", (0, 0), False), 1),
    # Run 8: PC8. Negate "not S" -> S
    ((True, 5, "all", False, "H", (0, 0), False), ([], NO_FORM)),
    # Run 9: PC15, a draw. Negate "not g < h" -> h = 1
    ((True, 5, "all", True, "H", (0, 0), False), (["D"], NORMAL)),
    # Run 10: PC14. Negate "not g > h" -> g = 1, h = 0
    ((True, 5, "all", True, "H", (0, 1), False), (["L"], POOR)),
    # Run 11: PC13. Negate "not B" -> B, goals back to the seed
    ((True, 5, "all", True, "H", (1, 0), False), (["W"], IN_FORM)),
    # Run 12: PC12. Negate "V is not away" -> V = away
    ((True, 5, "all", True, "H", (0, 0), True), (["L"], POOR)),
    # Run 13: PC10. Negate "R = H" -> R = A, V = all
    ((True, 5, "away", True, "H", (0, 0), False), ([], NO_FORM)),
    # Run 14: PC19, a draw. Negate "not h < g" -> g = 1
    ((True, 5, "all", True, "A", (0, 0), False), (["D"], NORMAL)),
    # Run 15: PC18. Negate "not h > g" -> g = 0, h = 1
    ((True, 5, "all", True, "A", (1, 0), False), (["L"], POOR)),
    # Run 16: PC17. Negate "not B" -> B, goals back to the seed
    ((True, 5, "all", True, "A", (0, 1), False), (["W"], IN_FORM)),
    # Run 17: PC16. Negate "V is not home" -> V = home
    ((True, 5, "all", True, "A", (0, 0), True), (["L"], POOR)),
    # Run 18: PC11. Negate "R = A" -> R = O
    ((True, 5, "home", True, "A", (0, 0), False), ([], NO_FORM)),
    # Run 19: PC9. Nothing is left to negate
    ((True, 5, "all", True, "O", (0, 0), False), ([], NO_FORM)),
])
def test_concolic_runs_1_to_19(values, expected):
    assert run(*values) == expected
