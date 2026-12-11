# Technique: Symbolic execution
# Tool(s): pytest, coverage.py (path conditions solved by hand)
# Owner: Ismail Mahomed
# Function under test: build_h2h_table (Ismail-4)
# Tree and path conditions: docs/symbolic/im248/IM_head_to_head.md
#
# Bounded model: team A = T001 (Ashford), team B = T002 (Barton), and one game
# M. Points are fixed at 3/1/0.
# Symbols: n number of different teams; O the game has a team outside the
# group; S status; R the game has a result; K result type; H, X home and away
# goals; Z a place is at stake.

import pytest

from league.constants import MatchStatus, ResultType
from league.models import Match, Result
from league.results.IM_head_to_head import (
    ALPHABETICAL,
    AWAY_GOALS,
    PLAY_OFF,
    POINTS,
    build_h2h_table,
)

NAMES = {"T001": "Ashford", "T002": "Barton", "T003": "Corby",
         "T009": "Outside"}
PLAYED = MatchStatus.PLAYED
BOTH = ResultType.BOTH_FORFEIT


def game(home, away, home_goals=0, away_goals=0, status=PLAYED,
         result_type=ResultType.NORMAL, has_result=True):
    """A match. A match that is not PLAYED has no result."""
    result = None
    if status == PLAYED and has_result:
        result = Result("M-" + home + away, home_goals, away_goals, result_type)
    return Match("M-" + home + away, 1, home, away, status=status, result=result)


def h2h(team_ids, matches, decides=False):
    return build_h2h_table(team_ids, matches, 3, 1, 0, NAMES, decides)

OUTSIDE = game("T001", "T009")
AB = [("T001", ALPHABETICAL), ("T002", ALPHABETICAL)]
PO = [("T001", PLAY_OFF), ("T002", PLAY_OFF)]


# Ismail-4 AC1 | Symbolic execution PC1: n < 2
# Input: n = 1 | Expected: rejected
def test_symbolic_pc1():
    assert h2h(["T001"], [OUTSIDE])[2] != []


# Ismail-4 AC2-11 | Symbolic execution PC2 to PC17 (n = 2)
# Input: one solution of each path condition, the game is A at home to B
# Expected: (order, provisional)
@pytest.mark.parametrize("match, decides, expected", [
    # PC2, PC3: O, then Z or not Z
    (OUTSIDE, True, (PO, False)),
    (OUTSIDE, False, (AB, False)),
    # PC4, PC5: not O, S = PLAYED, R, K = BOTH_FORFEIT, X = 0, then Z or not
    (game("T001", "T002", 0, 0, PLAYED, BOTH), True, (PO, False)),
    (game("T001", "T002", 0, 0, PLAYED, BOTH), False, (AB, False)),
    # PC6: ... K = BOTH_FORFEIT, X > 0: B ahead on away goals
    (game("T001", "T002", 0, 1, PLAYED, BOTH), False,
     ([("T002", AWAY_GOALS), ("T001", AWAY_GOALS)], False)),
    # PC7, PC8: K normal, H = X = 0, then Z or not
    (game("T001", "T002", 0, 0), True, (PO, False)),
    (game("T001", "T002", 0, 0), False, (AB, False)),
    # PC9: K normal, H = X > 0: B ahead on away goals
    (game("T001", "T002", 1, 1), False,
     ([("T002", AWAY_GOALS), ("T001", AWAY_GOALS)], False)),
    # PC10: K normal, H < X: B ahead on points
    (game("T001", "T002", 0, 1), False,
     ([("T002", POINTS), ("T001", POINTS)], False)),
    # PC11: K normal, H > X: A ahead on points
    (game("T001", "T002", 1, 0), False,
     ([("T001", POINTS), ("T002", POINTS)], False)),
    # PC12, PC13: S = PLAYED, no result, then Z or not
    (game("T001", "T002", has_result=False), True, (PO, False)),
    (game("T001", "T002", has_result=False), False, (AB, False)),
    # PC14, PC15: S not played yet, then Z or not
    (game("T001", "T002", status=MatchStatus.SCHEDULED), True, (PO, True)),
    (game("T001", "T002", status=MatchStatus.SCHEDULED), False, (AB, True)),
    # PC16, PC17: S = CANCELLED or EXPUNGED, then Z or not
    (game("T001", "T002", status=MatchStatus.CANCELLED), True, (PO, False)),
    (game("T001", "T002", status=MatchStatus.CANCELLED), False, (AB, False)),
])
def test_symbolic_pc2_to_pc17(match, decides, expected):
    order, provisional, errors = h2h(["T002", "T001"], [match], decides)
    assert (order, provisional) == expected
    assert errors == []
