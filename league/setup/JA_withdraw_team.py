
from datetime import date
from typing import Dict, List, Optional, Tuple

from league.constants import MatchStatus, ResultType, TeamStatus
from league.models import League, LogEntry, Team, Result


def withdraw_team(league, team, reason, today):
    errors = []
    summary = {"expunged": [], "awarded": [], "cancelled": []}
    team_matches = []
    played = 0
    active = 0

    if team is None:
        return (summary, ["teams does not exist"])

    if team.status == TeamStatus.WITHDRAWN:
        errors.append("teams has already been withdrawn")

    if today > league.season_end:
        errors.append("season has already finished")

    if len(errors) > 0:
        return (summary, errors)

    if today < league.season_start:
        league.teams.remove(team)
        league.matches = []
        return (summary, [])

    for match in league.matches:
        if match.home_team_id == team.team_id or match.away_team_id == team.team_id:
            team_matches.append(match)
            if match.status == MatchStatus.PLAYED:
                played = played + 1

    if played * 2 < len(team_matches):
        team.expunged = True
        for match in team_matches:
            if match.status == MatchStatus.PLAYED:
                summary["expunged"].append(match.match_id)
    else:
        win_goals, lose_goals = league.forfeit_score
        for match in team_matches:
            if match.status != MatchStatus.PLAYED:
                if match.home_team_id == team.team_id:
                    match.result = Result(match.match_id, lose_goals, win_goals, ResultType.FORFEIT)
                else:
                    match.result = Result(match.match_id, win_goals, lose_goals, ResultType.FORFEIT)
                match.status = MatchStatus.PLAYED
                summary["awarded"].append(match.match_id)

    for match in team_matches:
        if match.status != MatchStatus.PLAYED and match.match_date > today:
            league.matches.remove(match)
            summary["cancelled"].append(match.match_id)

    if team.ground_share_partner_id is not None:
        for other in league.teams:
            if other.team_id == team.ground_share_partner_id:
                other.ground_share_partner_id = None
        team.ground_share_partner_id = None

    for other in league.teams:
        if other != team and other.status != TeamStatus.WITHDRAWN:
            active = active + 1
    if active < 4:
        league.is_void = True

    team.status = TeamStatus.WITHDRAWN
    league.log.append(LogEntry(today, "Jose-7", team.team_id, team.name + " withdrew: " + reason))

    return (summary, [])
