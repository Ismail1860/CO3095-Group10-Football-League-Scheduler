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


class TestRegisterTeamPath(unittest.TestCase):

    def testPath1NoLeague(self):
        self.assertEqual(get_errors(None, "Barton", "BAR", "New Park", 5000), ["league does not exist"])

    def testPath2LoopsZero(self):
        league = League()
        league.teams = []
        league.stadiums = []
        team, errors, warnings = register_team(league, "Barton", "BAR", "New Park", 5000)
        self.assertEqual((errors, warnings, len(league.stadiums)), ([], [], 1))

    def testPath3LoopsOnce(self):
        self.assertEqual(get_errors(League(), "Barton", "BAR", "New Park", 5000), [])

    def testPath4LoopsMany(self):
        league = League()
        league.teams.append(Team("B", "BBB", None))
        league.teams.append(Team("C", "CCC", None))
        self.assertEqual(get_errors(league, "Barton", "BAR", "New Park", 5000), [])

    def testPath5OneError(self):
        self.assertEqual(get_errors(League(), "Barton", "BAR", "New Park", 999),
                         ["capacity exceeds league minimum"])

    def testPath6BothMatch(self):
        self.assertEqual(get_errors(League(), "ashford", "ash", "New Park", 5000),
                         ["there are duplicate names", "short_code already exists"])

    def testPath7ExistingUsed(self):
        self.assertEqual(get_warnings(League(), "Barton", "BAR", "Old Park", 5000),
                         ["stadium already used by another team"])

    def testPath8ExistingUnused(self):
        self.assertEqual(get_warnings(League(), "Barton", "BAR", "Empty Park", 5000), [])


if __name__ == '__main__':
    unittest.main()