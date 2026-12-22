import unittest

import league.setup.JA_register_team as JA_register_team  # NEW
from league.setup.JA_register_team import register_team


class Stadium:
    def __init__(self, name, capacity=1000):  # CHANGED
        self.name = name
        self.capacity = capacity


class Team:
    def __init__(self, name, short_code, stadium):
        self.name = name
        self.short_code = short_code
        self.stadium = stadium


class League:
    def __init__(self):
        ground = Stadium("Old Park")
        self.stadiums = [ground]
        self.teams = [Team("Ashford", "ASH", ground)]
        self.fixtures = []
        self.team_count = 4
        self.min_capacity = 1000


JA_register_team.Stadium = Stadium  # NEW
JA_register_team.Team = Team  # NEW


def get_errors(league, name, short_code, stadium_name, capacity):
    team, errors, warnings = register_team(league, name, short_code, stadium_name, capacity)
    return errors


class TestRegisterTeam(unittest.TestCase):

    def testValidTeam(self):
        team, errors, warnings = register_team(League(), "Barton", "BAR", "New Park", 5000)
        self.assertEqual(errors, [])
        self.assertEqual(warnings, [])

    def testNoLeague(self):
        self.assertEqual(get_errors(None, "Barton", "BAR", "New Park", 5000),
                         ["league does not exist"])

    def testFixturesExist(self):
        league = League()
        league.fixtures = ["A v B"]
        self.assertIn("fixtures already exist",
                      get_errors(league, "Barton", "BAR", "New Park", 5000))

    def testLeagueFull(self):
        league = League()
        league.team_count = 1
        self.assertIn("league is full",
                      get_errors(league, "Barton", "BAR", "New Park", 5000))

    def testDuplicateName(self):
        self.assertIn("there are duplicate names",
                      get_errors(League(), "ASHFORD", "BAR", "New Park", 5000))

    def testShortCodeTooShort(self):
        self.assertIn("there are more than 3 letters",
                      get_errors(League(), "Barton", "BA", "New Park", 5000))

    def testShortCodeNotLetters(self):
        self.assertIn("there are more than 3 letters",
                      get_errors(League(), "Barton", "BA1", "New Park", 5000))

    def testDuplicateShortCode(self):
        self.assertIn("short_code already exists",
                      get_errors(League(), "Barton", "ash", "New Park", 5000))

    def testNoStadium(self):
        self.assertIn("stadium name is empty",
                      get_errors(League(), "Barton", "BAR", "  ", 5000))

    def testCapacityBelowMinimum(self):
        self.assertIn("capacity exceeds league minimum",
                      get_errors(League(), "Barton", "BAR", "New Park", 999))

    def testCapacityEqualsMinimum(self):
        self.assertEqual(get_errors(League(), "Barton", "BAR", "New Park", 1000), [])

    def testStadiumAlreadyUsed(self):
        team, errors, warnings = register_team(League(), "Barton", "BAR", "Old Park", 5000)
        self.assertEqual(errors, [])
        self.assertIn("stadium already used by another team", warnings)


if __name__ == '__main__':
    unittest.main()
    ""