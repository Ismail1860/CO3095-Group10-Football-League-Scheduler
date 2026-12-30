
import unittest
from datetime import date

from league.setup.JA_create_league import create_league


START = date(2026, 8, 1)
END = date(2027, 5, 1)
NAMES = ["Old League"]


def get_errors(name, team_count, start, end, fmt, win, draw, loss):
    league, errors = create_league(name, team_count, start, end, fmt, win, draw, loss, NAMES)
    return errors


class TestCreateLeagueStatement(unittest.TestCase):

    def testValid(self):
        league, errors = create_league("Sunday League", 10, START, END, "single", 3, 1, 0, NAMES)
        self.assertEqual(errors, [])
        self.assertEqual(league.name, "Sunday League")

    def testSixErrors(self):
        self.assertEqual(len(get_errors("", 2, END, START, "triple", 1, 1, 2)), 6)

    def testOddDoubleTooShort(self):
        errors = get_errors("Old League", 25, START, date(2026, 9, 1), "double", 3, 1, 0)
        self.assertEqual(errors, ["name in use by another league",
                                  "there are more teams than the maximum",
                                  "season is too short: needs at least 50 weeks"])


if __name__ == '__main__':
    unittest.main()