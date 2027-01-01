from typing import List, Optional

from league.models import League, Team, Stadium


def assign_stadium(
    league: League,
    team: Optional[Team],
    stadium: Optional[Stadium],
    force: bool = False,
) -> List[str]:
    errors = []
    max_tenants = 2

    if stadium is None:
        errors.append("stadium does not exist")
    if team is None:
        errors.append("team does not exist")
    if len(errors) > 0:
        return errors

    if len(league.matches) > 0 and not force:
        errors.append("existing fixtures generated, administrator should edit this")

    if team.stadium_id == stadium.stadium_id:
        errors.append("team already uses this stadium")

    if stadium.capacity < league.min_capacity:
        errors.append("stadium capacity below minimum capacity")


    unavailable = 0
    for day in stadium.unavailable_dates:
        if league.season_start <= day and day <= league.season_end:
            unavailable = unavailable + 1
    season_days = (league.season_end - league.season_start).days + 1
    if unavailable * 4 > season_days:
        errors.append("stadium is unavailable for more than 25% of the season")


    if len(stadium.tenant_ids) > 0:
        if len(stadium.tenant_ids) >= max_tenants:
            errors.append("stadium already has 2 tenants")
        for tenant in league.teams:
            if tenant.team_id in stadium.tenant_ids and tenant.status == "WITHDRAWN":
                errors.append("cannot share with a withdrawn team")

    if len(errors) > 0:
        return errors


    if team.stadium_id is not None:
        for old in league.stadiums:
            if old.stadium_id == team.stadium_id and team.team_id in old.tenant_ids:
                old.tenant_ids.remove(team.team_id)
        if team.ground_share_partner_id is not None:
            for other in league.teams:
                if other.team_id == team.ground_share_partner_id:
                    other.ground_share_partner_id = None
            team.ground_share_partner_id = None

    if len(stadium.tenant_ids) == 1:
        for other in league.teams:
            if other.team_id == stadium.tenant_ids[0]:
                other.ground_share_partner_id = team.team_id
        team.ground_share_partner_id = stadium.tenant_ids[0]

    stadium.tenant_ids.append(team.team_id)
    team.stadium_id = stadium.stadium_id
    return errors
