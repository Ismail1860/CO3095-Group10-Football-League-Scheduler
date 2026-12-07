# Technique: Equivalence partitioning
# Tool(s): pytest, coverage.py
# Owner: Ismail Mahomed
# Functions under test: update_team_records and its helper rebuild_table (Ismail-2)
#
# Partitions for update_team_records:
#   rows      E1 both in the league (valid)  E2 home missing  E3 away missing (invalid)
#   result    E4 home win  E5 away win  E6 draw  E7 forfeit  E8 both teams forfeit
#   expunged  E9 neither team  E10 home team  E11 away team
#   previous  E12 none  E13 a result being overridden
# Partitions for rebuild_table:
#   match     R1 PLAYED  R2 not PLAYED  R3 PLAYED with a team not in the league
#   deduction R4 ACTIVE  R5 SUSPENDED or REVERSED  R6 team not in the league
#   team      R7 active or suspended  R8 withdrawn  R9 expunged

from league.constants import DeductionStatus, MatchStatus, ResultType, TeamStatus
from league.models import Match, PointsDeduction, Result, TableRow, Team
from league.results.IM_update_records import rebuild_table, update_team_records


def home_row(**values):
    return TableRow("T001", "Ashford", **values)


def away_row(**values):
    return TableRow("T002", "Barton", **values)


# Ismail-2 AC2, AC9-10 | Equivalence partitioning (E1, E4, E9, E12)
# Input: blank rows, home win 3-1, points 3/1/0
# Expected: home 3 points and a home win, away 0 points and an away loss
def test_home_win():
    home, away = home_row(), away_row()
    assert update_team_records(home, away, Result("M001", 3, 1), 3, 1, 0) == []
    assert home == home_row(played=1, won=1, goals_for=3, goals_against=1,
                            goal_difference=2, points=3, home_won=1)
    assert away == away_row(played=1, lost=1, goals_for=1, goals_against=3,
                            goal_difference=-2, points=0, away_lost=1)


# Ismail-2 AC3, AC9-10 | Equivalence partitioning (E5)
# Input: blank rows, away win 0-2 | Expected: away 3 points, home 0 points
def test_away_win():
    home, away = home_row(), away_row()
    assert update_team_records(home, away, Result("M001", 0, 2), 3, 1, 0) == []
    assert home == home_row(played=1, lost=1, goals_for=0, goals_against=2,
                            goal_difference=-2, points=0, home_lost=1)
    assert away == away_row(played=1, won=1, goals_for=2, goals_against=0,
                            goal_difference=2, points=3, away_won=1)


# Ismail-2 AC4, AC9-10 | Equivalence partitioning (E6)
# Input: blank rows, draw 2-2 | Expected: 1 point each
def test_draw():
    home, away = home_row(), away_row()
    assert update_team_records(home, away, Result("M001", 2, 2), 3, 1, 0) == []
    assert home == home_row(played=1, drawn=1, goals_for=2, goals_against=2,
                            points=1, home_drawn=1)
    assert away == away_row(played=1, drawn=1, goals_for=2, goals_against=2,
                            points=1, away_drawn=1)


# Ismail-2 AC5 | Equivalence partitioning (E7)
# Input: away team wins by forfeit, awarded 0-3, points 4/2/1
# Expected: away gets the awarded goals and 4 points, home gets the loss point
def test_forfeit():
    home, away = home_row(), away_row()
    result = Result("M001", 0, 3, ResultType.FORFEIT)
    assert update_team_records(home, away, result, 4, 2, 1) == []
    assert home == home_row(played=1, lost=1, goals_against=3,
                            goal_difference=-3, points=1, home_lost=1)
    assert away == away_row(played=1, won=1, goals_for=3, goal_difference=3,
                            points=4, away_won=1)


# Ismail-2 AC6 | Equivalence partitioning (E8)
# Input: both teams forfeit, points 4/2/1
# Expected: a loss each and 0 points (not the draw or the loss points)
def test_both_teams_forfeit():
    home, away = home_row(), away_row()
    result = Result("M001", 0, 0, ResultType.BOTH_FORFEIT)
    assert update_team_records(home, away, result, 4, 2, 1) == []
    assert home == home_row(played=1, lost=1, points=0, home_lost=1)
    assert away == away_row(played=1, lost=1, points=0, away_lost=1)


# Ismail-2 AC1 | Equivalence partitioning (E2)
# Input: home row None | Expected: one error, away row unchanged
def test_home_team_not_in_league():
    away = away_row()
    errors = update_team_records(None, away, Result("M001", 3, 1), 3, 1, 0)
    assert len(errors) == 1
    assert "home" in errors[0].lower()
    assert away == away_row()


# Ismail-2 AC1 | Equivalence partitioning (E3)
# Input: away row None | Expected: one error, home row unchanged
def test_away_team_not_in_league():
    home = home_row()
    errors = update_team_records(home, None, Result("M001", 3, 1), 3, 1, 0)
    assert len(errors) == 1
    assert "away" in errors[0].lower()
    assert home == home_row()


# Ismail-2 AC7 | Equivalence partitioning (E10)
# Input: home team expunged, home win 3-1
# Expected: no error, neither row changes
def test_expunged_home_team_is_ignored():
    home, away = home_row(expunged=True), away_row()
    assert update_team_records(home, away, Result("M001", 3, 1), 3, 1, 0) == []
    assert home == home_row(expunged=True)
    assert away == away_row()


# Ismail-2 AC7 | Equivalence partitioning (E11)
# Input: away team expunged, home win 3-1
# Expected: no error, neither row changes
def test_expunged_away_team_is_ignored():
    home, away = home_row(), away_row(expunged=True)
    assert update_team_records(home, away, Result("M001", 3, 1), 3, 1, 0) == []
    assert home == home_row()
    assert away == away_row(expunged=True)


# Ismail-2 AC8 | Equivalence partitioning (E13)
# Input: rows holding a 2-0 home win, overridden by a 1-1 draw
# Expected: the win is removed and only the draw counts
def test_override_home_win_to_draw():
    home = home_row(played=1, won=1, goals_for=2, goal_difference=2, points=3,
                    home_won=1)
    away = away_row(played=1, lost=1, goals_against=2, goal_difference=-2,
                    away_lost=1)
    errors = update_team_records(home, away, Result("M001", 1, 1), 3, 1, 0,
                                 Result("M001", 2, 0))
    assert errors == []
    assert home == home_row(played=1, drawn=1, goals_for=1, goals_against=1,
                            points=1, home_drawn=1)
    assert away == away_row(played=1, drawn=1, goals_for=1, goals_against=1,
                            points=1, away_drawn=1)


TEAMS = [Team("T001", "Ashford", "ASH"), Team("T002", "Barton", "BAR")]


def scored_match(match_id, home_id, away_id, home_goals, away_goals,
                 status=MatchStatus.PLAYED):
    return Match(match_id, 1, home_id, away_id, status=status,
                 result=Result(match_id, home_goals, away_goals))


# Ismail-2 rebuild_table | Equivalence partitioning (R1, R7)
# Input: two teams who each won their home game, 2-0 and 1-0
# Expected: rows in team order with both matches counted
def test_rebuild_counts_played_matches():
    table = rebuild_table(TEAMS, [scored_match("M001", "T001", "T002", 2, 0),
                                  scored_match("M002", "T002", "T001", 1, 0)],
                          [], 3, 1, 0)
    assert table == [
        home_row(played=2, won=1, lost=1, goals_for=2, goals_against=1,
                 goal_difference=1, points=3, home_won=1, away_lost=1),
        away_row(played=2, won=1, lost=1, goals_for=1, goals_against=2,
                 goal_difference=-1, points=3, home_won=1, away_lost=1),
    ]


# Ismail-2 rebuild_table | Equivalence partitioning (R2)
# Input: an expunged match that still holds a score, and a scheduled match
# Expected: neither is counted
def test_rebuild_ignores_matches_not_played():
    matches = [scored_match("M001", "T001", "T002", 2, 0, MatchStatus.EXPUNGED),
               Match("M002", 2, "T002", "T001")]
    assert rebuild_table(TEAMS, matches, [], 3, 1, 0) == [home_row(), away_row()]


# Ismail-2 rebuild_table | Equivalence partitioning (R3)
# Input: a played match against T999, who is not in the league
# Expected: the match is skipped
def test_rebuild_skips_unknown_team():
    matches = [scored_match("M001", "T001", "T999", 2, 0)]
    assert rebuild_table(TEAMS, matches, [], 3, 1, 0) == [home_row(), away_row()]


# Ismail-2 rebuild_table | Equivalence partitioning (R4, R5, R6)
# Input: T001 has ACTIVE 4 and 2, T002 has SUSPENDED 5 and REVERSED 6, and
# there is an ACTIVE 7 for a team not in the league
# Expected: only the ACTIVE 4 and 2 are taken off (T001 ends on -6)
def test_rebuild_applies_active_deductions_only():
    deductions = [
        PointsDeduction("D001", "T001", 4, "Late accounts"),
        PointsDeduction("D002", "T001", 2, "Ineligible player"),
        PointsDeduction("D003", "T002", 5, "Crowd", DeductionStatus.SUSPENDED),
        PointsDeduction("D004", "T002", 6, "Crowd", DeductionStatus.REVERSED),
        PointsDeduction("D005", "T999", 7, "Crowd"),
    ]
    assert rebuild_table(TEAMS, [], deductions, 3, 1, 0) == [
        home_row(points=-6, points_deducted=6), away_row()]


# Ismail-2 AC7, rebuild_table | Equivalence partitioning (R7, R8, R9)
# Input: T001 withdrawn, T002 withdrawn and expunged, T003 suspended, one
# played match between T001 and T002
# Expected: flags copied to the rows and the expunged team's match ignored
def test_rebuild_copies_withdrawn_and_expunged():
    teams = [
        Team("T001", "Ashford", "ASH", status=TeamStatus.WITHDRAWN),
        Team("T002", "Barton", "BAR", status=TeamStatus.WITHDRAWN,
             expunged=True),
        Team("T003", "Corby", "COR", status=TeamStatus.SUSPENDED),
    ]
    matches = [scored_match("M001", "T001", "T002", 2, 0)]
    assert rebuild_table(teams, matches, [], 3, 1, 0) == [
        home_row(withdrawn=True), away_row(withdrawn=True, expunged=True),
        TableRow("T003", "Corby")]
