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

    if len(league.fixtures) > 0:  # AC2
        errors.append("fixtures already exist")

    if len(league.teams) >= league.team_count:
        errors.append("league is full")

    for team in league.teams:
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
    for ground in league.stadiums:
        if ground.name == stadium_name:
            stadium = ground

    if stadium is None:
        stadium = Stadium(stadium_name, capacity)
        league.stadiums.append(stadium)
    else:
        for team in league.teams:
            if team.stadium == stadium:
                warnings.append("stadium already used by another team")

    new_team = Team(name, short_code.upper(), stadium)
    league.teams.append(new_team)
    return (new_team, [], warnings)
""