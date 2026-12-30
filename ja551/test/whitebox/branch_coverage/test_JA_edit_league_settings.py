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


class TestEditLeagueSettingsBranch(unittest.TestCase):

    def testUnknownTrue(self):
        self.assertEqual(edit(League(), "logo", "x", TODAY), ["unknown setting"])

    def testNameEmptyTrue(self):
        self.assertEqual(edit(League(), "name", " ", TODAY), ["name required"])

    def testNameInUseTrue(self):
        self.assertEqual(edit(League(), "name", "Old League", TODAY), ["name in use with other league"])

    def testNameFalse(self):
        league = League()
        self.assertEqual((edit(league, "name", "New", TODAY), league.name), ([], "New"))

    def testTeamCountTrue(self):
        league = League()
        league.fixtures.append(Match(date(2026, 9, 1)))
        self.assertEqual(edit(league, "team_count", 18, TODAY), ["team count is locked"])

    def testTeamCountFalse(self):
        self.assertEqual(edit(League(), "team_count", 18, TODAY), [])

    def testFormatTrue(self):
        league = League()
        league.fixtures.append(Match(date(2026, 9, 1)))
        self.assertEqual(edit(league, "format", "double", TODAY), ["format locked"])

    def testFormatFalse(self):
        self.assertEqual(edit(League(), "format", "double", TODAY), [])

    def testPointsTrue(self):
        league = League()
        league.results.append("1-0")
        self.assertEqual(edit(league, "points", (2, 1, 0), TODAY), ["points are locked once results exist"])

    def testPointsFalse(self):
        self.assertEqual(edit(League(), "points", (2, 1, 0), TODAY), [])

    def testStartTrue(self):
        self.assertEqual(edit(League(), "start_date", date(2026, 8, 8), date(2026, 8, 1)),
                         ["start date is locked once the season has started"])

    def testStartFalse(self):
        self.assertEqual(edit(League(), "start_date", date(2026, 8, 8), TODAY), [])

    def testEndTrue(self):
        league = League()
        league.fixtures.append(Match(date(2026, 9, 1)))
        league.fixtures.append(Match(date(2027, 4, 1)))
        self.assertEqual(edit(league, "end_date", date(2027, 3, 1), TODAY),
                         ["end date cannot be before the last fixture"])

    def testEndFalse(self):
        self.assertEqual(edit(League(), "end_date", date(2027, 5, 8), TODAY), [])

    def testZoneBothTrue(self):
        league = League()
        league.current_round = 36
        self.assertEqual(edit(league, "promotion_zone", 11, TODAY),
                         ["zones must not be more than half the teams", "zones locked in 5 rounds"])

    def testPromotion(self):
        league = League()
        self.assertEqual((edit(league, "promotion_zone", 4, TODAY), league.promotion_zone), ([], 4))

    def testRelegation(self):
        league = League()
        self.assertEqual((edit(league, "relegation_zone", 4, TODAY), league.relegation_zone), ([], 4))


if __name__ == '__main__':
    unittest.main()