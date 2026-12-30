from datetime import date
from typing import List

from league.models import League


def edit_league_setting(
    league: League,
    setting: str,
    value: object,
    today: date,
    existing_names: List[str],
) -> List[str]:

    errors = []
    old_value = None
    settings = ["name", "team_count", "format", "points",
                "start_date", "end_date", "promotion_zone", "relegation_zone"]

    if setting not in settings:
        errors.append("unknown setting")
        return errors

    if setting == "name":
        if value.strip() == "":
            errors.append("name required")
        elif value in existing_names:
            errors.append("name in use with other league")
        else:
            old_value = league.name
            league.name = value

    elif setting == "team_count":
        if len(league.fixtures) > 0:
            errors.append("team count is locked")
        else:
            old_value = league.team_count
            league.team_count = value

    elif setting == "format":
        if len(league.fixtures) > 0:
            errors.append("format locked")
        else:
            old_value = league.fmt
            league.fmt = value

    elif setting == "points":
        if len(league.results) > 0:
            errors.append("points are locked once results exist")
        else:
            old_value = league.points
            league.points = value

    elif setting == "start_date":
        if today >= league.start_date:
            errors.append("start date is locked once the season has started")
        else:
            old_value = league.start_date
            league.start_date = value

    elif setting == "end_date":
        too_early = False
        for match in league.fixtures:
            if match.date > value:
                too_early = True
        if too_early:
            errors.append("end date cannot be before the last fixture")
        else:
            old_value = league.end_date
            league.end_date = value

    else:
        if value > league.team_count // 2:
            errors.append("zones must not be more than half the teams")
        if league.total_rounds - league.current_round <= 5:
            errors.append("zones locked in 5 rounds")
        if len(errors) == 0:
            if setting == "promotion_zone":
                old_value = league.promotion_zone
                league.promotion_zone = value
            else:
                old_value = league.relegation_zone
                league.relegation_zone = value

    if len(errors) == 0:
        league.log.append((today, setting, old_value, value))

    return errors

""