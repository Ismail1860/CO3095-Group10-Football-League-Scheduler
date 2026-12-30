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


class TestEditLeagueSettingsPath(unittest.TestCase):

    def testPath1(self):
        league = League()
        self.assertEqual((edit(league, "logo", "x", TODAY), league.log), (["unknown setting"], []))

    def testPath2(self):
        league = League()
        edit(league, "name", "New", TODAY)
        self.assertEqual(league.log, [(TODAY, "name", "Sunday League", "New")])

    def testPath3(self):
        league = League()
        edit(league, "name", "", TODAY)
        self.assertEqual(league.log, [])

    def testPath4LoopZero(self):
        self.assertEqual(edit(League(), "end_date", date(2026, 9, 1), TODAY), [])

    def testPath5LoopOnce(self):
        league = League()
        league.fixtures.append(Match(date(2027, 4, 1)))
        self.assertEqual(edit(league, "end_date", date(2027, 4, 1), TODAY), [])

    def testPath6LoopMany(self):
        league = League()
        league.fixtures.append(Match(date(2026, 9, 1)))
        league.fixtures.append(Match(date(2026, 12, 1)))
        league.fixtures.append(Match(date(2027, 4, 1)))
        self.assertEqual(edit(league, "end_date", date(2027, 2, 1), TODAY),
                         ["end date cannot be before the last fixture"])

    def testPath7(self):
        league = League()
        errors = edit(league, "relegation_zone", 12, TODAY)
        self.assertEqual((errors, league.relegation_zone), (["zones must not be more than half the teams"], 3))

    def testPath8(self):
        league = League()
        league.current_round = 33
        errors = edit(league, "promotion_zone", 3, TODAY)
        self.assertEqual((errors, league.promotion_zone), (["zones locked in 5 rounds"], 2))


if __name__ == '__main__':
    unittest.main()
