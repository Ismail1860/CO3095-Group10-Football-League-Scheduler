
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


class TestEditLeagueSettingsStatement(unittest.TestCase):

    def testUnknown(self):
        self.assertEqual(edit(League(), "colour", "red", TODAY), ["unknown setting"])

    def testEverySettingAccepted(self):
        league = League()
        edit(league, "name", "Monday League", TODAY)
        edit(league, "team_count", 18, TODAY)
        edit(league, "format", "double", TODAY)
        edit(league, "points", (2, 1, 0), TODAY)
        edit(league, "start_date", date(2026, 8, 8), TODAY)
        edit(league, "end_date", date(2027, 5, 8), TODAY)
        edit(league, "promotion_zone", 3, TODAY)
        edit(league, "relegation_zone", 4, TODAY)
        self.assertEqual(len(league.log), 8)

    def testEverySettingRejected(self):
        league = League()
        league.fixtures.append(Match(date(2027, 4, 1)))
        league.results.append("1-0")
        league.current_round = 36
        errors = []
        errors = errors + edit(league, "name", "", TODAY)
        errors = errors + edit(league, "name", "Old League", TODAY)
        errors = errors + edit(league, "team_count", 18, TODAY)
        errors = errors + edit(league, "format", "double", TODAY)
        errors = errors + edit(league, "points", (2, 1, 0), TODAY)
        errors = errors + edit(league, "start_date", date(2026, 8, 8), date(2026, 9, 1))
        errors = errors + edit(league, "end_date", date(2027, 3, 1), TODAY)
        errors = errors + edit(league, "promotion_zone", 15, TODAY)
        self.assertEqual(len(errors), 9)


if __name__ == '__main__':
    unittest.main()
