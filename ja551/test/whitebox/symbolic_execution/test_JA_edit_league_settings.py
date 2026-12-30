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


def edit(league, setting, value, today):
    return edit_league_setting(league, setting, value, today, NAMES)


class TestEditLeagueSettingsSymbolic(unittest.TestCase):

    def testPathP1(self):
        self.assertEqual(edit(make_league(), "size", 1, TODAY), ["unknown setting"])

    def testPathP2(self):
        self.assertEqual(edit(make_league(), "name", "", TODAY), ["name required"])

    def testPathP3(self):
        self.assertEqual(edit(make_league(), "name", "Old League", TODAY), ["name in use with other league"])

    def testPathP4(self):
        league = make_league()
        add_match(league, date(2026, 9, 1))
        self.assertEqual(edit(league, "fmt", "double", TODAY), ["format locked"])

    def testPathP5(self):
        league = make_league()
        add_result(league)
        self.assertEqual(edit(league, "win_points", 2, TODAY), ["points are locked once results exist"])

    def testPathP6(self):
        self.assertEqual(edit(make_league(), "season_start", date(2026, 8, 8), date(2026, 8, 2)),
                         ["start date is locked once the season has started"])

    def testPathP7(self):
        league = make_league()
        add_match(league, date(2027, 4, 2))
        self.assertEqual(edit(league, "season_end", date(2027, 4, 1), TODAY),
                         ["end date cannot be before the last fixture"])

    def testPathP8(self):
        self.assertIn("zones must not be more than half the teams", edit(make_league(), "promotion_places", 11, TODAY))

    def testPathP9(self):
        league = make_league()
        edit(league, "relegation_places", 5, TODAY)
        self.assertEqual(league.log, [LogEntry(TODAY, "Jose-8", "Sunday League", "relegation_places changed from 3 to 5")])


if __name__ == '__main__':
    unittest.main()
