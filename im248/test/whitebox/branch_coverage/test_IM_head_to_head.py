# Technique: Branch coverage
# Tool(s): pytest, coverage.py (run with --branch)
# Owner: Ismail Mahomed
# Function under test: build_h2h_table (Ismail-4)
# Goal: take both sides of every decision, and each condition inside D3 and
# D4 both ways. Loops (D2, D6, D8, D13, D17, D18) are run 0 times and more
# than once where possible.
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


# Ismail-4 AC1 | Branch coverage | Input: one team | Expected: D1 true, rejected
def test_branch_d1_true():
    assert h2h(["T002"], [game("T001", "T002")])[2] != []


# Ismail-4 AC2-4, AC8 | Branch coverage
# Input: two teams and one game that is not counted, for each reason below
# Expected: nothing splits them, so alphabetical; provisional as listed
@pytest.mark.parametrize("match, provisional", [
    (game("T009", "T002"), False),                          # D3 true, home outside
    (game("T001", "T009"), False),                          # D3 true, away outside
    (game("T001", "T002", has_result=False), False),        # D4 false, no result
    (game("T001", "T002", status=MatchStatus.POSTPONED), True),   # D5 true
    (game("T001", "T002", status=MatchStatus.CANCELLED), False),  # D5 false
])
def test_branch_d3_d4_d5(match, provisional):
    assert h2h(["T002", "T001"], [match]) == (
        [("T001", ALPHABETICAL), ("T002", ALPHABETICAL)], provisional, [])


# Ismail-4 AC5, AC11 | Branch coverage
# Input: one counted game of each kind | Expected: as listed
@pytest.mark.parametrize("match, expected", [
    # D10 true: both forfeit, no points, level: alphabetical
    (game("T001", "T002", 0, 0, PLAYED, BOTH),
     [("T001", ALPHABETICAL), ("T002", ALPHABETICAL)]),
    # D11 true: home win, split by points (D14 false, D15 false, D19 true)
    (game("T002", "T001", 2, 0), [("T002", POINTS), ("T001", POINTS)]),
    # D12 true: away win
    (game("T002", "T001", 0, 2), [("T001", POINTS), ("T002", POINTS)]),
    # D12 false: draw with away goals, split by away goals (D19 false)
    (game("T001", "T002", 1, 1), [("T002", AWAY_GOALS), ("T001", AWAY_GOALS)]),
])
def test_branch_d10_d11_d12_d19(match, expected):
    assert h2h(["T001", "T002"], [match]) == (expected, False, [])


# Ismail-4 AC8 | Branch coverage
# Input: no games at all (D2 and D8 run 0 times), place decided or not
# Expected: D14 true, D15 true, D16 true then false
@pytest.mark.parametrize("decides, fallback", [(True, PLAY_OFF),
                                                (False, ALPHABETICAL)])
def test_branch_d15_d16(decides, fallback):
    assert h2h(["T002", "T001"], [], decides) == (
        [("T001", fallback), ("T002", fallback)], False, [])


# Ismail-4 AC7 | Branch coverage
# Input: Ashford beat Barton and Corby; Barton beat Corby
# Expected: three runs (D13 twice, D18 three times). Then, with two 0-0 draws
# between Barton and Corby, those two are re-applied alone after Ashford is
# split off. Ashford's games are skipped: D9 true through its first condition
# (Ashford at home to Barton) and its second (Corby at home to Ashford). The
# two are still level, so alphabetical
def test_branch_d9_d13_d18():
    matches = [game("T001", "T002", 1, 0), game("T001", "T003", 1, 0),
               game("T002", "T003", 1, 0)]
    assert h2h(["T003", "T002", "T001"], matches) == (
        [("T001", POINTS), ("T002", POINTS), ("T003", POINTS)], False, [])
    level = [game("T001", "T002", 1, 0), game("T003", "T001", 0, 1),
             game("T002", "T003", 0, 0), game("T003", "T002", 0, 0)]
    assert h2h(["T003", "T002", "T001"], level) == (
        [("T001", POINTS), ("T002", ALPHABETICAL), ("T003", ALPHABETICAL)],
        False, [])
