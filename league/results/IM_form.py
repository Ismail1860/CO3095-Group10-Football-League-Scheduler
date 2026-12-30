"""Ismail-7: Show a team's form and streaks (owner: Ismail Mahomed).

Summarise a team's recent results and its current winning, unbeaten and winless
streaks.
"""

from datetime import date
from typing import List, Optional, Tuple

from league.constants import (
    FORM_LENGTH_DEFAULT,
    FORM_LENGTH_MAX,
    FORM_LENGTH_MIN,
    IN_FORM_PPG,
    POOR_FORM_PPG,
    FormFlag,
    MatchStatus,
    ResultType,
    VenueFilter,
)
from league.models import Match, FormSummary, Result


def get_form(
    team_id: str,
    team_ids: List[str],
    matches: List[Match],
    win_pts: int,
    draw_pts: int,
    length: int = FORM_LENGTH_DEFAULT,
    venue: str = VenueFilter.ALL_VENUES,
) -> Tuple[Optional[FormSummary], List[str]]:
    """Ismail-7: Show a team's form and streaks.

    User story:
        As a supporter, I want to see a team's last few results and its current
        winning, unbeaten or winless run, so that I can tell how they're
        playing at the moment.

    Acceptance criteria:
        1) Reject an unknown team.
        2) Reject a form length outside 1-10 (default 5).
        3) If no matches are played, return 'no form'.
        4) If fewer matches than the form length, use all played matches and
           flag it.
        5) Map each result to W, D or L from this team's point of view.
        6) A forfeit win counts as W, a forfeit loss as L.
        7) Track the current winning streak.
        8) Track the current unbeaten streak (wins and draws).
        9) Track the current winless streak.
        10) Filter by home only, away only or all.
        11) Flag 'in form' if 2.0 or more points per game over the window,
            'poor form' if under 1.0.

    Args:
        team_id: team to summarise.
        team_ids: known team IDs (AC1).
        matches: all matches.
        win_pts: points for a win (AC11 points per game).
        draw_pts: points for a draw (AC11).
        length: number of recent matches (1-10).
        venue: 'home', 'away' or 'all'.

    Returns:
        (FormSummary, []) on success; (None, errors) on rejection.
        Matches are taken oldest first (see match_order). The streaks count
        back from the latest match over every match that passes the venue
        filter, not only the form window.
    """
    errors = []
    if team_id not in team_ids:  # AC1
        errors.append("Unknown team: %s." % team_id)
    if length < FORM_LENGTH_MIN or length > FORM_LENGTH_MAX:  # AC2
        errors.append("The form length must be between %d and %d."
                      % (FORM_LENGTH_MIN, FORM_LENGTH_MAX))
    if venue not in VenueFilter.FORM_FILTERS:  # AC10
        errors.append("The venue must be home, away or all.")
    if errors:
        return None, errors

    letters = []
    for match in sorted(matches, key=match_order):
        if match.result is None or match.status != MatchStatus.PLAYED:
            continue
        is_home = match.home_team_id == team_id
        if not is_home and match.away_team_id != team_id:
            continue
        # AC10: skip away matches for "home" and home matches for "away".
        if venue == (VenueFilter.AWAY if is_home else VenueFilter.HOME):
            continue
        letters.append(result_letter(match.result, is_home))  # AC5-6

    if not letters:  # AC3
        return FormSummary([], True, 0, 0, 0, FormFlag.NO_FORM), []

    window = letters[-length:]  # AC4: all played matches if there are fewer
    points = window.count("W") * win_pts + window.count("D") * draw_pts
    per_game = points / len(window)
    if per_game >= IN_FORM_PPG:  # AC11
        flag = FormFlag.IN_FORM
    elif per_game < POOR_FORM_PPG:  # AC11
        flag = FormFlag.POOR_FORM
    else:
        flag = FormFlag.NORMAL
    return FormSummary(
        results=window,
        short_window=len(letters) < length,  # AC4
        win_streak=current_run(letters, "W"),  # AC7
        unbeaten_streak=current_run(letters, "WD"),  # AC8
        winless_streak=current_run(letters, "DL"),  # AC9
        form_flag=flag,
    ), []


def match_order(match: Match) -> Tuple[date, int]:
    """match_order (Ismail-7 helper, also used by Ismail-8).

    Helper, not a user story function (exempt from the complexity rule).

    Args:
        match: any match.

    Returns:
        A sort key: date, then round. A match with no date counts as the
        oldest.
    """
    return (match.match_date or date.min, match.round_no)


def result_letter(result: Result, is_home: bool) -> str:
    """result_letter (Ismail-7 helper, also used by Ismail-8).

    Helper, not a user story function (exempt from the complexity rule).
    A forfeit holds the awarded score in its goals (Ismail-2 AC5), so a
    forfeit win is a W and a forfeit loss an L (AC6). When both teams
    forfeit, both lose (Ismail-2 AC6).

    Args:
        result: a played match's result.
        is_home: the team is the home team.

    Returns:
        "W", "D" or "L" from that team's point of view (AC5).
    """
    if result.result_type == ResultType.BOTH_FORFEIT:
        return "L"
    scored, conceded = result.home_goals, result.away_goals
    if not is_home:
        scored, conceded = conceded, scored
    if scored > conceded:
        return "W"
    if scored < conceded:
        return "L"
    return "D"


def current_run(letters: List[str], allowed: str) -> int:
    """current_run (Ismail-7 helper).

    Helper, not a user story function (exempt from the complexity rule).

    Args:
        letters: "W", "D" and "L", oldest first.
        allowed: letters that keep the run going, e.g. "WD" for unbeaten.

    Returns:
        How many of the latest letters in a row are in allowed.
    """
    run = 0
    for letter in reversed(letters):
        if letter not in allowed:
            break
        run += 1
    return run
