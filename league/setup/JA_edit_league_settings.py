from datetime import date
from typing import List

from league.constants import Setting
from league.models import League, LogEntry


def edit_league_setting(
    league: League,
    setting: str,
    value: object,
    today: date,
    existing_names: List[str],
) -> List[str]:
    errors = []
    old_value = None

    if setting not in Setting.ALL:
        errors.append("unknown setting")
        return errors

    has_results = False
    total_rounds = 0
    current_round = 0
    for match in league.matches:
        if match.round_no > total_rounds:
            total_rounds = match.round_no
        if match.result is not None:
            has_results = True
            if match.round_no > current_round:
                current_round = match.round_no

    if setting == Setting.NAME:
        if value.strip() == "":
            errors.append("name required")
        elif value in existing_names:
            errors.append("name in use with other league")
        else:
            old_value = league.name
            league.name = value
    elif setting == Setting.TEAM_COUNT:
        if len(league.matches) > 0:
            errors.append("team count is locked")
        else:
            old_value = league.team_count
            league.team_count = value
    elif setting == Setting.FORMAT:
        if len(league.matches) > 0:
            errors.append("format locked")
        else:
            old_value = league.fmt
            league.fmt = value
    elif setting == Setting.WIN_POINTS or setting == Setting.DRAW_POINTS or setting == Setting.LOSS_POINTS:
        if has_results:
            errors.append("points are locked once results exist")
        elif setting == Setting.WIN_POINTS:
            old_value = league.win_points
            league.win_points = value
        elif setting == Setting.DRAW_POINTS:
            old_value = league.draw_points
            league.draw_points = value
        else:
            old_value = league.loss_points
            league.loss_points = value
    elif setting == Setting.SEASON_START:
        if league.season_start is not None and today >= league.season_start:
            errors.append("start date is locked once the season has started")
        else:
            old_value = league.season_start
            league.season_start = value
    elif setting == Setting.SEASON_END:
        too_early = False
        for match in league.matches:
            if match.match_date is not None and match.match_date > value:
                too_early = True
        if too_early:
            errors.append("end date cannot be before the last fixture")
        else:
            old_value = league.season_end
            league.season_end = value
    else:
        if value > league.team_count // 2:
            errors.append("zones must not be more than half the teams")
        if len(league.matches) > 0 and total_rounds - current_round <= 5:
            errors.append("zones locked in 5 rounds")
        if len(errors) == 0:
            if setting == Setting.PROMOTION_PLACES:
                old_value = league.promotion_places
                league.promotion_places = value
            elif setting == Setting.PLAYOFF_PLACES:
                old_value = league.playoff_places
                league.playoff_places = value
            else:
                old_value = league.relegation_places
                league.relegation_places = value

    if len(errors) == 0:
        league.log.append(LogEntry(today, "Jose-8", league.name,
                                   setting + " changed from " + str(old_value) + " to " + str(value)))
    return errors
