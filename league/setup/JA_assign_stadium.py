"""Jose-3: Assign a stadium (including ground shares) (owner: Jose Africa).

Give a team a home stadium, handling ground shares (max two tenants) and
releasing the team's previous stadium.
"""

from typing import List, Optional

from league.models import League, Team, Stadium


def assign_stadium(
    league: League,
    team: Optional[Team],
    stadium: Optional[Stadium],
    force: bool = False,
) -> List[str]:
    """(paste your Jose-3 docstring here)"""
    errors = []
    max_tenants = 2

    if stadium is None:  # AC1
        errors.append("stadium does not exist")  # CHANGED
    if team is None:  # AC2
        errors.append("team does not exist")
    if len(errors) > 0:
        return errors

    if len(league.fixtures) > 0 and not force:  # AC11
        errors.append("existing fixtures generated, administrator should edit this")

    if team.stadium == stadium:  # AC9
        errors.append("team already uses this stadium")  # CHANGED

    if stadium.capacity < league.min_capacity:  # AC6
        errors.append("stadium capacity below minimum capacity")

    unavailable = 0
    for day in stadium.unavailable_dates:  # AC7
        if league.start_date <= day and day <= league.end_date:
            unavailable = unavailable + 1
    season_days = (league.end_date - league.start_date).days + 1
    if unavailable * 4 > season_days:
        errors.append("stadium is unavailable for more than 25% of the season")

    if len(stadium.tenants) > 0:  # AC3
        if len(stadium.tenants) >= max_tenants:  # AC4
            errors.append("stadium already has 2 tenants")
        for tenant in stadium.tenants:  # AC5
            if tenant.status == "WITHDRAWN":
                errors.append("cannot share with a withdrawn team")

    if len(errors) > 0:
        return errors

    if team.stadium is not None:  # AC10
        team.stadium.tenants.remove(team)
        if team.partner is not None:
            team.partner.partner = None
            team.partner = None

    if len(stadium.tenants) == 1:  # AC8
        other = stadium.tenants[0]
        other.partner = team
        team.partner = other

    stadium.tenants.append(team)
    team.stadium = stadium
    return errors