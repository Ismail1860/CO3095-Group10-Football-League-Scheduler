"""Anay-7: Warn about fixture congestion (owner: Anay Makan).

Find a team's most congested rolling window of matches and warn when it exceeds
the limit.
"""

from datetime import date, timedelta
from typing import Dict, List, Optional, Tuple

from league.constants import (
    CONGESTION_FINAL_ROUNDS,
    TRAVEL_MILES,
    CheckStatus,
    MatchStatus,
)
from league.models import Match, CupRound, CheckResult

def check_congestion(
    team_id: str,
    team_ids: List[str],
    fixtures: List[Match],
    cup_rounds: List[CupRound],
    away_miles: Dict[str, float],
    window_days: int,
    limit: int,
) -> Tuple[CheckResult, Optional[date], Optional[date]]:
    """Anay-7: Warn about fixture congestion.

    User story:
        As a team manager, I want a warning when my team has too many games
        packed into a short period, so that we can ask for a rearrangement
        early.

    Acceptance criteria:
        1) Reject an unknown team.
        2) Reject a window of 0 days or less.
        3) Count matches (league + cup) inside the rolling window.
        4) OK if the count is at or under the limit.
        5) WARNING if the count is 1 over the limit.
        6) CRITICAL if the count is 2 or more over the limit.
        7) Count postponed matches only if they already have a new date.
        8) Escalate one level if the window includes 2 away games over 200
           miles (travel).
        9) Escalate one level if the window ends in the final 3 rounds.
        10) Return the worst window found and its dates.

    Args:
        team_id: team to check.
        team_ids: known team IDs (AC1).
        fixtures: all league matches.
        cup_rounds: cup rounds (AC3).
        away_miles: match ID -> travel miles for the away team (AC8).
        window_days: length of the rolling window.
        limit: maximum matches allowed in the window.

    Returns:
        (status OK, WARNING or CRITICAL with messages, worst window start,
        worst window end).
    """
    #ac1 team will need to exist
    if team_id not in team_ids:
        return (CheckResult(CheckStatus.CRITICAL, ["Team " + team_id + " does not exist."]), None, None)

    #ac2 windows 1 day long at least as a bare minimum
    if window_days <= 0:
        return (CheckResult(CheckStatus.CRITICAL, ["The window must be at least 1 day."]), None, None)


    #ac3 list of team games
    #each game dictionary with date, matchID, home or away
    games = []
    for match in fixtures:
        if match.home_team_id != team_id and match.away_team_id != team_id:
            continue
        if match.match_date is None:
            continue
        if match.status == MatchStatus.CANCELLED:
            continue
        #ac7 postponed match only counts with a new date given
        if match.status == MatchStatus.POSTPONED and len(match.date_history) == 0:
            continue
        game = {"date": match.match_date, "match_id": match.match_id, "away": False}
        if match.away_team_id == team_id:
            game["away"] = True
        games.append(game)

    for cup in cup_rounds:
        if team_id in cup.team_ids:
            games.append({"date": cup.cup_date, "match_id": None, "away": False})

    #ac9 first date of final 3 rounds
    final_round = 0
    for match in fixtures:
        if match.round_no > final_round:
            final_round = match.round_no
    final_rounds_start = None
    for match in fixtures:
        if match.round_no > final_round - CONGESTION_FINAL_ROUNDS and match.match_date is not None:
            if final_rounds_start is None or match.match_date < final_rounds_start:
                final_rounds_start = match.match_date

    #window starts on the day of the teams game with the earliest ones first
    start_dates = []
    for game in games:
        start_dates.append(game["date"])
    start_dates.sort()

    #0 is okay, 1 is warning, 2 is critical
    worst_level = -1
    worst_count = 0
    worst_start = None
    worst_end = None
    worst_messages = []

    for start in start_dates:
        end = start + timedelta(days=window_days - 1)

        #ac3 count games in window
        #ac8 count away trips over 200 miles because of the travel tiredness
        count = 0
        long_trips = 0
        for game in games:
            if game["date"] >= start and game["date"] <= end:
                count = count + 1
                if game["away"] and game["match_id"] in away_miles:
                    if away_miles[game["match_id"]] > TRAVEL_MILES:
                        long_trips = long_trips + 1

        #ac4,5,6 okay or under the limit, warning 1 over, critical 2 or more
        if count <= limit:
            level = 0
        elif count == limit + 1:
            level = 1
        else:
            level = 2
        messages = [str(count) + " matches between " + str(start) + " and " + str(end) +
                    " (limit " + str(limit) + ")."]

        #ac8 up one level up for 2 or more long trips away
        if long_trips >= 2:
            level = level + 1
            messages.append(str(long_trips) + " away trips over 200 miles.")

        #ac9 go up one if the window ends in the final 3 rounds
        if final_rounds_start is not None and end >= final_rounds_start:
            level = level + 1
            messages.append("The window ends in the final 3 rounds.")

        #critical highest level
        if level > 2:
            level = 2

        #ac10 window if it is worse than the worst so far
        if level > worst_level or (level == worst_level and count > worst_count):
            worst_level = level
            worst_count = count
            worst_start = start
            worst_end = end
            worst_messages = messages

    #ac10 worst window dates returned
    if worst_level == 2:
        return (CheckResult(CheckStatus.CRITICAL, worst_messages), worst_start, worst_end)
    if worst_level == 1:
        return (CheckResult(CheckStatus.WARNING, worst_messages), worst_start, worst_end)
    return (CheckResult(CheckStatus.OK, []), worst_start, worst_end)