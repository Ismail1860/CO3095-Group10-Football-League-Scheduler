# Technique: Concolic testing
# Tool(s): pytest, coverage.py (constraints negated and solved by hand)
# Owner: Ismail Mahomed
# Function under test: build_h2h_table (Ismail-4)
# Run table: docs/symbolic/im248/IM_head_to_head.md
#
# Bounded model: team A = T001 (Ashford), team B = T002 (Barton), and one game
# M. Points are fixed at 3/1/0.
# Symbols: n number of different teams; O the game has a team outside the
# group; S status; R the game has a result; K result type; H, X home and away
# goals; Z a place is at stake.
#
# Seed: n = 1, game A v B PLAYED, BOTH_FORFEIT 0-0, Z = True. Each run negates
# the last constraint whose other side is not explored yet. Inputs that the
# kept constraints do not mention go back to their seed value.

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

PO = [("T001", PLAY_OFF), ("T002", PLAY_OFF)]
AB = [("T001", ALPHABETICAL), ("T002", ALPHABETICAL)]


# Ismail-4 AC1 | Concolic testing run 1 (seed)
# Input: n = 1 | Expected: rejected. Negate n < 2 -> add Barton (run 2)
def test_concolic_run_1():
    order, provisional, errors = h2h(
        ["T001"], [game("T001", "T002", 0, 0, PLAYED, BOTH)], True)
    assert (order, provisional, len(errors)) == ([], False, 1)


# Ismail-4 AC2-11 | Concolic testing runs 2 to 17
# Input: solved from the constraint negated after the run before
# Expected: (order, provisional)
@pytest.mark.parametrize("match, decides, expected", [
    # Run 2: n = 2. Path ends K = BOTH_FORFEIT, X = 0, Z. Negate Z
    (game("T001", "T002", 0, 0, PLAYED, BOTH), True, (PO, False)),
    # Run 3: Z = False. Negate X = 0 -> X = 1 (Z back to seed True)
    (game("T001", "T002", 0, 0, PLAYED, BOTH), False, (AB, False)),
    # Run 4: X = 1, B ahead on away goals. Negate K = BOTH_FORFEIT
    (game("T001", "T002", 0, 1, PLAYED, BOTH), True,
     ([("T002", AWAY_GOALS), ("T001", AWAY_GOALS)], False)),
    # Run 5: K normal, 0-0 (X back to seed 0). Path ends H = X, X = 0, Z
    (game("T001", "T002", 0, 0), True, (PO, False)),
    # Run 6: Z = False. Negate X = 0 -> H = X = 1
    (game("T001", "T002", 0, 0), False, (AB, False)),
    # Run 7: 1-1. Negate "not H < X" -> H = 0, X = 1
    (game("T001", "T002", 1, 1), True,
     ([("T002", AWAY_GOALS), ("T001", AWAY_GOALS)], False)),
    # Run 8: 0-1. Negate "not H > X" -> H = 1, X = 0
    (game("T001", "T002", 0, 1), True,
     ([("T002", POINTS), ("T001", POINTS)], False)),
    # Run 9: 1-0. Negate R (the second condition of D4) -> no result
    (game("T001", "T002", 1, 0), True,
     ([("T001", POINTS), ("T002", POINTS)], False)),
    # Run 10: PLAYED with no result. Path ends Z. Negate Z
    (game("T001", "T002", has_result=False), True, (PO, False)),
    # Run 11: Z = False. Negate S = PLAYED -> S = SCHEDULED
    (game("T001", "T002", has_result=False), False, (AB, False)),
    # Run 12: SCHEDULED, provisional. Negate Z
    (game("T001", "T002", status=MatchStatus.SCHEDULED), True, (PO, True)),
    # Run 13: Z = False. Negate "S not played yet" -> S = CANCELLED
    (game("T001", "T002", status=MatchStatus.SCHEDULED), False, (AB, True)),
    # Run 14: CANCELLED. Negate Z
    (game("T001", "T002", status=MatchStatus.CANCELLED), True, (PO, False)),
    # Run 15: Z = False. Negate "not O" -> the game is A v an outside team
    (game("T001", "T002", status=MatchStatus.CANCELLED), False, (AB, False)),
    # Run 16: O. Negate Z
    (game("T001", "T009", 0, 0, PLAYED, BOTH), True, (PO, False)),
    # Run 17: Z = False. Nothing left to negate, stop
    (game("T001", "T009", 0, 0, PLAYED, BOTH), False, (AB, False)),
])
def test_concolic_runs_2_to_17(match, decides, expected):
    order, provisional, errors = h2h(["T001", "T002"], [match], decides)
    assert (order, provisional) == expected
    assert errors == []
