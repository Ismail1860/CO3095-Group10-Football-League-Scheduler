
import unittest
from datetime import date

from league.setup.JA_create_league import create_league


START = date(2026, 8, 1)
END = date(2027, 5, 1)
NAMES = ["Old League"]


def get_errors(name, team_count, start, end, fmt, win, draw, loss):
    league, errors = create_league(name, team_count, start, end, fmt, win, draw, loss, NAMES)
    return errors


class TestCreateLeagueBranch(unittest.TestCase):

    def testAllFalse(self):
        self.assertEqual(get_errors("Sunday League", 10, START, END, "single", 3, 1, 0), [])

    def testNameEmptyTrue(self):
        self.assertIn("name must not be empty", get_errors("", 10, START, END, "single", 3, 1, 0))

    def testNameInUseTrue(self):
        self.assertIn("name in use by another league", get_errors("Old League", 10, START, END, "single", 3, 1, 0))

    def testBelowMinTrue(self):
        self.assertIn("there are less teams than the minimum", get_errors("Sunday League", 3, START, END, "single", 3, 1, 0))

    def testAboveMaxTrue(self):
        self.assertIn("there are more teams than the maximum", get_errors("Sunday League", 25, START, END, "single", 3, 1, 0))

    def testFormatTrue(self):
        self.assertIn("fmt must be single or double", get_errors("Sunday League", 10, START, END, "triple", 3, 1, 0))

    def testDatesTrue(self):
        self.assertIn("start date must be before end date", get_errors("Sunday League", 10, START, START, "single", 3, 1, 0))

    def testSeasonCheckSkipped(self):
        errors = get_errors("Sunday League", 10, START, date(2026, 8, 8), "triple", 3, 1, 0)
        self.assertEqual(errors, ["fmt must be single or double"])

    def testOddDoubleShortTrue(self):
        self.assertIn("season is too short: needs at least 10 weeks",
                      get_errors("Sunday League", 5, START, date(2026, 8, 15), "double", 3, 1, 0))


    def testEvenSingleShortTrue(self):
        self.assertIn("season is too short: needs at least 9 weeks",
                      get_errors("Sunday League", 10, START, date(2026, 8, 15), "single", 3, 1, 0))

    def testWinTrue(self):
        self.assertIn("a win must be worth more than a draw", get_errors("Sunday League", 10, START, END, "single", 1, 1, 0))

    def testLossTrueTrue(self):
        self.assertIn("a loss must be 0 or worth less than a draw", get_errors("Sunday League", 10, START, END, "single", 3, 1, 1))

    def testLossTrueFalse(self):
        self.assertEqual(get_errors("Sunday League", 10, START, END, "single", 4, 2, 1), [])


if __name__ == '__main__':
    unittest.main()