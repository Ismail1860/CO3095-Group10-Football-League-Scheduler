import unittest
from datetime import date

from league.setup.JA_create_league import create_league


START = date(2026, 8, 1)
END = date(2027, 5, 1)
NAMES = ["Old League"]


def get_errors(name, team_count, start, end, fmt, win, draw, loss):
    league, errors = create_league(name, team_count, start, end, fmt, win, draw, loss, NAMES)
    return errors


class TestCreateLeaguePath(unittest.TestCase):

    def testPath1(self):
        self.assertEqual(get_errors("Sunday League", 10, START, END, "single", 3, 1, 0), [])

    def testPath2(self):
        self.assertEqual(get_errors("Sunday League", 9, START, END, "double", 4, 2, 1), [])

    def testPath3(self):
        self.assertEqual(get_errors("Sunday League", 10, END, START, "single", 3, 1, 0),
                         ["start date must be before end date"])

    def testPath4(self):
        self.assertEqual(get_errors("Sunday League", 10, START, END, "triple", 3, 1, 0),
                         ["fmt must be single or double"])

    def testPath5(self):
        self.assertEqual(get_errors("Sunday League", 10, START, date(2026, 8, 15), "single", 3, 1, 0),
                         ["season is too short: needs at least 9 weeks"])

    def testPath6(self):
        self.assertEqual(get_errors("", 10, START, END, "single", 3, 1, 0), ["name must not be empty"])

    def testPath7(self):
        self.assertEqual(get_errors("Sunday League", 10, START, END, "single", 1, 1, 1),
                         ["a win must be worth more than a draw",
                          "a loss must be 0 or worth less than a draw"])

    def testPath8(self):
        self.assertEqual(get_errors("Sunday League", 3, START, END, "single", 3, 1, 0),
                         ["there are less teams than the minimum"])


if __name__ == '__main__':
    unittest.main()