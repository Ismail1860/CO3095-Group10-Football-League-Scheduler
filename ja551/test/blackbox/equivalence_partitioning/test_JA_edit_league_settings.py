import unittest
from datetime import date

from league.setup.JA_edit_league_settings import edit_league_setting


class Match:
    def __init__(self, day):
        self.date = day


class League:

    def __init__(self):
        self.name = "Sunday League"
        self.team_count = 20
        self.fmt = "single"
        self.points = (3, 1, 0)
        self.start_date = date(2026, 8, 1)
        self.end_date = date(2027, 5, 1)
        self.fixtures = []
        self.results = []
        self.promotion_zone = 2
        self.relegation_zone = 3
        self.total_rounds = 38
        self.current_round = 10
        self.log = []


TODAY = date(2026, 7, 1)
NAMES = ["Old League"]


def edit(league, setting, value, today=TODAY):
    return edit_league_setting(league, setting, value, today, NAMES)


class TestEditLeagueSettingsEP(unittest.TestCase):


    def testUnknownSetting(self):
        self.assertEqual(edit(League(), "colour", "red"), ["unknown setting"])

    def testValidName(self):
        league = League()
        self.assertEqual((edit(league, "name", "Monday League"), league.name), ([], "Monday League"))

    def testEmptyName(self):
        self.assertEqual(edit(League(), "name", "  "), ["name required"])

    def testNameInUse(self):
        self.assertEqual(edit(League(), "name", "Old League"), ["name in use with other league"])

    def testTeamCountLocked(self):
        league = League()
        league.fixtures = [Match(date(2026, 9, 1))]
        self.assertEqual(edit(league, "team_count", 18), ["team count is locked"])

    def testTeamCountFree(self):
        self.assertEqual(edit(League(), "team_count", 18), [])

    def testFormatLocked(self):
        league = League()
        league.fixtures = [Match(date(2026, 9, 1))]
        self.assertEqual(edit(league, "format", "double"), ["format locked"])

    def testPointsLocked(self):
        league = League()
        league.results = ["2-1"]
        self.assertEqual(edit(league, "points", (2, 1, 0)), ["points are locked once results exist"])


    def testStartLocked(self):
        self.assertEqual(edit(League(), "start_date", date(2026, 8, 8), today=date(2026, 9, 1)),
                         ["start date is locked once the season has started"])

    def testEndBeforeFixture(self):
        league = League()
        league.fixtures = [Match(date(2027, 4, 1))]
        self.assertEqual(edit(league, "end_date", date(2027, 3, 1)), ["end date cannot be before the last fixture"])

    def testZoneTooBig(self):
        self.assertIn("zones must not be more than half the teams", edit(League(), "promotion_zone", 15))

    def testZoneLocked(self):
        league = League()
        league.current_round = 36
        self.assertIn("zones locked in 5 rounds", edit(league, "relegation_zone", 3))

    def testLogged(self):
        league = League()
        edit(league, "promotion_zone", 4)
        self.assertEqual(league.log, [(TODAY, "promotion_zone", 2, 4)])


if __name__ == '__main__':
    unittest.main()

