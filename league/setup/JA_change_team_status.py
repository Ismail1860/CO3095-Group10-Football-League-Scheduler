

from datetime import date
from typing import List, Optional, Tuple

from league.models import League, Team

ACTIVE = "ACTIVE"
SUSPENDED = "SUSPENDED"
WITHDRAWN = "WITHDRAWN"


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

    if new_status not in [ACTIVE, SUSPENDED, WITHDRAWN]:
        errors.append("unknown status: " + str(new_status))

    if old_status == WITHDRAWN:
        errors.append("a withdrawn team cannot change status")
    elif new_status == old_status:
        errors.append("team already has this status")

    if len(errors) > 0:
        return (affected, errors)

    if old_status == ACTIVE and new_status == SUSPENDED:
        if reason is None or reason.strip() == "":
            errors.append("a reason is needed to suspend a team")
        if end_date is None or end_date <= today:
            errors.append("suspension end date must be after today")
    elif old_status == SUSPENDED and new_status == ACTIVE:
        if today < team.suspension_end:
            if not override:
                errors.append("suspension has not ended yet")
    elif new_status == WITHDRAWN:
        if not confirmed:
            errors.append("withdrawal must be confirmed by an administrator")

    if len(errors) > 0:
        return (affected, errors)

    for match in league.fixtures:
        if match.home == team or match.away == team:
            if match.date > today:
                affected.append(match.id)

    if new_status == WITHDRAWN and today < league.start_date:
        league.teams.remove(team)
    else:
        team.status = new_status
        if new_status == SUSPENDED:
            team.suspension_end = end_date
        elif new_status == ACTIVE:
            team.suspension_end = None

    league.log.append((today, team.name, old_status, new_status, reason))

    return (affected, errors)

""