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


class TestEditLeagueSettingsPath(unittest.TestCase):

    def testPath1(self):
        league = make_league()
        self.assertEqual((edit(league, "logo", "x", TODAY), league.log), (["unknown setting"], []))

    def testPath2(self):
        league = make_league()
        edit(league, "name", "New", TODAY)
        self.assertEqual(league.log, [LogEntry(TODAY, "Jose-8", "New", "name changed from Sunday League to New")])

    def testPath3(self):
        league = make_league()
        edit(league, "name", "", TODAY)
        self.assertEqual(league.log, [])

    def testPath4LoopZero(self):
        self.assertEqual(edit(make_league(), "season_end", date(2026, 9, 1), TODAY), [])

    def testPath5LoopOnce(self):
        league = make_league()
        add_match(league, date(2027, 4, 1))
        self.assertEqual(edit(league, "season_end", date(2027, 4, 1), TODAY), [])

    def testPath6LoopMany(self):
        league = make_league()
        add_match(league, date(2026, 9, 1))
        add_match(league, date(2026, 12, 1))
        add_match(league, date(2027, 4, 1))
        self.assertEqual(edit(league, "season_end", date(2027, 2, 1), TODAY),
                         ["end date cannot be before the last fixture"])

    def testPath7(self):
        league = make_league()
        errors = edit(league, "relegation_places", 12, TODAY)
        self.assertEqual((errors, league.relegation_places), (["zones must not be more than half the teams"], 3))

    def testPath8(self):
        league = make_league()
        add_rounds(league, 38, 33)
        errors = edit(league, "promotion_places", 3, TODAY)
        self.assertEqual((errors, league.promotion_places), (["zones locked in 5 rounds"], 2))


if __name__ == '__main__':
    unittest.main()
