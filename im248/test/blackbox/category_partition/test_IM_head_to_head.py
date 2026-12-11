# Technique: Category partition
# Tool(s): pytest, coverage.py
# Owner: Ismail Mahomed
# Function under test: build_h2h_table (Ismail-4)
#
# Categories and choices:
#   Group size     2 | 3 | 4 | fewer than 2 [error]
#   Group matches  all played | some not played yet | some dropped
#   Other matches  none | some with outside teams
#   Result types   normal only | with a forfeit | with both teams forfeiting
#   Split          by points | by away goals | after re-applying | none
#   Place decided  yes | no  (only matters when nothing splits the teams)
#
# Each frame lists the choices it uses. Error frames are tested once.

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
         "T004": "Dover", "T009": "Outside"}


def game(home, away, home_goals, away_goals, status=MatchStatus.PLAYED,
         result_type=ResultType.NORMAL):
    """A match between two teams. A match that is not played has no result."""
    result = None
    if status == MatchStatus.PLAYED:
        result = Result("M-" + home + away, home_goals, away_goals, result_type)
    return Match("M-" + home + away, 1, home, away, status=status, result=result)


def h2h(team_ids, matches, decides=False, points=(3, 1, 0)):
    return build_h2h_table(team_ids, matches, *points, NAMES, decides)


PLAYED = MatchStatus.PLAYED
FORFEIT = ResultType.FORFEIT
BOTH = ResultType.BOTH_FORFEIT

# Four teams: the other three drew 1-1 with each other and each won 0-1 at
# Dover, so all three have 5 points and 2 away goals. Dover is split off
# last by points, the other three re-apply and still cannot be split.
FOUR = [game("T001", "T002", 1, 1), game("T002", "T003", 1, 1),
        game("T003", "T001", 1, 1), game("T004", "T001", 0, 1),
        game("T004", "T002", 0, 1), game("T004", "T003", 0, 1)]


# Ismail-4 AC1-11 | Category partition (valid frames)
# Input: group, matches, place decided
# Expected: (order, provisional, errors)
@pytest.mark.parametrize("team_ids, matches, decides, expected", [
    # F1: size 2, all played, normal, split by points
    (["T001", "T002"], [game("T001", "T002", 3, 0)], False,
     [("T001", POINTS), ("T002", POINTS)]),
    # F2: size 2, all played, with a forfeit, split by points
    (["T001", "T002"], [game("T001", "T002", 1, 1),
                        game("T002", "T001", 3, 0, PLAYED, FORFEIT)], True,
     [("T002", POINTS), ("T001", POINTS)]),
    # F3: size 2, with outside matches, split by away goals
    (["T002", "T001"], [game("T001", "T002", 0, 0), game("T002", "T001", 1, 1),
                        game("T001", "T009", 0, 9)], False,
     [("T001", AWAY_GOALS), ("T002", AWAY_GOALS)]),
    # F4: size 2, both forfeited, no split, place decided
    (["T001", "T002"], [game("T001", "T002", 0, 0, PLAYED, BOTH)], True,
     [("T001", PLAY_OFF), ("T002", PLAY_OFF)]),
    # F5: size 3, some dropped, split by points
    (["T001", "T002", "T003"],
     [game("T001", "T002", 1, 0), game("T002", "T003", 1, 0),
      game("T001", "T003", 1, 0), game("T003", "T002", 5, 0,
                                       MatchStatus.CANCELLED)], False,
     [("T001", POINTS), ("T002", POINTS), ("T003", POINTS)]),
    # F6: size 3, all played, no split, alphabetical
    (["T003", "T002", "T001"],
     [game("T001", "T002", 1, 0), game("T002", "T003", 1, 0),
      game("T003", "T001", 1, 0)], False,
     [("T001", ALPHABETICAL), ("T002", ALPHABETICAL), ("T003", ALPHABETICAL)]),
    # F7: size 4, all played, split by points then re-applied, no split
    #     among the last three, place decided
    (["T001", "T002", "T003", "T004"], FOUR, True,
     [("T001", PLAY_OFF), ("T002", PLAY_OFF), ("T003", PLAY_OFF),
      ("T004", POINTS)]),
])
def test_valid_frames(team_ids, matches, decides, expected):
    assert h2h(team_ids, matches, decides) == (expected, False, [])


# Ismail-4 AC3-4 | Category partition (frame F8)
# Input: size 3, some matches not played yet, with outside matches
# Expected: split by points, provisional
def test_provisional_frame():
    matches = [game("T001", "T002", 1, 0), game("T002", "T003", 1, 0),
               game("T003", "T001", 0, 0, MatchStatus.POSTPONED),
               game("T009", "T001", 0, 0, MatchStatus.SCHEDULED)]
    assert h2h(["T001", "T002", "T003"], matches) == (
        [("T001", POINTS), ("T002", POINTS), ("T003", POINTS)], True, [])


# Ismail-4 AC1 | Category partition (error frame F9)
# Input: one team | Expected: rejected
def test_error_frame():
    order, provisional, errors = h2h(["T004"], FOUR, True)
    assert (order, provisional, len(errors)) == ([], False, 1)
