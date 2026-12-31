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


class TestRegisterTeamBVA(unittest.TestCase):

    def testThreeOfFour(self):
        league = League()
        league.teams.append(Team("B", "BBB", None))
        league.teams.append(Team("C", "CCC", None))
        self.assertEqual(get_errors(league, "Barton", "BAR", "New Park", 5000), [])

    def testFourOfFour(self):
        league = League()
        league.teams.append(Team("B", "BBB", None))
        league.teams.append(Team("C", "CCC", None))
        league.teams.append(Team("D", "DDD", None))
        self.assertIn("league is full", get_errors(league, "Barton", "BAR", "New Park", 5000))

    def testCodeTwoLetters(self):
        self.assertIn("there are more than 3 letters", get_errors(League(), "Barton", "BA", "New Park", 5000))

    def testCodeThreeLetters(self):
        self.assertEqual(get_errors(League(), "Barton", "BAR", "New Park", 5000), [])

    def testCodeFourLetters(self):
        self.assertIn("there are more than 3 letters", get_errors(League(), "Barton", "BART", "New Park", 5000))

    def testCapacity999(self):
        self.assertIn("capacity exceeds league minimum", get_errors(League(), "Barton", "BAR", "New Park", 999))

    def testCapacity1000(self):
        self.assertEqual(get_errors(League(), "Barton", "BAR", "New Park", 1000), [])

    def testCapacity1001(self):
        self.assertEqual(get_errors(League(), "Barton", "BAR", "New Park", 1001), [])

    def testNoFixtures(self):
        self.assertEqual(get_errors(League(), "Barton", "BAR", "New Park", 5000), [])

    def testOneFixture(self):
        league = League()
        league.fixtures = ["A v B"]
        self.assertIn("fixtures already exist", get_errors(league, "Barton", "BAR", "New Park", 5000))


if __name__ == '__main__':
    unittest.main()
