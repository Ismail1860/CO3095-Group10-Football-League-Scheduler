import unittest
from datetime import date

from league.setup.JA_readiness_check import check_readiness


class Player:
    def __init__(self, player_id, shirt_number, position):
        self.id = player_id
        self.shirt_number = shirt_number
        self.position = position
        self.on_loan = False
        self.date_of_birth = date(2000, 1, 1)


class Stadium:
    def __init__(self):
        self.unavailable_dates = []


class Team:

    def __init__(self, name):
        self.id = name
        self.name = name
        self.status = "ACTIVE"
        self.stadium = Stadium()
        self.partner = None
        self.players = []
        for number in range(1, 19):
            position = "DF"
            if number <= 2:
                position = "GK"
            self.players.append(Player(name + str(number), number, position))


class League:
    def __init__(self, team_count=4):
        self.teams = []
        for number in range(team_count):
            self.teams.append(Team("T" + str(number)))
        self.fixtures = []
        self.derbies = ["T0 v T1"]
        self.fmt = "single"
        self.start_date = date(2026, 8, 1)
        self.end_date = date(2027, 5, 1)
        self.registration_deadline = date(2026, 7, 20)
        self.window_start = date(2026, 6, 1)
        self.window_end = date(2026, 8, 31)


TODAY = date(2026, 7, 1)


def status(league):
    return check_readiness(league, TODAY).status


def messages(league):
    return check_readiness(league, TODAY).messages


class TestReadinessCheckEP(unittest.TestCase):

    def testReady(self):
        self.assertEqual(status(League()), "READY")

    def testTooFewTeams(self):
        league = League(2)
        self.assertEqual((("there are less than 4 active teams" in messages(league)), status(league)), (True, "NOT_READY"))

    def testOddTeams(self):
        league = League(5)
        self.assertEqual((("team is odd number" in messages(league)), status(league)), (True, "READY_WITH_WARNINGS"))

    def testMissingStadium(self):
        league = League()
        league.teams[0].stadium = None
        self.assertIn("team is missing stadiums", messages(league))

    def testInvalidSquad(self):
        league = League()
        league.teams[0].players.pop()
        self.assertIn("squad is invalid", messages(league))

    def testFixturesExist(self):
        league = League()
        league.fixtures = ["T0 v T1"]
        self.assertIn("fixtures already exist", messages(league))

    def testNoEndDate(self):
        league = League()
        league.end_date = None
        self.assertIn("season dates are invalid", messages(league))

    def testEndBeforeStart(self):
        league = League()
        league.end_date = date(2026, 7, 1)
        self.assertIn("season dates are invalid", messages(league))

    def testNotEnoughWeekends(self):
        league = League()
        league.end_date = date(2026, 8, 15)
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
        league.teams[0].stadium.unavailable_dates = [date(2026, 9, 1)]
        self.assertIn("stadium unavailable", messages(league))


if __name__ == '__main__':
    unittest.main()