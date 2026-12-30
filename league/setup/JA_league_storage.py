import json
from datetime import date
from typing import List, Optional, Tuple

from league.models import League


def load_league(path: str) -> Tuple[Optional[League], List[str]]:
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

    for section in ["version", "league", "teams", "fixtures", "results"]:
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


def save_league(league, path):
    temp_path = path + ".tmp"

    info = {
        "name": league.name,
        "team_count": league.team_count,
        "start_date": str(league.start_date),
        "end_date": str(league.end_date),
        "fmt": league.fmt,
        "win_pts": league.win_pts,
        "draw_pts": league.draw_pts,
        "loss_pts": league.loss_pts,
    }

    teams = []
    for team in league.teams:
        teams.append({"id": team.team_id})

    fixtures = []
    results = []
    for match in league.fixtures:
        fixtures.append({"id": match.match_id, "home": match.home_team_id, "away": match.away_team_id})
        if match.result is not None:
            results.append({"fixture": match.match_id})

    data = {
        "version": 2,
        "league": info,
        "teams": teams,
        "fixtures": fixtures,
        "results": results,
    }

    try:
        f = open(temp_path, "w")
        f.write(json.dumps(data))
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
