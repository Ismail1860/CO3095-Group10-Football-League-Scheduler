from datetime import date

import pytest

from league.setup.JA_edit_league_settings import edit_league_setting


TODAY = date(2026, 7, 1)


class League:
    def __init__(self):
        self.name = "Sunday"
        self.team_count = 20
        self.fmt = "single"
        self.points = 3
        self.start_date = date(2026, 8, 1)
        self.end_date = date(2027, 5, 1)
        self.promotion_zone = 3
        self.relegation_zone = 3
        self.fixtures = []
        self.results = []
        self.total_rounds = 38
        self.current_round = 0
        self.log = []


class Match:
    def __init__(self, match_date):
        self.date = match_date


@pytest.mark.parametrize("setting, value, message", [
    ("colour", "x", "unknown setting"),
    ("name", "   ", "name required"),
    ("name", "Cup", "name in use with other league")])
def test_rejected_values(setting, value, message):
    errors = edit_league_setting(League(), setting, value, TODAY, ["Cup"])
    assert errors == [message]


@pytest.mark.parametrize("setting, value, message", [
    ("team_count", 18, "team count is locked"),
    ("format", "double", "format locked"),
    ("end_date", date(2027, 3, 31), "end date cannot be before the last fixture")])
def test_locked_by_fixtures(setting, value, message):
    league = League()
    league.fixtures = [Match(date(2027, 4, 1))]
    errors = edit_league_setting(league, setting, value, TODAY, [])
    assert errors == [message]


@pytest.mark.parametrize("results, expected", [
    ([], []), (["result"], ["points are locked once results exist"])])
def test_points_boundary(results, expected):
    league = League()
    league.results = results
    assert edit_league_setting(league, "points", 2, TODAY, []) == expected


@pytest.mark.parametrize("today, expected", [
    (date(2026, 7, 31), []),
    (date(2026, 8, 1), ["start date is locked once the season has started"])])
def test_start_date_boundary(today, expected):
    assert edit_league_setting(League(), "start_date", date(2026, 8, 15), today, []) == expected


@pytest.mark.parametrize("zone, expected", [
    (10, []), (11, ["zones must not be half the teams"])])
def test_zone_size_boundary(zone, expected):
    assert edit_league_setting(League(), "promotion_zone", zone, TODAY, []) == expected


@pytest.mark.parametrize("current_round, expected", [
    (32, []), (33, ["zones locked in 5 rounds"])])
def test_final_rounds_boundary(current_round, expected):
    league = League()
    league.current_round = current_round
    assert edit_league_setting(league, "relegation_zone", 4, TODAY, []) == expected


def test_change_logged():
    league = League()
    edit_league_setting(league, "format", "double", TODAY, [])
    assert league.log == [(TODAY, "format", "single", "double")]

    ""