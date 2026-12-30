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


class TestRegisterTeamCategoryPartition(unittest.TestCase):

    def testFrame1NoLeague(self):
        self.assertEqual(get_errors(None, "Barton", "BAR", "New Park", 5000), ["league does not exist"])

    def testFrame2FixturesExist(self):
        league = make_league()
        league.matches.append(Match("M1", 1, "T001", "T002"))
        self.assertIn("fixtures already exist", get_errors(league, "Barton", "BAR", "New Park", 5000))

    def testFrame3LeagueFull(self):
        league = make_league()
        league.team_count = 1
        self.assertIn("league is full", get_errors(league, "Barton", "BAR", "New Park", 5000))

    def testFrame4DuplicateName(self):
        self.assertIn("there are duplicate names", get_errors(make_league(), "ashford", "BAR", "New Park", 5000))

    def testFrame5BadCode(self):
        self.assertIn("there are more than 3 letters", get_errors(make_league(), "Barton", "B4R", "New Park", 5000))

    def testFrame6DuplicateCode(self):
        self.assertIn("short_code already exists", get_errors(make_league(), "Barton", "ASH", "New Park", 5000))

    def testFrame7EmptyStadium(self):
        self.assertIn("stadium name is empty", get_errors(make_league(), "Barton", "BAR", "", 5000))

    def testFrame8LowCapacity(self):
        self.assertIn("capacity exceeds league minimum", get_errors(make_league(), "Barton", "BAR", "New Park", 500))

    def testFrame9NewStadium(self):
        league = make_league()
        team, errors, warnings = register_team(league, "Barton", "BAR", "New Park", 5000)
        self.assertEqual(errors, [])
        self.assertEqual(warnings, [])
        self.assertEqual(len(league.stadiums), 3)

    def testFrame10ExistingUnused(self):
        self.assertEqual(get_warnings(make_league(), "Barton", "BAR", "Empty Park", 5000), [])

    def testFrame11ExistingUsed(self):
        self.assertEqual(get_warnings(make_league(), "Barton", "BAR", "Old Park", 5000),
                         ["stadium already used by another team"])


if __name__ == '__main__':
    unittest.main()
