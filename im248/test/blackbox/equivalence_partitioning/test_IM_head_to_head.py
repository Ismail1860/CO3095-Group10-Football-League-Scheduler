# Technique: Equivalence partitioning
# Tool(s): pytest, coverage.py
# Owner: Ismail Mahomed
# Function under test: build_h2h_table (Ismail-4)
#
# Partitions:
#   tied teams   E1 two (valid)  E2 three or more (valid)  E3 fewer than two (invalid)
#   match teams  E4 both in the group  E5 one team outside the group
#   match status E6 PLAYED  E7 not played yet (SCHEDULED, IN_PROGRESS,
#                POSTPONED, ABANDONED awaiting a decision)
#                E8 never to be played (CANCELLED, EXPUNGED)
#   result       E9 normal  E10 forfeit  E11 both teams forfeit
#   outcome      E12 split by points (including loss points)  E13 split by away goals
#                E14 split after re-applying to the rest  E15 no split, play-off
#                E16 no split, alphabetical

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


# Ismail-4 AC1 | Equivalence partitioning (E3)
# Input: one team, then no teams, then the same team twice
# Expected: rejected with one error, nothing ordered
@pytest.mark.parametrize("team_ids", [["T001"], [], ["T001", "T001"]])
def test_fewer_than_two_teams_rejected(team_ids):
    order, provisional, errors = h2h(team_ids, [game("T001", "T002", 1, 0)])
    assert (order, provisional) == ([], False)
    assert len(errors) == 1
    assert "2" in errors[0]


# Ismail-4 AC5, AC9 | Equivalence partitioning (E1, E4, E6, E9, E12)
# Input: two teams, Barton won the only game 0-1 away
# Expected: Barton then Ashford, both placed by points, final, no errors
def test_two_teams_split_by_points():
    assert h2h(["T001", "T002"], [game("T001", "T002", 0, 1)]) == (
        [("T002", POINTS), ("T001", POINTS)], False, [])


# Ismail-4 AC5 | Equivalence partitioning (E2, E12)
# Input: three teams, Ashford won both its games, Barton beat Corby
# Expected: Ashford, Barton, Corby, all placed by points
def test_three_teams_split_by_points():
    matches = [game("T001", "T002", 2, 0), game("T003", "T001", 0, 1),
               game("T002", "T003", 1, 1), game("T003", "T002", 0, 3)]
    assert h2h(["T003", "T002", "T001"], matches) == (
        [("T001", POINTS), ("T002", POINTS), ("T003", POINTS)], False, [])


# Ismail-4 AC6 | Equivalence partitioning (E13)
# Input: home and away draws, 1-1 at Ashford and 2-2 at Barton
# Expected: Ashford first on away goals (2 to 1)
def test_split_by_away_goals():
    matches = [game("T001", "T002", 1, 1), game("T002", "T001", 2, 2)]
    assert h2h(["T001", "T002"], matches) == (
        [("T001", AWAY_GOALS), ("T002", AWAY_GOALS)], False, [])


# Ismail-4 AC7 | Equivalence partitioning (E14)
# Input: all three on 3 points; Ashford has 1 away goal, the others 0; Corby
# lost to Barton. Corby's name comes before Barton's in this test.
# Expected: Ashford on away goals, then Barton above Corby, because only the
# Barton v Corby game is used once Ashford is removed
def test_reapplied_to_remaining_teams():
    names = dict(NAMES, T002="Zeta", T003="Alpha")
    matches = [game("T001", "T002", 2, 0), game("T002", "T003", 1, 0),
               game("T003", "T001", 2, 1)]
    assert build_h2h_table(["T001", "T002", "T003"], matches, 3, 1, 0,
                           names, False) == (
        [("T001", AWAY_GOALS), ("T002", POINTS), ("T003", POINTS)], False, [])


# Ismail-4 AC8 | Equivalence partitioning (E15)
# Input: one 1-1 draw, the position decides a place | Expected: play-off
def test_no_split_play_off():
    assert h2h(["T002", "T001"], [game("T001", "T002", 1, 1),
                                   game("T002", "T001", 1, 1)], True) == (
        [("T001", PLAY_OFF), ("T002", PLAY_OFF)], False, [])


# Ismail-4 AC8 | Equivalence partitioning (E16)
# Input: one 1-1 draw, nothing at stake | Expected: alphabetical order
def test_no_split_alphabetical():
    assert h2h(["T002", "T001"], [game("T001", "T002", 1, 1),
                                   game("T002", "T001", 1, 1)]) == (
        [("T001", ALPHABETICAL), ("T002", ALPHABETICAL)], False, [])


# Ismail-4 AC2 | Equivalence partitioning (E5)
# Input: Barton beat a team outside the group 5-0; Ashford v Barton was 0-0
# Expected: the outside game is ignored, so the teams cannot be split
def test_match_with_outside_team_ignored():
    matches = [game("T002", "T009", 5, 0), game("T001", "T002", 0, 0),
               game("T009", "T001", 0, 0, MatchStatus.SCHEDULED)]
    assert h2h(["T001", "T002"], matches) == (
        [("T001", ALPHABETICAL), ("T002", ALPHABETICAL)], False, [])


# Ismail-4 AC3-4 | Equivalence partitioning (E7)
# Input: Barton won the first game; the return game is in each "not played
# yet" status | Expected: Barton first, mini-table provisional
@pytest.mark.parametrize("status", [
    MatchStatus.SCHEDULED, MatchStatus.IN_PROGRESS, MatchStatus.POSTPONED,
    MatchStatus.ABANDONED])
def test_unplayed_match_ignored_and_provisional(status):
    matches = [game("T001", "T002", 0, 1), game("T002", "T001", 0, 4, status)]
    assert h2h(["T001", "T002"], matches) == (
        [("T002", POINTS), ("T001", POINTS)], True, [])


# Ismail-4 AC3 | Equivalence partitioning (E8)
# Input: Barton won the first game; the return game is CANCELLED or EXPUNGED
# Expected: Barton first, final (the game will never be played)
@pytest.mark.parametrize("status", [MatchStatus.CANCELLED,
                                    MatchStatus.EXPUNGED])
def test_dropped_match_ignored_not_provisional(status):
    matches = [game("T001", "T002", 0, 1), game("T002", "T001", 0, 4, status)]
    assert h2h(["T001", "T002"], matches) == (
        [("T002", POINTS), ("T001", POINTS)], False, [])


# Ismail-4 AC11 | Equivalence partitioning (E10)
# Input: 1-1 draw, then Ashford awarded the return game 0-3 by forfeit
# Expected: Ashford first on points
def test_forfeit_counts_awarded_score():
    matches = [game("T001", "T002", 1, 1),
               game("T002", "T001", 0, 3, result_type=ResultType.FORFEIT)]
    assert h2h(["T001", "T002"], matches) == (
        [("T001", POINTS), ("T002", POINTS)], False, [])


# Ismail-4 AC5, AC11 | Equivalence partitioning (E11)
# Input: 0-0 draw, then both teams forfeited the return game; a loss is worth
# 1 point | Expected: no points for either side, so still level: alphabetical
def test_both_teams_forfeit_scores_nothing():
    matches = [game("T002", "T001", 0, 0),
               game("T001", "T002", 0, 0,
                    result_type=ResultType.BOTH_FORFEIT)]
    assert h2h(["T002", "T001"], matches, points=(3, 1, 1)) == (
        [("T001", ALPHABETICAL), ("T002", ALPHABETICAL)], False, [])


# Ismail-4 AC5 | Equivalence partitioning (E12, loss points above 0)
# Input: points 2/1/1; Barton beat Ashford once, at Ashford's ground and then
# at Barton's; Corby played nobody
# Expected: Barton, then Ashford above Corby on points (its 1 loss point
# against Corby's 0), all placed by points
@pytest.mark.parametrize("match", [game("T001", "T002", 0, 1),
                                   game("T002", "T001", 1, 0)])
def test_loss_points_count(match):
    assert h2h(["T003", "T002", "T001"], [match], points=(2, 1, 1)) == (
        [("T002", POINTS), ("T001", POINTS), ("T003", POINTS)], False, [])
