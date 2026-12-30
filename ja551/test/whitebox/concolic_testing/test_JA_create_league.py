import unittest
from datetime import date

from league.setup.JA_create_league import create_league


START = date(2026, 8, 1)
END = date(2027, 5, 1)
NAMES = ["Old League"]


def get_errors(name, team_count, start, end, fmt, win, draw, loss):
    league, errors = create_league(name, team_count, start, end, fmt, win, draw, loss, NAMES)
    return errors

class TestCreateLeagueConcolic(unittest.TestCase):

    def testRun1(self):
        self.assertEqual(get_errors("Sunday League", 10, START, END, "single", 3, 1, 0), [])

    def testRun2(self):
        self.assertEqual(get_errors("Sunday League", 10, START, date(2026, 8, 15), "single", 3, 1, 0),
                         ["season is too short: needs at least 9 weeks"])

    def testRun3(self):
        self.assertEqual(get_errors("Sunday League", 10, START, date(2026, 8, 15), "cup", 3, 1, 0),
                         ["fmt must be single or double"])

    def testRun4(self):
        self.assertEqual(get_errors("Sunday League", 10, START, START, "single", 3, 1, 0),
                         ["start date must be before end date"])

    def testRun5(self):
        self.assertEqual(get_errors("Sunday League", 10, START, END, "single", 3, 1, 1),
                         ["a loss must be 0 or worth less than a draw"])

    def testRun6(self):
        self.assertEqual(get_errors("Sunday League", 10, START, END, "single", 4, 2, 1), [])

    def testRun7(self):
        self.assertEqual(get_errors("Sunday League", 10, START, END, "single", 2, 2, 0),
                         ["a win must be worth more than a draw"])


if __name__ == '__main__':
    unittest.main()
