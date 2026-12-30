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


class TestRegisterTeamSymbolic(unittest.TestCase):

    def testPathP1(self):
        self.assertEqual(get_errors(None, "Barton", "BAR", "New Park", 5000), ["league does not exist"])

    def testPathP2(self):
        team, errors, warnings = register_team(League(), "Barton", "BAR", "New Park", 999)
        self.assertEqual(team, None)
        self.assertEqual(errors, ["capacity exceeds league minimum"])

    def testPathP3(self):
        league = League()
        register_team(league, "Barton", "BAR", "New Park", 5000)
        self.assertEqual(league.stadiums[2].name, "New Park")

    def testPathP4(self):
        self.assertEqual(get_warnings(League(), "Barton", "BAR", "Old Park", 5000),
                         ["stadium already used by another team"])

    def testPathP5(self):
        self.assertEqual(get_warnings(League(), "Barton", "BAR", "Empty Park", 5000), [])


if __name__ == '__main__':
    unittest.main()