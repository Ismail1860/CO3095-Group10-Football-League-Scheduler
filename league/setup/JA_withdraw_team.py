
from datetime import date
from typing import Dict, List, Optional, Tuple

from league.constants import MatchStatus, ResultType, TeamStatus
from league.models import League, Team, Result


def withdraw_team(
    league: League,
    team: Optional[Team],
    reason: str,
    today: date,
) -> Tuple[Dict[str, List[str]], List[str]]:

    errors = []
    summary = {"expunged": [], "awarded": [], "cancelled": []}
    team_matches = []
    played = 0
    active = 0

    if team is None:
        return (summary, ["teams does not exist"])

    if team.status == TeamStatus.WITHDRAWN:
        errors.append("teams has already been withdrawn")

    if today > league.end_date:
        errors.append("season has already finished")

    if len(errors) > 0:
        return (summary, errors)

    if today < league.start_date:
        league.teams.remove(team)
        league.fixtures = []
        return (summary, [])

    for match in league.fixtures:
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
        for match in team_matches:
            if match.status != MatchStatus.PLAYED:
                if match.home_team_id == team.team_id:
                    match.result = Result(0, league.forfeit_score, ResultType.FORFEIT)
                else:
                    match.result = Result(league.forfeit_score, 0, ResultType.FORFEIT)
                match.status = MatchStatus.PLAYED
                summary["awarded"].append(match.match_id)

    for match in team_matches:
        if match.status != MatchStatus.PLAYED and match.date > today:
            league.fixtures.remove(match)
            summary["cancelled"].append(match.match_id)

    if team.ground_share_partner is not None:
        team.ground_share_partner.ground_share_partner = None
        team.ground_share_partner = None

    for other in league.teams:
        if other != team and other.status != TeamStatus.WITHDRAWN:
            active = active + 1
    if active < 4:
        league.status = "VOID"

    team.status = TeamStatus.WITHDRAWN
    league.log.append(team.name + " withdrew on " + str(today) + ": " + reason)

    return (summary, [])