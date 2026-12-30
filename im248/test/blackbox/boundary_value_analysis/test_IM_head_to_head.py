# Technique: Boundary value analysis
# Tool(s): pytest, coverage.py
# Owner: Ismail Mahomed
# Function under test: build_h2h_table (Ismail-4)
#
# Boundaries:
#   number of teams    1, 2, 3 (the minimum is 2)
#   points gap         -1, 0, +1 between two teams
#   away goals gap     -1, 0, +1 when level on points
#   number of matches  0 and 1 in the group

import pytest

from league.constants import MatchStatus, ResultType
from league.models import Match, Result
from league.results.IM_head_to_head import (
    ALPHABETICAL,
    AWAY_GOALS,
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


# Ismail-4 AC1 | Boundary value analysis
# Input: 1 team (just below the minimum) | Expected: rejected
def test_one_team_rejected():
    order, provisional, errors = h2h(["T001"], [])
    assert order == [] and len(errors) == 1


# Ismail-4 AC1, AC8 | Boundary value analysis
# Input: 2 and 3 teams (on and just above the minimum), no matches at all
# Expected: accepted; nothing splits them, so alphabetical
@pytest.mark.parametrize("team_ids", [["T002", "T001"],
                                      ["T003", "T001", "T002"]])
def test_minimum_teams_accepted(team_ids):
    order, provisional, errors = h2h(team_ids, [])
    assert errors == []
    assert order == [(t, ALPHABETICAL) for t in sorted(team_ids)]


# Ismail-4 AC5 | Boundary value analysis
# Input: points 2/1/1 (a win is worth one point more than a loss or a draw),
# one game that Ashford loses, draws or wins
# Expected: points gap -1, 0, +1; the order changes over exactly at 0
@pytest.mark.parametrize("score, expected", [
    ((0, 1), [("T002", POINTS), ("T001", POINTS)]),
    ((0, 0), [("T001", ALPHABETICAL), ("T002", ALPHABETICAL)]),
    ((1, 0), [("T001", POINTS), ("T002", POINTS)]),
])
def test_points_gap(score, expected):
    order, _, _ = h2h(["T001", "T002"], [game("T001", "T002", *score)],
                      points=(2, 1, 1))
    assert order == expected


# Ismail-4 AC6 | Boundary value analysis
# Input: level on points; Ashford's away goals 1 below, level with and 1 above
# Barton's | Expected: Barton first, alphabetical, Ashford first
@pytest.mark.parametrize("ashford_away, expected", [
    (1, [("T002", AWAY_GOALS), ("T001", AWAY_GOALS)]),
    (2, [("T001", ALPHABETICAL), ("T002", ALPHABETICAL)]),
    (3, [("T001", AWAY_GOALS), ("T002", AWAY_GOALS)]),
])
def test_away_goals_gap(ashford_away, expected):
    matches = [game("T001", "T002", 2, 2),
               game("T002", "T001", ashford_away, ashford_away)]
    order, _, _ = h2h(["T001", "T002"], matches)
    assert order == expected


# Ismail-4 AC4 | Boundary value analysis
# Input: no match in the group, then exactly one unplayed match
# Expected: final with none, provisional with one
@pytest.mark.parametrize("matches, provisional", [
    ([], False),
    ([game("T001", "T002", 0, 0, MatchStatus.SCHEDULED)], True),
])
def test_provisional_boundary(matches, provisional):
    assert h2h(["T001", "T002"], matches)[1] is provisional
