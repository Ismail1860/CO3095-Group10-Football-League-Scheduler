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


class TestRegisterTeam(unittest.TestCase):

    def testValidTeam(self):
        team, errors, warnings = register_team(make_league(), "Barton", "BAR", "New Park", 5000)
        self.assertEqual(errors, [])
        self.assertEqual(warnings, [])

    def testNoLeague(self):
        self.assertEqual(get_errors(None, "Barton", "BAR", "New Park", 5000),
                         ["league does not exist"])

    def testFixturesExist(self):
        league = make_league()
        league.matches.append(Match("M1", 1, "T001", "T002"))
        self.assertIn("fixtures already exist",
                      get_errors(league, "Barton", "BAR", "New Park", 5000))

    def testLeagueFull(self):
        league = make_league()
        league.team_count = 1
        self.assertIn("league is full",
                      get_errors(league, "Barton", "BAR", "New Park", 5000))

    def testDuplicateName(self):
        self.assertIn("there are duplicate names",
                      get_errors(make_league(), "ASHFORD", "BAR", "New Park", 5000))

    def testShortCodeTooShort(self):
        self.assertIn("there are more than 3 letters",
                      get_errors(make_league(), "Barton", "BA", "New Park", 5000))

    def testShortCodeNotLetters(self):
        self.assertIn("there are more than 3 letters",
                      get_errors(make_league(), "Barton", "BA1", "New Park", 5000))

    def testDuplicateShortCode(self):
        self.assertIn("short_code already exists",
                      get_errors(make_league(), "Barton", "ash", "New Park", 5000))

    def testNoStadium(self):
        self.assertIn("stadium name is empty",
                      get_errors(make_league(), "Barton", "BAR", "  ", 5000))

    def testCapacityBelowMinimum(self):
        self.assertIn("capacity exceeds league minimum",
                      get_errors(make_league(), "Barton", "BAR", "New Park", 999))

    def testCapacityEqualsMinimum(self):
        self.assertEqual(get_errors(make_league(), "Barton", "BAR", "New Park", 1000), [])

    def testStadiumAlreadyUsed(self):
        team, errors, warnings = register_team(make_league(), "Barton", "BAR", "Old Park", 5000)
        self.assertEqual(errors, [])
        self.assertIn("stadium already used by another team", warnings)


if __name__ == '__main__':
    unittest.main()
