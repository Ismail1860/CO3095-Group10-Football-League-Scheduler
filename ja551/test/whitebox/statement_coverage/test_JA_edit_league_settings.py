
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


class TestEditLeagueSettingsStatement(unittest.TestCase):

    def testUnknown(self):
        self.assertEqual(edit(make_league(), "colour", "red", TODAY), ["unknown setting"])

    def testEverySettingAccepted(self):
        league = make_league()
        edit(league, "name", "Monday League", TODAY)
        edit(league, "team_count", 18, TODAY)
        edit(league, "fmt", "double", TODAY)
        edit(league, "win_points", 2, TODAY)
        edit(league, "season_start", date(2026, 8, 8), TODAY)
        edit(league, "season_end", date(2027, 5, 8), TODAY)
        edit(league, "promotion_places", 3, TODAY)
        edit(league, "relegation_places", 4, TODAY)
        self.assertEqual(len(league.log), 8)

    def testEverySettingRejected(self):
        league = make_league()
        add_match(league, date(2027, 4, 1))
        add_result(league)
        add_rounds(league, 38, 36)
        errors = []
        errors = errors + edit(league, "name", "", TODAY)
        errors = errors + edit(league, "name", "Old League", TODAY)
        errors = errors + edit(league, "team_count", 18, TODAY)
        errors = errors + edit(league, "fmt", "double", TODAY)
        errors = errors + edit(league, "win_points", 2, TODAY)
        errors = errors + edit(league, "season_start", date(2026, 8, 8), date(2026, 9, 1))
        errors = errors + edit(league, "season_end", date(2027, 3, 1), TODAY)
        errors = errors + edit(league, "promotion_places", 15, TODAY)
        self.assertEqual(len(errors), 9)

    def testOtherPointsAndPlayoff(self):
        league = make_league()
        errors = edit(league, "draw_points", 2, TODAY)
        errors = errors + edit(league, "loss_points", 1, TODAY)
        errors = errors + edit(league, "playoff_places", 4, TODAY)
        self.assertEqual((errors, league.draw_points, league.loss_points, league.playoff_places), ([], 2, 1, 4))


if __name__ == '__main__':
    unittest.main()
