from typing import List, Optional, Tuple

from league.models import League, Team, Stadium


def register_team(
    league: Optional[League],
    name: str,
    short_code: str,
    stadium_name: str,
    capacity: int,
) -> Tuple[Optional[Team], List[str], List[str]]:
    errors = []
    warnings = []
    letters = 3

    if league is None:
        return (None, ["league does not exist"], [])

    if len(league.matches) > 0:
        errors.append("fixtures already exist")
    if len(league.teams) >= league.team_count:
        errors.append("league is full")

    team_ids = []
    for team in league.teams:
        team_ids.append(team.team_id)
        if team.name.lower() == name.lower():
            errors.append("there are duplicate names")
        if team.short_code.upper() == short_code.upper():
            errors.append("short_code already exists")

    if len(short_code) != letters or not short_code.isalpha():
        errors.append("there are more than 3 letters")
    if stadium_name.strip() == "":
        errors.append("stadium name is empty")
    if capacity < league.min_capacity:
        errors.append("capacity exceeds league minimum")

    if len(errors) > 0:
        return (None, errors, [])

    stadium = None
    stadium_ids = []
    for ground in league.stadiums:
        stadium_ids.append(ground.stadium_id)
        if ground.name == stadium_name:
            stadium = ground

    if stadium is None:
        number = len(league.stadiums) + 1
        while "S" + str(number).zfill(3) in stadium_ids:
            number = number + 1
        stadium = Stadium("S" + str(number).zfill(3), stadium_name, capacity)
        league.stadiums.append(stadium)
    elif len(stadium.tenant_ids) > 0:
        warnings.append("stadium already used by another team")

    number = len(league.teams) + 1
    while "T" + str(number).zfill(3) in team_ids:
        number = number + 1
    new_team = Team("T" + str(number).zfill(3), name, short_code.upper())
    new_team.stadium_id = stadium.stadium_id
    stadium.tenant_ids.append(new_team.team_id)
    league.teams.append(new_team)
    return (new_team, [], warnings)
