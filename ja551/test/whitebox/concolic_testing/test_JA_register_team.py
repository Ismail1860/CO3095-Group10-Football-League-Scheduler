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


class TestRegisterTeamConcolic(unittest.TestCase):

    def testRun1Seed(self):
        team, errors, warnings = register_team(League(), "Barton", "BAR", "New Park", 5000)
        self.assertEqual((errors, warnings), ([], []))

    def testRun2(self):
        self.assertEqual(get_warnings(League(), "Barton", "BAR", "Old Park", 5000),
                         ["stadium already used by another team"])

    def testRun3(self):
        self.assertEqual(get_warnings(League(), "Barton", "BAR", "Empty Park", 5000), [])

    def testRun4(self):
        self.assertEqual(get_errors(League(), "Barton", "BAR", "New Park", 999),
                         ["capacity exceeds league minimum"])
    def testRun5(self):
        self.assertEqual(get_errors(None, "Barton", "BAR", "New Park", 5000), ["league does not exist"])


if __name__ == '__main__':
    unittest.main()