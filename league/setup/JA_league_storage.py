

import json
from datetime import date
from typing import List, Optional, Tuple

from league.models import League


def load_league(
    path: str,
) -> Tuple[Optional[League], List[str]]:
    errors = []
    current_version = 2

    try:
        f = open(path, "r")
        text = f.read()
        f.close()
    except FileNotFoundError:
        return (None, ["file not found"])

    if text.strip() == "":
        return (None, ["file is empty"])

    try:
        data = json.loads(text)
    except ValueError:
        return (None, ["file is not valid JSON"])

    for section in ["version", "league", "teams", "fixtures", "results"]:  # AC4
        if section not in data:
            return (None, ["missing section: " + section])

    if data["version"] > current_version:
        return (None, ["file version is too new"])

    if data["version"] < current_version:
        if "zones" not in data["league"]:
            data["league"]["zones"] = 0
        data["version"] = current_version

    team_ids = []
    for team in data["teams"]:
        if team["id"] in team_ids:
            errors.append("duplicate team id")
        team_ids.append(team["id"])

    fixture_ids = []
    for fixture in data["fixtures"]:
        if fixture["home"] not in team_ids:
            errors.append("fixture has an unknown team")
        if fixture["away"] not in team_ids:
            errors.append("fixture has an unknown team")
        fixture_ids.append(fixture["id"])

    for result in data["results"]:
        if result["fixture"] not in fixture_ids:
            errors.append("result for a missing fixture")

    if len(errors) > 0:
        return (None, errors)

    info = data["league"]
    start = info["start_date"].split("-")
    end = info["end_date"].split("-")
    league = League(info["name"], info["team_count"],
                    date(int(start[0]), int(start[1]), int(start[2])),
                    date(int(end[0]), int(end[1]), int(end[2])),
                    info["fmt"], info["win_pts"], info["draw_pts"], info["loss_pts"])
    return (league, [])


def save_league(
    league: League,
    path: str,
) -> List[str]:
    temp_path = path + ".tmp"

    try:
        f = open(temp_path, "w")
        f.write(json.dumps(league.to_dict()))
        f.close()
    except OSError:
        return ["could not save the league"]

    f = open(temp_path, "r")
    text = f.read()
    f.close()
    f = open(path, "w")
    f.write(text)
    f.close()
    return []