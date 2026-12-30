import unittest
from datetime import date

from league.setup.JA_readiness_check import check_readiness


class Player:
    def __init__(self, player_id):
        self.id = player_id


class Stadium:
    def __init__(self):
        self.unavailable_dates = []


class Team:
    def __init__(self, name):
        self.name = name
        self.status = "ACTIVE"
        self.stadium = Stadium()
        self.partner = None
        self.players = [Player(name + "1"), Player(name + "2")]


class League:
    def __init__(self):
        self.teams = [Team("A"), Team("B"), Team("C"), Team("D")]
        self.fixtures = []
        self.derbies = ["A v B"]
        self.fmt = "single"
        self.start_date = date(2026, 8, 1)
        self.end_date = date(2027, 5, 1)
        self.registration_deadline = date(2026, 7, 20)
        self.window_start = date(2026, 6, 1)
        self.window_end = date(2026, 8, 31)


TODAY = date(2026, 7, 1)


def messages(league):
    return check_readiness(league, TODAY).messages


class TestReadinessCheck(unittest.TestCase):

    def testReady(self):
        self.assertEqual(check_readiness(League(), TODAY).status, "READY")

    def testTooFewTeams(self):
        league = League()
        league.teams.pop()
        self.assertIn("there are less than 4 active teams", messages(league))

    def testOddTeams(self):
        league = League()
        league.teams.append(Team("E"))
        self.assertIn("team is odd number", messages(league))

    def testMissingStadium(self):
        league = League()
        league.teams[0].stadium = None
        self.assertIn("team is missing stadiums", messages(league))

    def testInvalidSquad(self):
        league = League()
        league.teams[0].players = league.teams[1].players
        self.assertIn("squad is invalid", messages(league))

    def testFixturesExist(self):
        league = League()
        league.fixtures = ["A v B"]
        self.assertIn("fixtures already exist", messages(league))

    def testMissingDates(self):
        league = League()
        league.start_date = None
        self.assertIn("season dates are invalid", messages(league))

    def testNotEnoughWeekends(self):
        league = League()
        league.end_date = date(2026, 8, 10)
        self.assertIn("not enough weekends", messages(league))

    def testGroundShare(self):
        league = League()
        league.teams[0].partner = league.teams[1]
        self.assertIn("there are ground share pairs", messages(league))

    def testNoDerbies(self):
        league = League()
        league.derbies = []
        self.assertIn("no derbies found", messages(league))

    def testStadiumUnavailable(self):
        league = League()
        league.teams[0].stadium.unavailable_dates = [date(2026, 9, 5)]
        self.assertIn("stadium unavailable", messages(league))

    def testStatusWithWarnings(self):
        league = League()
        league.derbies = []
        self.assertEqual(check_readiness(league, TODAY).status, "READY_WITH_WARNINGS")

    def testStatusNotReady(self):
        league = League()
        league.fixtures = ["A v B"]
        self.assertEqual(check_readiness(league, TODAY).status, "NOT_READY")


if __name__ == '__main__':
    unittest.main()

    "user story validate squad needs to be completed first"