# Technique: Path coverage
# Tool(s): pytest, coverage.py
# Owner: Ismail Mahomed
# Function under test: build_h2h_table (Ismail-4)
# Goal: cyclomatic complexity is 19 + 1 = 20. Because of the loops there is no
# limit to the number of full paths, so 20 different paths are run. Together
# they take every decision outcome and run each loop 0, 1 and more times. All
# 20 were traced, and no two run the same lines.
#
#   D1  fewer than 2 teams             D11 home goals > away goals
#   D2  for each match                 D12 home goals < away goals
#   D3  a team outside the group       D13 for each ranked team after the first
#   D4  PLAYED with a result           D14 level with the run before it
#   D5  not played yet                 D15 only one run (nobody separates)
#   D6  while groups are pending       D16 decides a place
#   D7  group of one team              D17 for each team in the fallback
#   D8  for each counted match         D18 for each run
#   D9  a team no longer tied          D19 the run's points are unique
#   D10 both teams forfeit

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


# Ismail-4 AC1-11 | Path coverage P1 to P20
# Input: team IDs, games and whether a place is at stake
# Expected: (order, provisional) as listed, no errors except P1
@pytest.mark.parametrize("team_ids, matches, decides, expected", [
    # P1: D1 true, rejected
    (["T001"], [], False, ([], False)),
    # P2: D2 0 times, D8 0 times, D15 true, D16 false, D17 twice
    (["T001", "T002"], [], False,
     ([("T001", ALPHABETICAL), ("T002", ALPHABETICAL)], False)),
    # P3: as P2 with D16 true
    (["T001", "T002"], [], True, ([("T001", PLAY_OFF), ("T002", PLAY_OFF)], False)),
    # P4: D3 true
    (["T001", "T002"], [game("T001", "T009", 1, 0)], False,
     ([("T001", ALPHABETICAL), ("T002", ALPHABETICAL)], False)),
    # P5: D4 false, D5 true
    (["T001", "T002"], [game("T001", "T002", status=MatchStatus.SCHEDULED)],
     False, ([("T001", ALPHABETICAL), ("T002", ALPHABETICAL)], True)),
    # P6: D4 false, D5 false
    (["T001", "T002"], [game("T001", "T002", status=MatchStatus.EXPUNGED)],
     False, ([("T001", ALPHABETICAL), ("T002", ALPHABETICAL)], False)),
    # P7: D10 true
    (["T001", "T002"], [game("T001", "T002", 0, 0, PLAYED, BOTH)], False,
     ([("T001", ALPHABETICAL), ("T002", ALPHABETICAL)], False)),
    # P8: D11 true, D15 false, D18 twice, D19 true, D7 true twice
    (["T001", "T002"], [game("T001", "T002", 1, 0)], False,
     ([("T001", POINTS), ("T002", POINTS)], False)),
    # P9: D12 true
    (["T001", "T002"], [game("T001", "T002", 0, 1)], False,
     ([("T002", POINTS), ("T001", POINTS)], False)),
    # P10: D12 false (0-0 draw), D14 true
    (["T001", "T002"], [game("T001", "T002", 0, 0)], False,
     ([("T001", ALPHABETICAL), ("T002", ALPHABETICAL)], False)),
    # P11: draw with away goals, D19 false
    (["T001", "T002"], [game("T001", "T002", 2, 2)], False,
     ([("T002", AWAY_GOALS), ("T001", AWAY_GOALS)], False)),
    # P12: D2 and D8 twice (home and away games)
    (["T001", "T002"], [game("T001", "T002", 1, 0), game("T002", "T001", 1, 0)],
     True, ([("T001", PLAY_OFF), ("T002", PLAY_OFF)], False)),
    # P13: three teams, D13 twice, D18 three times
    (["T001", "T002", "T003"],
     [game("T001", "T002", 1, 0), game("T001", "T003", 1, 0),
      game("T002", "T003", 1, 0)], False,
     ([("T001", POINTS), ("T002", POINTS), ("T003", POINTS)], False)),
    # P14: three teams level, D14 true twice, D17 three times
    (["T001", "T002", "T003"],
     [game("T001", "T002", 1, 0), game("T002", "T003", 1, 0),
      game("T003", "T001", 1, 0)], False,
     ([("T001", ALPHABETICAL), ("T002", ALPHABETICAL),
       ("T003", ALPHABETICAL)], False)),
    # P15: one team split off, the other two re-applied (D9 true)
    (["T001", "T002", "T003"],
     [game("T001", "T002", 1, 0), game("T001", "T003", 1, 0),
      game("T003", "T002", 0, 1)], False,
     ([("T001", POINTS), ("T002", POINTS), ("T003", POINTS)], False)),
    # P16: split by away goals then by points on re-application
    (["T001", "T002", "T003"],
     [game("T001", "T002", 2, 0), game("T002", "T003", 1, 0),
      game("T003", "T001", 2, 1)], False,
     ([("T001", AWAY_GOALS), ("T002", POINTS), ("T003", POINTS)], False)),
    # P17: last two re-applied and still level, play-off
    (["T001", "T002", "T003"],
     [game("T002", "T001", 0, 1), game("T003", "T001", 0, 1),
      game("T002", "T003", 0, 0)], True,
     ([("T001", POINTS), ("T002", PLAY_OFF), ("T003", PLAY_OFF)], False)),
    # P18: top two re-applied and split, last on points
    (["T003", "T002", "T001"],
     [game("T001", "T003", 1, 0), game("T002", "T003", 1, 0),
      game("T001", "T002", 0, 0)], False,
     ([("T001", ALPHABETICAL), ("T002", ALPHABETICAL), ("T003", POINTS)],
      False)),
    # P19: four teams split into two pairs, each pair re-applied on its own
    (["T004", "T003", "T002", "T001"],
     [game("T001", "T003", 1, 0), game("T001", "T004", 1, 0),
      game("T002", "T003", 1, 0), game("T002", "T004", 1, 0),
      game("T001", "T002", 0, 0), game("T003", "T004", 0, 0)], False,
     ([("T001", ALPHABETICAL), ("T002", ALPHABETICAL), ("T003", ALPHABETICAL),
       ("T004", ALPHABETICAL)], False)),
    # P20: every kind of game in one call
    (["T001", "T002"],
     [game("T001", "T009"), game("T001", "T002", 1, 1),
      game("T002", "T001", status=MatchStatus.ABANDONED),
      game("T002", "T001", 0, 0, PLAYED, BOTH)], False,
     ([("T002", AWAY_GOALS), ("T001", AWAY_GOALS)], True)),
])
def test_paths(team_ids, matches, decides, expected):
    order, provisional, errors = h2h(team_ids, matches, decides)
    assert (order, provisional) == expected
    assert (errors != []) == (team_ids == ["T001"])
