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


class TestCreateLeagueEP(unittest.TestCase):

    def testValid(self):
        self.assertEqual(errors_for(), [])

    def testValidDouble(self):
        self.assertEqual(errors_for(fmt="double"), [])

    def testEmptyName(self):
        self.assertIn("name must not be empty", errors_for(name="   "))

    def testNameInUse(self):
        self.assertIn("name in use by another league", errors_for(name="Old League"))

    def testTooFewTeams(self):
        self.assertIn("there are less teams than the minimum", errors_for(team_count=2))

    def testTooManyTeams(self):
        self.assertIn("there are more teams than the maximum", errors_for(team_count=30))

    def testEndBeforeStart(self):
        self.assertIn("start date must be before end date", errors_for(end=date(2026, 7, 1)))

    def testSeasonTooShort(self):
        self.assertIn("season is too short: needs at least 9 weeks", errors_for(end=date(2026, 9, 1)))

    def testBadFormat(self):
        self.assertIn("fmt must be single or double", errors_for(fmt="triple"))

    def testWinNotMoreThanDraw(self):
        self.assertIn("a win must be worth more than a draw", errors_for(win=1, draw=1))

    def testLossBelowDraw(self):
        self.assertEqual(errors_for(win=4, draw=2, loss=1), [])

    def testLossAboveDraw(self):
        self.assertIn("a loss must be 0 or worth less than a draw", errors_for(loss=2))

    def testErrorsTogether(self):
        self.assertEqual(len(errors_for(name="", team_count=2)), 2)


if __name__ == '__main__':
    unittest.main()
