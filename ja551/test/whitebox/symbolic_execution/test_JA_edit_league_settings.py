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


def edit(league, setting, value, today):
    return edit_league_setting(league, setting, value, today, NAMES)


class TestEditLeagueSettingsSymbolic(unittest.TestCase):

    def testPathP1(self):
        self.assertEqual(edit(League(), "size", 1, TODAY), ["unknown setting"])

    def testPathP2(self):
        self.assertEqual(edit(League(), "name", "", TODAY), ["name required"])

    def testPathP3(self):
        self.assertEqual(edit(League(), "name", "Old League", TODAY), ["name in use with other league"])

    def testPathP4(self):
        league = League()
        league.fixtures.append(Match(date(2026, 9, 1)))
        self.assertEqual(edit(league, "format", "double", TODAY), ["format locked"])

    def testPathP5(self):
        league = League()
        league.results.append("0-0")
        self.assertEqual(edit(league, "points", (2, 1, 0), TODAY), ["points are locked once results exist"])

    def testPathP6(self):
        self.assertEqual(edit(League(), "start_date", date(2026, 8, 8), date(2026, 8, 2)),
                         ["start date is locked once the season has started"])

    def testPathP7(self):
        league = League()
        league.fixtures.append(Match(date(2027, 4, 2)))
        self.assertEqual(edit(league, "end_date", date(2027, 4, 1), TODAY),
                         ["end date cannot be before the last fixture"])

    def testPathP8(self):
        self.assertIn("zones must not be more than half the teams", edit(League(), "promotion_zone", 11, TODAY))

    def testPathP9(self):
        league = League()
        edit(league, "relegation_zone", 5, TODAY)
        self.assertEqual(league.log, [(TODAY, "relegation_zone", 3, 5)])


if __name__ == '__main__':
    unittest.main()
