import unittest

import league.setup.JA_register_team
from league.setup.JA_register_team import register_team


class Stadium:
    def __init__(self, name, capacity):
        self.name = name
        self.capacity = capacity


class Team:
    def __init__(self, name, short_code, stadium):
        self.name = name
        self.short_code = short_code
        self.stadium = stadium


class League:
    def __init__(self):
        ground = Stadium("Old Park", 1000)
        self.stadiums = [ground, Stadium("Empty Park", 1000)]
        self.teams = [Team("Ashford", "ASH", ground)]
        self.fixtures = []
        self.team_count = 4
        self.min_capacity = 1000


league.setup.JA_register_team.Stadium = Stadium
league.setup.JA_register_team.Team = Team


def get_errors(league, name, short_code, stadium_name, capacity):
    team, errors, warnings = register_team(league, name, short_code, stadium_name, capacity)
    return errors


def get_warnings(league, name, short_code, stadium_name, capacity):
    team, errors, warnings = register_team(league, name, short_code, stadium_name, capacity)
    return warnings


class TestRegisterTeamStatement(unittest.TestCase):

    def testNoLeague(self):
        self.assertEqual(get_errors(None, "Barton", "BAR", "New Park", 5000), ["league does not exist"])

    def testEverythingWrong(self):
        league = League()
        league.fixtures = ["A v B"]
        league.team_count = 1
        errors = get_errors(league, "Ashford", "AS", " ", 10)
        self.assertEqual(len(errors), 6)

    def testNewStadium(self):
        self.assertEqual(get_errors(League(), "Barton", "BAR", "New Park", 5000), [])

    def testUsedStadium(self):
        self.assertEqual(get_warnings(League(), "Barton", "BAR", "Old Park", 5000),
                         ["stadium already used by another team"])


if __name__ == '__main__':
    unittest.main()