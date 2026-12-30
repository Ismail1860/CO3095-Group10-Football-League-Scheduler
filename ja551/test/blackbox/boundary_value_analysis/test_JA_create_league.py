import unittest
from datetime import date

from league.setup.JA_create_league import create_league


START = date(2026, 8, 1)
END = date(2027, 5, 1)
NAMES = ["Old League"]


def get_errors(name, team_count, start, end, fmt, win, draw, loss):
    league, errors = create_league(name, team_count, start, end, fmt, win, draw, loss, NAMES)
    return errors


class TestCreateLeagueBVA(unittest.TestCase):

    def testNameEmpty(self):
        self.assertIn("name must not be empty", get_errors("", 10, START, END, "single", 3, 1, 0))

    def testNameOneLetter(self):
        self.assertEqual(get_errors("A", 10, START, END, "single", 3, 1, 0), [])

    def testThreeTeams(self):
        self.assertIn("there are less teams than the minimum", get_errors("Sunday League", 3, START, END, "single", 3, 1, 0))

    def testFourTeams(self):
        self.assertEqual(get_errors("Sunday League", 4, START, END, "single", 3, 1, 0), [])

    def testFiveTeams(self):
        self.assertEqual(get_errors("Sunday League", 5, START, END, "single", 3, 1, 0), [])

    def testTwentyThreeTeams(self):
        self.assertEqual(get_errors("Sunday League", 23, START, END, "single", 3, 1, 0), [])

    def testTwentyFourTeams(self):
        self.assertEqual(get_errors("Sunday League", 24, START, END, "single", 3, 1, 0), [])

    def testTwentyFiveTeams(self):
        self.assertIn("there are more teams than the maximum", get_errors("Sunday League", 25, START, END, "single", 3, 1, 0))

    def testEndSameDay(self):
        self.assertIn("start date must be before end date", get_errors("Sunday League", 10, START, START, "single", 3, 1, 0))

    def testEndDayBefore(self):
        self.assertIn("start date must be before end date",
                      get_errors("Sunday League", 10, START, date(2026, 7, 31), "single", 3, 1, 0))

    def testEndDayAfter(self):
        self.assertEqual(get_errors("Sunday League", 10, START, date(2026, 8, 2), "single", 3, 1, 0),
                         ["season is too short: needs at least 9 weeks"])

    def testSeasonEightWeeks(self):
        self.assertIn("season is too short: needs at least 9 weeks",
                      get_errors("Sunday League", 10, START, date(2026, 10, 2), "single", 3, 1, 0))

    def testSeasonNineWeeks(self):
        self.assertEqual(get_errors("Sunday League", 10, START, date(2026, 10, 3), "single", 3, 1, 0), [])

    def testSeasonTenWeeks(self):
        self.assertEqual(get_errors("Sunday League", 10, START, date(2026, 10, 10), "single", 3, 1, 0), [])

    def testWinEqualsDraw(self):
        self.assertIn("a win must be worth more than a draw", get_errors("Sunday League", 10, START, END, "single", 1, 1, 0))

    def testWinOneMoreThanDraw(self):
        self.assertEqual(get_errors("Sunday League", 10, START, END, "single", 2, 1, 0), [])

    def testWinOneLessThanDraw(self):
        self.assertIn("a win must be worth more than a draw", get_errors("Sunday League", 10, START, END, "single", 1, 2, 0))

    def testLossZero(self):
        self.assertEqual(get_errors("Sunday League", 10, START, END, "single", 4, 2, 0), [])

    def testLossOneLessThanDraw(self):
        self.assertEqual(get_errors("Sunday League", 10, START, END, "single", 4, 2, 1), [])

    def testLossEqualsDraw(self):
        self.assertIn("a loss must be 0 or worth less than a draw", get_errors("Sunday League", 10, START, END, "single", 4, 2, 2))

    def testLossOneMoreThanDraw(self):
        self.assertIn("a loss must be 0 or worth less than a draw", get_errors("Sunday League", 10, START, END, "single", 4, 2, 3))


if __name__ == '__main__':
    unittest.main()