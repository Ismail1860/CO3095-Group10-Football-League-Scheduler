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


class TestRegisterTeamBranch(unittest.TestCase):


    def testLeagueNoneTrue(self):
        self.assertEqual(get_errors(None, "Barton", "BAR", "New Park", 5000), ["league does not exist"])

    def testAllFalse(self):
        self.assertEqual(get_errors(League(), "Barton", "BAR", "New Park", 5000), [])

    def testFixturesTrue(self):
        league = League()
        league.fixtures = ["A v B"]
        self.assertIn("fixtures already exist", get_errors(league, "Barton", "BAR", "New Park", 5000))

    def testFullTrue(self):
        league = League()
        league.team_count = 1
        self.assertIn("league is full", get_errors(league, "Barton", "BAR", "New Park", 5000))

    def testNameMatchTrue(self):
        self.assertIn("there are duplicate names", get_errors(League(), "ASHFORD", "BAR", "New Park", 5000))

    def testCodeMatchTrue(self):
        self.assertIn("short_code already exists", get_errors(League(), "Barton", "ash", "New Park", 5000))

    def testLengthTrue(self):
        self.assertIn("there are more than 3 letters", get_errors(League(), "Barton", "BARTON", "New Park", 5000))

    def testNotLettersTrue(self):
        self.assertIn("there are more than 3 letters", get_errors(League(), "Barton", "B1R", "New Park", 5000))

    def testStadiumEmptyTrue(self):
        self.assertIn("stadium name is empty", get_errors(League(), "Barton", "BAR", "   ", 5000))

    def testCapacityTrue(self):
        self.assertIn("capacity exceeds league minimum", get_errors(League(), "Barton", "BAR", "New Park", 999))


    def testExistingUsedTrue(self):
        self.assertEqual(get_warnings(League(), "Barton", "BAR", "Old Park", 5000),
                         ["stadium already used by another team"])

    def testExistingUnusedFalse(self):
        self.assertEqual(get_warnings(League(), "Barton", "BAR", "Empty Park", 5000), [])


if __name__ == '__main__':
    unittest.main()