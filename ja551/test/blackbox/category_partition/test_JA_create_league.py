import unittest
from datetime import date

from league.setup.JA_create_league import create_league


START = date(2026, 8, 1)
END = date(2027, 5, 1)


def errors_for(name="Sunday League", team_count=10, start=START, end=END, fmt="single",
               win=3, draw=1, loss=0, existing=None):
    if existing is None:
        existing = ["Old League"]
    league, errors = create_league(name, team_count, start, end, fmt, win, draw, loss, existing)
    return errors


class TestCreateLeagueCategoryPartition(unittest.TestCase):

    def testFrame1(self):
        self.assertIn("name must not be empty", errors_for(name=""))

    def testFrame2(self):
        self.assertIn("name in use by another league", errors_for(name="Old League"))

    def testFrame3(self):
        self.assertIn("there are less teams than the minimum", errors_for(team_count=3))

    def testFrame4(self):
        self.assertIn("there are more teams than the maximum", errors_for(team_count=25))

    def testFrame5(self):
        self.assertIn("fmt must be single or double", errors_for(fmt="league"))

    def testFrame6(self):
        self.assertIn("start date must be before end date", errors_for(end=START))

    def testFrame7(self):
        self.assertIn("season is too short: needs at least 9 weeks", errors_for(end=date(2026, 8, 15)))

    def testFrame8(self):
        self.assertIn("a win must be worth more than a draw", errors_for(win=1, draw=2))

    def testFrame9(self):
        self.assertIn("a loss must be 0 or worth less than a draw", errors_for(win=3, draw=1, loss=1))

    def testFrame10(self):
        self.assertEqual(errors_for(fmt="single", loss=0), [])

    def testFrame11(self):
        self.assertEqual(errors_for(fmt="single", win=4, draw=2, loss=1), [])

    def testFrame12(self):
        self.assertEqual(errors_for(fmt="double", loss=0), [])

    def testFrame13(self):
        self.assertEqual(errors_for(fmt="double", win=4, draw=2, loss=1), [])


if __name__ == '__main__':
    unittest.main()