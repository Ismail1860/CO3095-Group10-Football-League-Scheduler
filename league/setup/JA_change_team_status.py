from datetime import date
from typing import List, Optional, Tuple

from league.models import League, Team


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
    message = []

    if team is None:
        errors.append("team not found")
        return (message, errors)

    old_status = team.status


    if new_status not in ["ACTIVE", "SUSPENDED", "WITHDRAWN"]:
        errors.append("unknown status")

    if old_status == "WITHDRAWN":
        errors.append("a withdrawn team cannot change status")
    elif new_status == old_status:
        errors.append("team already has this status")

    if old_status == "ACTIVE" and new_status == "SUSPENDED":
        if reason is None or reason.strip() == "":
            errors.append("a reason is needed to suspend a team")
        if end_date is None or end_date <= today:
            errors.append("suspension end date must be after today")

    if old_status == "SUSPENDED" and new_status == "ACTIVE":
        if today < team.suspension_end and not override:
            errors.append("suspension has not ended yet")

    if new_status == "WITHDRAWN" and old_status != "WITHDRAWN":
        if not confirmed:
            errors.append("withdrawal needs administrator confirmation")

    if len(errors) > 0:
        return (message, errors)


    for match in league.fixtures:
        if (match.home == team or match.away == team) and match.date > today:
            message.append(match.id)


    if new_status == "WITHDRAWN" and today < league.start_date:
        league.teams.remove(team)
    else:
        team.status = new_status
        if new_status == "SUSPENDED":
            team.suspension_end = end_date

    league.log.append((today, team.name, old_status, new_status, reason))

    return (message, errors)

""