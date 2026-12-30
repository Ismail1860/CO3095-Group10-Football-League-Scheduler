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


class TestRegisterTeamCategoryPartition(unittest.TestCase):

    def testFrame1NoLeague(self):
        self.assertEqual(get_errors(None, "Barton", "BAR", "New Park", 5000), ["league does not exist"])

    def testFrame2FixturesExist(self):
        league = League()
        league.fixtures = ["A v B"]
        self.assertIn("fixtures already exist", get_errors(league, "Barton", "BAR", "New Park", 5000))

    def testFrame3LeagueFull(self):
        league = League()
        league.team_count = 1
        self.assertIn("league is full", get_errors(league, "Barton", "BAR", "New Park", 5000))

    def testFrame4DuplicateName(self):
        self.assertIn("there are duplicate names", get_errors(League(), "ashford", "BAR", "New Park", 5000))

    def testFrame5BadCode(self):
        self.assertIn("there are more than 3 letters", get_errors(League(), "Barton", "B4R", "New Park", 5000))

    def testFrame6DuplicateCode(self):
        self.assertIn("short_code already exists", get_errors(League(), "Barton", "ASH", "New Park", 5000))

    def testFrame7EmptyStadium(self):
        self.assertIn("stadium name is empty", get_errors(League(), "Barton", "BAR", "", 5000))

    def testFrame8LowCapacity(self):
        self.assertIn("capacity exceeds league minimum", get_errors(League(), "Barton", "BAR", "New Park", 500))

    def testFrame9NewStadium(self):
        league = League()
        team, errors, warnings = register_team(league, "Barton", "BAR", "New Park", 5000)
        self.assertEqual(errors, [])
        self.assertEqual(warnings, [])
        self.assertEqual(len(league.stadiums), 3)

    def testFrame10ExistingUnused(self):
        self.assertEqual(get_warnings(League(), "Barton", "BAR", "Empty Park", 5000), [])

    def testFrame11ExistingUsed(self):
        self.assertEqual(get_warnings(League(), "Barton", "BAR", "Old Park", 5000),
                         ["stadium already used by another team"])


if __name__ == '__main__':
    unittest.main()
