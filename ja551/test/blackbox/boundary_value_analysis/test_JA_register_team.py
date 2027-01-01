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


class TestRegisterTeamBVA(unittest.TestCase):

    def testThreeOfFour(self):
        league = make_league()
        league.teams.append(Team("TB", "B", "BBB"))
        league.teams.append(Team("TC", "C", "CCC"))
        self.assertEqual(get_errors(league, "Barton", "BAR", "New Park", 5000), [])

    def testFourOfFour(self):
        league = make_league()
        league.teams.append(Team("TB", "B", "BBB"))
        league.teams.append(Team("TC", "C", "CCC"))
        league.teams.append(Team("TD", "D", "DDD"))
        self.assertIn("league is full", get_errors(league, "Barton", "BAR", "New Park", 5000))

    def testCodeTwoLetters(self):
        self.assertIn("there are more than 3 letters", get_errors(make_league(), "Barton", "BA", "New Park", 5000))

    def testCodeThreeLetters(self):
        self.assertEqual(get_errors(make_league(), "Barton", "BAR", "New Park", 5000), [])

    def testCodeFourLetters(self):
        self.assertIn("there are more than 3 letters", get_errors(make_league(), "Barton", "BART", "New Park", 5000))

    def testCapacity999(self):
        self.assertIn("capacity exceeds league minimum", get_errors(make_league(), "Barton", "BAR", "New Park", 999))

    def testCapacity1000(self):
        self.assertEqual(get_errors(make_league(), "Barton", "BAR", "New Park", 1000), [])

    def testCapacity1001(self):
        self.assertEqual(get_errors(make_league(), "Barton", "BAR", "New Park", 1001), [])

    def testNoFixtures(self):
        self.assertEqual(get_errors(make_league(), "Barton", "BAR", "New Park", 5000), [])

    def testOneFixture(self):
        league = make_league()
        league.matches.append(Match("M1", 1, "T001", "T002"))
        self.assertIn("fixtures already exist", get_errors(league, "Barton", "BAR", "New Park", 5000))


if __name__ == '__main__':
    unittest.main()

