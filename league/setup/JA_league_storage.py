import json
from datetime import date
from typing import List, Optional, Tuple

from league.models import League, Team, Match, Result


def read_date(text):
    if text is None:
        return None
    parts = text.split("-")
    return date(int(parts[0]), int(parts[1]), int(parts[2]))


def write_date(day):
    if day is None:
        return None
    return str(day)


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

    info = data["league"]
    if data["version"] < current_version:
        old_names = [["start_date", "season_start"], ["end_date", "season_end"],
                     ["win_pts", "win_points"], ["draw_pts", "draw_points"],
                     ["loss_pts", "loss_points"]]
        for pair in old_names:
            if pair[0] in info:
                info[pair[1]] = info[pair[0]]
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

    league = League(info["name"], info["team_count"], info["fmt"],
                    read_date(info["season_start"]), read_date(info["season_end"]),
                    info["win_points"], info["draw_points"], info["loss_points"])

    for item in data["teams"]:
        team = Team(item["id"], item.get("name", item["id"]), item.get("short_code", ""))
        team.stadium_id = item.get("stadium_id", None)
        team.status = item.get("status", team.status)
        league.teams.append(team)

    for item in data["fixtures"]:
        match = Match(item["id"], item.get("round", 1), item["home"], item["away"])
        match.match_date = read_date(item.get("date", None))
        league.matches.append(match)

    for item in data["results"]:
        for match in league.matches:
            if match.match_id == item["fixture"]:
                match.result = Result(match.match_id, item.get("home_goals", 0), item.get("away_goals", 0))

    return (league, [])


def save_league(league, path):
    temp_path = path + ".tmp"

    info = {
        "name": league.name,
        "team_count": league.team_count,
        "fmt": league.fmt,
        "season_start": write_date(league.season_start),
        "season_end": write_date(league.season_end),
        "win_points": league.win_points,
        "draw_points": league.draw_points,
        "loss_points": league.loss_points,
    }

    teams = []
    for team in league.teams:
        teams.append({"id": team.team_id, "name": team.name, "short_code": team.short_code,
                      "stadium_id": team.stadium_id, "status": team.status})

    fixtures = []
    results = []
    for match in league.matches:
        fixtures.append({"id": match.match_id, "round": match.round_no,
                         "home": match.home_team_id, "away": match.away_team_id,
                         "date": write_date(match.match_date)})
        if match.result is not None:
            results.append({"fixture": match.match_id, "home_goals": match.result.home_goals,
                            "away_goals": match.result.away_goals})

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
