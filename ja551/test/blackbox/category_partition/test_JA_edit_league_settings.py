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

class TestEditLeagueSettingsCategoryPartition(unittest.TestCase):

    def testFrame1(self):
        self.assertEqual(edit(League(), "logo", "x"), ["unknown setting"])

    def testFrame2(self):
        self.assertEqual(edit(League(), "name", ""), ["name required"])

    def testFrame3(self):
        self.assertEqual(edit(League(), "name", "Old League"), ["name in use with other league"])

    def testFrame4(self):
        league = League()
        league.fixtures = [Match(date(2026, 9, 1))]
        self.assertEqual(edit(league, "team_count", 22), ["team count is locked"])

    def testFrame5(self):
        league = League()
        league.results = ["1-0"]
        self.assertEqual(edit(league, "points", (3, 1, 0)), ["points are locked once results exist"])


    def testFrame6(self):
        self.assertEqual(edit(League(), "start_date", date(2026, 8, 8), today=date(2026, 10, 1)),
                         ["start date is locked once the season has started"])

    def testFrame7(self):
        league = League()
        league.fixtures = [Match(date(2027, 4, 20))]
        self.assertEqual(edit(league, "end_date", date(2027, 4, 1)), ["end date cannot be before the last fixture"])

    def testFrame8(self):
        self.assertIn("zones must not be more than half the teams", edit(League(), "relegation_zone", 12))

    def testFrame9(self):
        league = League()
        league.current_round = 38
        self.assertIn("zones locked in 5 rounds", edit(league, "promotion_zone", 2))

    def testFrame10(self):
        self.assertEqual(edit(League(), "name", "New League"), [])

    def testFrame11(self):
        self.assertEqual(edit(League(), "team_count", 22), [])

    def testFrame12(self):
        self.assertEqual(edit(League(), "format", "double"), [])

    def testFrame13(self):
        self.assertEqual(edit(League(), "points", (2, 1, 0)), [])

    def testFrame14(self):
        self.assertEqual(edit(League(), "start_date", date(2026, 8, 8)), [])

    def testFrame15(self):
        self.assertEqual(edit(League(), "end_date", date(2027, 5, 15)), [])

    def testFrame16(self):
        self.assertEqual(edit(League(), "promotion_zone", 3), [])

    def testFrame17(self):
        self.assertEqual(edit(League(), "relegation_zone", 4), [])


if __name__ == '__main__':
    unittest.main()