
from datetime import date
from typing import List, Optional, Tuple

from league.models import League


def create_league(
    name: str,
    team_count: int,
    start_date: date,
    end_date: date,
    fmt: str,
    win_pts: int,
    draw_pts: int,
    loss_pts: int,
    existing_names: List[str],
) -> Tuple[Optional[League], List[str]]:

    errors = []
    team_count_min = 4
    team_count_max = 24

    if name.strip() == "":
        errors.append("name must not be empty")
    elif name.strip() in existing_names:
        errors.append("name in use by another league")

    if team_count < team_count_min:
        errors.append("there are less teams than the minimum")
    if team_count > team_count_max:
        errors.append("there are more teams than the maximum")

    if fmt != "single" and fmt != "double":
        errors.append("fmt must be single or double")

    if end_date <= start_date:
        errors.append("start date must be before end date")
    elif fmt == "single" or fmt == "double":
        if team_count % 2 == 0:
            min_weeks = team_count - 1
        else:
            min_weeks = team_count
        if fmt == "double":
            min_weeks = min_weeks * 2
        season = (end_date - start_date).days // 7
        if season < min_weeks:
            errors.append("season is too short: needs at least " + str(min_weeks) + " weeks")

    if win_pts <= draw_pts:
        errors.append("a win must be worth more than a draw")


    if loss_pts != 0:
        if loss_pts >= draw_pts:
            errors.append("a loss must be 0 or worth less than a draw")


    if len(errors) > 0:
        return (None, errors)
    league = League(name.strip(), team_count, start_date, end_date,
                    fmt, win_pts, draw_pts, loss_pts)
    return (league, [])
