import unittest
from datetime import date

from league.models import League, Match, Result, LogEntry
from league.setup.JA_edit_league_settings import edit_league_setting


def make_league():
    league = League("Sunday League", 20, "single", date(2026, 8, 1), date(2027, 5, 1), 3, 1, 0)
    league.promotion_places = 2
    league.relegation_places = 3
    return league


def add_match(league, day):
    match = Match("M" + str(len(league.matches) + 1), 38, "A", "B")
    match.match_date = day
    league.matches.append(match)


def add_result(league):
    match = Match("M" + str(len(league.matches) + 1), 1, "A", "B")
    match.result = Result(match.match_id, 1, 0)
    league.matches.append(match)


def add_rounds(league, total, played):
    for number in range(1, total + 1):
        match = Match("R" + str(number), number, "A", "B")
        if number <= played:
            match.result = Result(match.match_id, 1, 0)
        league.matches.append(match)


TODAY = date(2026, 7, 1)
NAMES = ["Old League"]


def edit(league, setting, value, today=TODAY):
    return edit_league_setting(league, setting, value, today, NAMES)


class TestEditLeagueSettingsBVA(unittest.TestCase):

    def testZoneHalf(self):
        self.assertEqual(edit(make_league(), "promotion_places", 10), [])


    def testZoneHalfPlusOne(self):
        self.assertIn("zones must not be more than half the teams", edit(make_league(), "promotion_places", 11))


    def testSixRoundsLeft(self):
        league = make_league()
        add_rounds(league, 38, 32)
        self.assertEqual(edit(league, "relegation_places", 3), [])


    def testFiveRoundsLeft(self):
        league = make_league()
        add_rounds(league, 38, 33)
        self.assertIn("zones locked in 5 rounds", edit(league, "relegation_places", 3))


    def testDayBeforeStart(self):
        self.assertEqual(edit(make_league(), "season_start", date(2026, 8, 8), today=date(2026, 7, 31)), [])


    def testOnStartDay(self):
        self.assertEqual(edit(make_league(), "season_start", date(2026, 8, 8), today=date(2026, 8, 1)),
                         ["start date is locked once the season has started"])

    def testEndOnLastFixture(self):
        league = make_league()
        add_match(league, date(2027, 4, 1))
        self.assertEqual(edit(league, "season_end", date(2027, 4, 1)), [])

    def testEndDayBeforeLastFixture(self):
        league = make_league()
        add_match(league, date(2027, 4, 1))
        self.assertEqual(edit(league, "season_end", date(2027, 3, 31)), ["end date cannot be before the last fixture"])

    def testZeroFixtures(self):
        self.assertEqual(edit(make_league(), "team_count", 18), [])

    def testOneFixture(self):
        league = make_league()
        add_match(league, date(2026, 9, 1))
        self.assertEqual(edit(league, "team_count", 18), ["team count is locked"])


if __name__ == '__main__':
    unittest.main()