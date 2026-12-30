import unittest
from datetime import date

from league.setup.JA_create_league import create_league


START = date(2026, 8, 1)
END = date(2027, 5, 1)
NAMES = ["Old League"]


def get_errors(name, team_count, start, end, fmt, win, draw, loss):
    league, errors = create_league(name, team_count, start, end, fmt, win, draw, loss, NAMES)
    return errors


class TestCreateLeagueSymbolic(unittest.TestCase):

    def testPathP1(self):
        self.assertEqual(get_errors("Sunday League", 10, START, START, "single", 3, 1, 0),
                         ["start date must be before end date"])

    def testPathP2(self):
        self.assertEqual(get_errors("Sunday League", 10, START, END, "cup", 3, 1, 0),
                         ["fmt must be single or double"])

    def testPathP3(self):
        self.assertEqual(get_errors("Sunday League", 10, START, date(2026, 8, 15), "single", 3, 1, 0),
                         ["season is too short: needs at least 9 weeks"])

    def testPathP4(self):
        league, errors = create_league("Sunday League", 10, START, END, "single", 3, 1, 0, NAMES)
        self.assertEqual((errors, league.name), ([], "Sunday League"))

    def testPathP5(self):
        self.assertEqual(get_errors("Sunday League", 10, START, END, "single", 2, 2, 0),
                         ["a win must be worth more than a draw"])

    def testPathP6(self):
        self.assertEqual(get_errors("Sunday League", 10, START, END, "single", 3, 1, 2),
                         ["a loss must be 0 or worth less than a draw"])

    def testPathP7(self):
        self.assertEqual(get_errors("Sunday League", 10, START, END, "single", 4, 2, 1), [])


if __name__ == '__main__':
    unittest.main()