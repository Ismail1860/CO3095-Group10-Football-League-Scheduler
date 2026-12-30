import unittest

from datetime import date

from league.models import League, Team, Stadium, Match
from league.setup.JA_register_team import register_team


def make_league():
    league = League("Sunday", 4, "single", date(2026, 8, 1), date(2027, 5, 1), 3, 1, 0)
    league.min_capacity = 1000
    ground = Stadium("S001", "Old Park", 1000)
    ground.tenant_ids.append("T001")
    league.stadiums = [ground, Stadium("S002", "Empty Park", 1000)]
    ashford = Team("T001", "Ashford", "ASH")
    ashford.stadium_id = "S001"
    league.teams = [ashford]
    return league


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
        self.assertEqual(get_errors(make_league(), "Barton", "BAR", "New Park", 5000), [])

    def testFixturesTrue(self):
        league = make_league()
        league.matches.append(Match("M1", 1, "T001", "T002"))
        self.assertIn("fixtures already exist", get_errors(league, "Barton", "BAR", "New Park", 5000))

    def testFullTrue(self):
        league = make_league()
        league.team_count = 1
        self.assertIn("league is full", get_errors(league, "Barton", "BAR", "New Park", 5000))

    def testNameMatchTrue(self):
        self.assertIn("there are duplicate names", get_errors(make_league(), "ASHFORD", "BAR", "New Park", 5000))

    def testCodeMatchTrue(self):
        self.assertIn("short_code already exists", get_errors(make_league(), "Barton", "ash", "New Park", 5000))

    def testLengthTrue(self):
        self.assertIn("there are more than 3 letters", get_errors(make_league(), "Barton", "BARTON", "New Park", 5000))

    def testNotLettersTrue(self):
        self.assertIn("there are more than 3 letters", get_errors(make_league(), "Barton", "B1R", "New Park", 5000))

    def testStadiumEmptyTrue(self):
        self.assertIn("stadium name is empty", get_errors(make_league(), "Barton", "BAR", "   ", 5000))

    def testCapacityTrue(self):
        self.assertIn("capacity exceeds league minimum", get_errors(make_league(), "Barton", "BAR", "New Park", 999))


    def testExistingUsedTrue(self):
        self.assertEqual(get_warnings(make_league(), "Barton", "BAR", "Old Park", 5000),
                         ["stadium already used by another team"])

    def testExistingUnusedFalse(self):
        self.assertEqual(get_warnings(make_league(), "Barton", "BAR", "Empty Park", 5000), [])

    def testIdsAlreadyTaken(self):
        league = make_league()
        league.teams[0].team_id = "T002"
        league.stadiums[1].stadium_id = "S003"
        team, errors, warnings = register_team(league, "Barton", "BAR", "New Park", 5000)
        self.assertEqual((team.team_id, team.stadium_id), ("T003", "S004"))


if __name__ == '__main__':
    unittest.main()