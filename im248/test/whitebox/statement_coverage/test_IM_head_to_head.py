# Technique: Statement coverage
# Tool(s): pytest, coverage.py
# Owner: Ismail Mahomed
# Function under test: build_h2h_table (Ismail-4)
# Goal: run every statement at least once with as few tests as possible (3).

from league.constants import MatchStatus, ResultType
from league.models import Match, Result
from league.results.IM_head_to_head import (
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


# Ismail-4 AC1 | Statement coverage
# Input: one team | Expected: the reject statement, one error
def test_statement_reject():
    order, provisional, errors = h2h(["T001"], [])
    assert (order, provisional, len(errors)) == ([], False, 1)


# Ismail-4 AC2-8, AC10-11 | Statement coverage
# Input: Ashford won both its games (6 points, 1 away goal); Barton v Corby
# was a 0-0 draw and Corby v Barton a double forfeit; Barton played an outside
# team; Ashford v Corby is still to be played; a place is at stake
# Expected: Ashford first on points, then Barton and Corby re-applied on
# their own, still level, so a play-off; provisional
def test_statement_main_run():
    matches = [game("T001", "T002", 1, 0), game("T003", "T001", 0, 1),
               game("T002", "T003", 0, 0), game("T003", "T002", 0, 0, PLAYED, BOTH),
               game("T002", "T009", 4, 0),
               game("T001", "T003", status=MatchStatus.SCHEDULED)]
    assert h2h(["T001", "T002", "T003"], matches, True) == (
        [("T001", POINTS), ("T002", PLAY_OFF), ("T003", PLAY_OFF)], True, [])


# Ismail-4 AC6 | Statement coverage
# Input: two 1-1 draws, Ashford's away goals 2 against Barton's 1
# Expected: the "split by away goals" statement; Ashford first
def test_statement_away_goals():
    matches = [game("T001", "T002", 1, 1), game("T002", "T001", 2, 2)]
    assert h2h(["T001", "T002"], matches) == (
        [("T001", AWAY_GOALS), ("T002", AWAY_GOALS)], False, [])
