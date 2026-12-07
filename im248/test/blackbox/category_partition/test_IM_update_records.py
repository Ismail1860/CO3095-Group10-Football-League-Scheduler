# Technique: Category partition
# Tool(s): pytest, coverage.py
# Owner: Ismail Mahomed
# Functions under test: update_team_records and its helper rebuild_table (Ismail-2)
#
# Categories and choices for update_team_records:
#   Rows       both exist | both None [error]
#   Expunged   neither | home | away | both [single]
#   Previous   none | home win | away win | draw | forfeit | both forfeit
#   New result home win | away win | draw | forfeit | both forfeit
# Every previous result is combined with every new result (6 x 5 = 30 frames).
#
# Categories for rebuild_table:
#   Match status every status | Deduction status every status

import itertools

import pytest

from league.constants import DeductionStatus, MatchStatus, ResultType
from league.models import Match, PointsDeduction, Result, TableRow, Team
from league.results.IM_update_records import rebuild_table, update_team_records

# For each choice: the result, then the (won, drawn, lost, points, goals for,
# goals against) it is worth to the home and away team with points 4/2/1.
CHOICES = {
    "home win": (Result("M001", 3, 1), (1, 0, 0, 4, 3, 1), (0, 0, 1, 1, 1, 3)),
    "away win": (Result("M001", 0, 2), (0, 0, 1, 1, 0, 2), (1, 0, 0, 4, 2, 0)),
    "draw": (Result("M001", 2, 2), (0, 1, 0, 2, 2, 2), (0, 1, 0, 2, 2, 2)),
    "forfeit": (Result("M001", 3, 0, ResultType.FORFEIT),
                (1, 0, 0, 4, 3, 0), (0, 0, 1, 1, 0, 3)),
    "both forfeit": (Result("M001", 0, 0, ResultType.BOTH_FORFEIT),
                     (0, 0, 1, 0, 0, 0), (0, 0, 1, 0, 0, 0)),
}


def new_rows(**values):
    return (TableRow("T001", "Ashford", **values),
            TableRow("T002", "Barton", **values))


def totals(row):
    return (row.won, row.drawn, row.lost, row.points, row.goals_for,
            row.goals_against)


# Ismail-2 AC2-6, AC8-10 | Category partition (30 frames)
# Input: previous result (or none) x new result, points 4/2/1
# Expected: only the new result counts, whatever was there before
@pytest.mark.parametrize("previous, new", itertools.product(
    [None] + list(CHOICES), CHOICES))
def test_previous_and_new_result_frames(previous, new):
    home, away = new_rows()
    old_result = None
    if previous is not None:
        old_result = CHOICES[previous][0]
        assert update_team_records(home, away, old_result, 4, 2, 1) == []
    result, home_expected, away_expected = CHOICES[new]
    assert update_team_records(home, away, result, 4, 2, 1, old_result) == []
    assert (home.played, away.played) == (1, 1)
    assert totals(home) == home_expected
    assert totals(away) == away_expected
    assert home.goal_difference == home_expected[4] - home_expected[5]
    assert away.goal_difference == away_expected[4] - away_expected[5]
    # Home matches only count in the home split, away matches in the away split
    assert (home.home_won, home.home_drawn, home.home_lost) == home_expected[:3]
    assert (home.away_won, home.away_drawn, home.away_lost) == (0, 0, 0)
    assert (away.away_won, away.away_drawn, away.away_lost) == away_expected[:3]
    assert (away.home_won, away.home_drawn, away.home_lost) == (0, 0, 0)


# Ismail-2 AC1 | Category partition (error frame)
# Input: both rows None | Expected: two errors, one for each team
def test_both_teams_missing_frame():
    errors = update_team_records(None, None, Result("M001", 1, 0), 3, 1, 0)
    assert len(errors) == 2


# Ismail-2 AC7 | Category partition (expunged frames)
# Input: home, away or both expunged, with a previous result being overridden
# Expected: no error and nothing is reversed or added
@pytest.mark.parametrize("home_out, away_out", [
    (True, False), (False, True), (True, True)])
def test_expunged_frames_with_override(home_out, away_out):
    home, away = new_rows(played=5, points=7)
    home.expunged, away.expunged = home_out, away_out
    errors = update_team_records(home, away, Result("M001", 1, 0), 3, 1, 0,
                                 Result("M001", 0, 1))
    assert errors == []
    assert (home.played, home.points, home.won, home.lost) == (5, 7, 0, 0)
    assert (away.played, away.points, away.won, away.lost) == (5, 7, 0, 0)


# Ismail-2 rebuild_table | Category partition (match status frames)
# Input: a 1-0 match in each possible status
# Expected: counted only when PLAYED
@pytest.mark.parametrize("status", MatchStatus.ALL)
def test_rebuild_match_status_frames(status):
    teams = [Team("T001", "Ashford", "ASH"), Team("T002", "Barton", "BAR")]
    match = Match("M001", 1, "T001", "T002", status=status,
                  result=Result("M001", 1, 0))
    table = rebuild_table(teams, [match], [], 3, 1, 0)
    assert table[0].points == (3 if status == "PLAYED" else 0)


# Ismail-2 rebuild_table | Category partition (deduction status frames)
# Input: a 4-point deduction in each possible status
# Expected: taken off only when ACTIVE
@pytest.mark.parametrize("status, points", [
    (DeductionStatus.ACTIVE, -4),
    (DeductionStatus.SUSPENDED, 0),
    (DeductionStatus.REVERSED, 0),
])
def test_rebuild_deduction_status_frames(status, points):
    deduction = PointsDeduction("D001", "T001", 4, "Late accounts", status)
    table = rebuild_table([Team("T001", "Ashford", "ASH")], [], [deduction],
                          3, 1, 0)
    assert table[0].points == points
