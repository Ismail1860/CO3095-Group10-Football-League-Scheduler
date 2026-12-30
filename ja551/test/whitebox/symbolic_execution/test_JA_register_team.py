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


class TestRegisterTeamSymbolic(unittest.TestCase):

    def testPathP1(self):
        self.assertEqual(get_errors(None, "Barton", "BAR", "New Park", 5000), ["league does not exist"])

    def testPathP2(self):
        team, errors, warnings = register_team(make_league(), "Barton", "BAR", "New Park", 999)
        self.assertEqual(team, None)
        self.assertEqual(errors, ["capacity exceeds league minimum"])

    def testPathP3(self):
        league = make_league()
        register_team(league, "Barton", "BAR", "New Park", 5000)
        self.assertEqual(league.stadiums[2].name, "New Park")

    def testPathP4(self):
        self.assertEqual(get_warnings(make_league(), "Barton", "BAR", "Old Park", 5000),
                         ["stadium already used by another team"])

    def testPathP5(self):
        self.assertEqual(get_warnings(make_league(), "Barton", "BAR", "Empty Park", 5000), [])


if __name__ == '__main__':
    unittest.main()