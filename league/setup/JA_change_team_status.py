from datetime import date
from typing import List, Optional, Tuple

from league.constants import TeamStatus
from league.models import League, Team, LogEntry


def change_team_status(
    league: League,
    team: Optional[Team],
    new_status: str,
    reason: Optional[str],
    end_date: Optional[date],
    today: date,
    confirmed: bool = False,
    override: bool = False,
) -> Tuple[List[str], List[str]]:
    errors = []
    affected = []

    if team is None:
        errors.append("team not found")
        return (affected, errors)

    old_status = team.status

    if new_status not in TeamStatus.ALL:
        errors.append("unknown status: " + str(new_status))

    if old_status == TeamStatus.WITHDRAWN:
        errors.append("a withdrawn team cannot change status")
    elif new_status == old_status:
        errors.append("team already has this status")

    if len(errors) > 0:
        return (affected, errors)

    if old_status == TeamStatus.ACTIVE and new_status == TeamStatus.SUSPENDED:
        if reason is None or reason.strip() == "":
            errors.append("a reason is needed to suspend a team")
        if end_date is None or end_date <= today:
            errors.append("suspension end date must be after today")
    elif old_status == TeamStatus.SUSPENDED and new_status == TeamStatus.ACTIVE:
        if team.suspension_end is not None and today < team.suspension_end:
            if not override:
                errors.append("suspension has not ended yet")
    elif new_status == TeamStatus.WITHDRAWN:
        if not confirmed:
            errors.append("withdrawal must be confirmed by an administrator")

    if len(errors) > 0:
        return (affected, errors)

    for match in league.matches:
        if match.home_team_id == team.team_id or match.away_team_id == team.team_id:
            if match.match_date is not None and match.match_date > today:
                affected.append(match.match_id)

    if new_status == TeamStatus.WITHDRAWN and league.season_start is not None and today < league.season_start:
        league.teams.remove(team)
    else:
        team.status = new_status
        if new_status == TeamStatus.SUSPENDED:
            team.suspension_end = end_date
        elif new_status == TeamStatus.ACTIVE:
            team.suspension_end = None

    message = old_status + " to " + new_status
    if reason is not None:
        message = message + ": " + reason
    league.log.append(LogEntry(today, "Jose-5", team.team_id, message))
    return (affected, errors)