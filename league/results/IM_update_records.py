"""Ismail-2: Update team records after a result (owner: Ismail Mahomed).

Update both teams' table rows from one result, including forfeits and
overrides.
"""

from typing import List, Optional

from league.constants import (
    DeductionStatus,
    MatchStatus,
    ResultType,
    TeamStatus,
)
from league.models import Team, Match, Result, PointsDeduction, TableRow


def update_team_records(
    home_row: Optional[TableRow],
    away_row: Optional[TableRow],
    result: Result,
    win_pts: int,
    draw_pts: int,
    loss_pts: int,
    previous_result: Optional[Result] = None,
) -> List[str]:
    """Ismail-2: Update team records after a result.

    User story:
        As the fixture secretary, I want each team's played, won, drawn, lost,
        goals and points updated when a result goes in (forfeits included), so
        that the table always matches the results.

    Acceptance criteria:
        1) Reject if the result's teams are not in the league.
        2) Home win: home gets win points, away gets loss points.
        3) Away win: away gets win points, home gets loss points.
        4) Draw: both get draw points.
        5) Forfeit: winner gets the forfeit score and win points, loser gets
           loss points.
        6) Both teams forfeit: both get 0 points and a loss.
        7) Result of an expunged team: ignore it.
        8) Override of a previous result: reverse the old result first.
        9) Update goals for, goals against and goal difference.
        10) Update the home/away split counters.

    Args:
        home_row: home team's row, or None if not in the league.
        away_row: away team's row, or None if not in the league.
        result: the result to apply.
        win_pts: points for a win.
        draw_pts: points for a draw.
        loss_pts: points for a loss.
        previous_result: result being overridden (AC8).

    Returns:
        [] when both rows are updated; otherwise the errors.
    """
    errors = []
    if home_row is None:  # AC1
        errors.append("The home team is not in the league.")
    if away_row is None:  # AC1
        errors.append("The away team is not in the league.")
    if errors:
        return errors
    if home_row.expunged or away_row.expunged:  # AC7
        return []

    # Each step is a result and whether to add it (1) or take it away (-1).
    steps = [(result, 1)]
    if previous_result is not None:  # AC8
        steps.insert(0, (previous_result, -1))

    for score, sign in steps:
        # AC10: each outcome also updates its home or away split counter.
        if score.result_type == ResultType.BOTH_FORFEIT:  # AC6: no points
            home_row.lost += sign
            home_row.home_lost += sign
            away_row.lost += sign
            away_row.away_lost += sign
        elif score.home_goals > score.away_goals:  # AC2, AC5
            home_row.won += sign
            home_row.home_won += sign
            home_row.points += sign * win_pts
            away_row.lost += sign
            away_row.away_lost += sign
            away_row.points += sign * loss_pts
        elif score.home_goals < score.away_goals:  # AC3, AC5
            home_row.lost += sign
            home_row.home_lost += sign
            home_row.points += sign * loss_pts
            away_row.won += sign
            away_row.away_won += sign
            away_row.points += sign * win_pts
        else:  # AC4
            home_row.drawn += sign
            home_row.home_drawn += sign
            home_row.points += sign * draw_pts
            away_row.drawn += sign
            away_row.away_drawn += sign
            away_row.points += sign * draw_pts

        # AC9. A forfeit already holds the awarded score in its goals (AC5).
        margin = score.home_goals - score.away_goals
        home_row.played += sign
        home_row.goals_for += sign * score.home_goals
        home_row.goals_against += sign * score.away_goals
        home_row.goal_difference += sign * margin
        away_row.played += sign
        away_row.goals_for += sign * score.away_goals
        away_row.goals_against += sign * score.home_goals
        away_row.goal_difference -= sign * margin
    return []


def rebuild_table(
    teams: List[Team],
    matches: List[Match],
    deductions: List[PointsDeduction],
    win_pts: int,
    draw_pts: int,
    loss_pts: int,
) -> List[TableRow]:
    """rebuild_table (Ismail-2 helper).

    Helper, not a user story function (exempt from the complexity rule).
    Rebuilds the table after a deduction, withdrawal, expunge or override
    (OQ-11). Owner: Ismail.

    Args:
        teams: all teams.
        matches: all matches.
        deductions: all deductions.
        win_pts: points for a win.
        draw_pts: points for a draw.
        loss_pts: points for a loss.

    Returns:
        A fresh table built from every PLAYED match, with active deductions
        applied.
    """
    rows = {}
    for team in teams:
        rows[team.team_id] = TableRow(
            team.team_id, team.name,
            withdrawn=team.status == TeamStatus.WITHDRAWN,
            expunged=team.expunged)
    for match in matches:
        if match.status == MatchStatus.PLAYED:
            # A match with a team that is not in the league is rejected by
            # update_team_records, so it does not count.
            update_team_records(
                rows.get(match.home_team_id), rows.get(match.away_team_id),
                match.result, win_pts, draw_pts, loss_pts)
    for deduction in deductions:
        row = rows.get(deduction.team_id)
        if row is not None and deduction.status == DeductionStatus.ACTIVE:
            row.points -= deduction.points
            row.points_deducted += deduction.points
    return list(rows.values())
