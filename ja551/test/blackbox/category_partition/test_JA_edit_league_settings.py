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

class TestEditLeagueSettingsCategoryPartition(unittest.TestCase):

    def testFrame1(self):
        self.assertEqual(edit(make_league(), "logo", "x"), ["unknown setting"])

    def testFrame2(self):
        self.assertEqual(edit(make_league(), "name", ""), ["name required"])

    def testFrame3(self):
        self.assertEqual(edit(make_league(), "name", "Old League"), ["name in use with other league"])

    def testFrame4(self):
        league = make_league()
        add_match(league, date(2026, 9, 1))
        self.assertEqual(edit(league, "team_count", 22), ["team count is locked"])

    def testFrame5(self):
        league = make_league()
        add_result(league)
        self.assertEqual(edit(league, "win_points", 3), ["points are locked once results exist"])


    def testFrame6(self):
        self.assertEqual(edit(make_league(), "season_start", date(2026, 8, 8), today=date(2026, 10, 1)),
                         ["start date is locked once the season has started"])

    def testFrame7(self):
        league = make_league()
        add_match(league, date(2027, 4, 20))
        self.assertEqual(edit(league, "season_end", date(2027, 4, 1)), ["end date cannot be before the last fixture"])

    def testFrame8(self):
        self.assertIn("zones must not be more than half the teams", edit(make_league(), "relegation_places", 12))

    def testFrame9(self):
        league = make_league()
        add_rounds(league, 38, 38)
        self.assertIn("zones locked in 5 rounds", edit(league, "promotion_places", 2))

    def testFrame10(self):
        self.assertEqual(edit(make_league(), "name", "New League"), [])

    def testFrame11(self):
        self.assertEqual(edit(make_league(), "team_count", 22), [])

    def testFrame12(self):
        self.assertEqual(edit(make_league(), "fmt", "double"), [])

    def testFrame13(self):
        self.assertEqual(edit(make_league(), "win_points", 2), [])

    def testFrame14(self):
        self.assertEqual(edit(make_league(), "season_start", date(2026, 8, 8)), [])

    def testFrame15(self):
        self.assertEqual(edit(make_league(), "season_end", date(2027, 5, 15)), [])

    def testFrame16(self):
        self.assertEqual(edit(make_league(), "promotion_places", 3), [])

    def testFrame17(self):
        self.assertEqual(edit(make_league(), "relegation_places", 4), [])


if __name__ == '__main__':
    unittest.main()