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


class TestEditLeagueSettingsBranch(unittest.TestCase):

    def testUnknownTrue(self):
        self.assertEqual(edit(make_league(), "logo", "x", TODAY), ["unknown setting"])

    def testNameEmptyTrue(self):
        self.assertEqual(edit(make_league(), "name", " ", TODAY), ["name required"])

    def testNameInUseTrue(self):
        self.assertEqual(edit(make_league(), "name", "Old League", TODAY), ["name in use with other league"])

    def testNameFalse(self):
        league = make_league()
        self.assertEqual((edit(league, "name", "New", TODAY), league.name), ([], "New"))

    def testTeamCountTrue(self):
        league = make_league()
        add_match(league, date(2026, 9, 1))
        self.assertEqual(edit(league, "team_count", 18, TODAY), ["team count is locked"])

    def testTeamCountFalse(self):
        self.assertEqual(edit(make_league(), "team_count", 18, TODAY), [])

    def testFormatTrue(self):
        league = make_league()
        add_match(league, date(2026, 9, 1))
        self.assertEqual(edit(league, "fmt", "double", TODAY), ["format locked"])

    def testFormatFalse(self):
        self.assertEqual(edit(make_league(), "fmt", "double", TODAY), [])

    def testPointsTrue(self):
        league = make_league()
        add_result(league)
        self.assertEqual(edit(league, "win_points", 2, TODAY), ["points are locked once results exist"])

    def testPointsFalse(self):
        self.assertEqual(edit(make_league(), "win_points", 2, TODAY), [])

    def testStartTrue(self):
        self.assertEqual(edit(make_league(), "season_start", date(2026, 8, 8), date(2026, 8, 1)),
                         ["start date is locked once the season has started"])

    def testStartFalse(self):
        self.assertEqual(edit(make_league(), "season_start", date(2026, 8, 8), TODAY), [])

    def testEndTrue(self):
        league = make_league()
        add_match(league, date(2026, 9, 1))
        add_match(league, date(2027, 4, 1))
        self.assertEqual(edit(league, "season_end", date(2027, 3, 1), TODAY),
                         ["end date cannot be before the last fixture"])

    def testEndFalse(self):
        self.assertEqual(edit(make_league(), "season_end", date(2027, 5, 8), TODAY), [])

    def testZoneBothTrue(self):
        league = make_league()
        add_rounds(league, 38, 36)
        self.assertEqual(edit(league, "promotion_places", 11, TODAY),
                         ["zones must not be more than half the teams", "zones locked in 5 rounds"])

    def testPromotion(self):
        league = make_league()
        self.assertEqual((edit(league, "promotion_places", 4, TODAY), league.promotion_places), ([], 4))

    def testRelegation(self):
        league = make_league()
        self.assertEqual((edit(league, "relegation_places", 4, TODAY), league.relegation_places), ([], 4))

    def testOtherPointsAndPlayoff(self):
        league = make_league()
        errors = edit(league, "draw_points", 2, TODAY)
        errors = errors + edit(league, "loss_points", 1, TODAY)
        errors = errors + edit(league, "playoff_places", 4, TODAY)
        self.assertEqual((errors, league.draw_points, league.loss_points, league.playoff_places), ([], 2, 1, 4))


if __name__ == '__main__':
    unittest.main()