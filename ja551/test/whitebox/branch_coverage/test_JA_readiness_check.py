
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
    def __init__(self, team_count):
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


def check(league):
    return check_readiness(league, TODAY)


class TestReadinessCheckBranch(unittest.TestCase):

    def testAllFalse(self):
        self.assertEqual(check(League(4)).status, "READY")

    def testNotActive(self):
        league = League(4)
        league.teams[0].status = "SUSPENDED"
        self.assertIn("there are less than 4 active teams", check(league).messages)


    def testNoStadiumTrue(self):
        league = League(4)
        league.teams[0].stadium = None
        self.assertIn("team is missing stadiums", check(league).messages)

    def testPartnerTrue(self):
        league = League(4)
        league.teams[0].partner = league.teams[1]
        self.assertIn("there are ground share pairs", check(league).messages)

    def testSquadTrue(self):
        league = League(4)
        league.teams[0].players.pop()
        self.assertIn("squad is invalid", check(league).messages)

    def testOddTrue(self):
        self.assertIn("team is odd number", check(League(5)).messages)


    def testFixturesTrue(self):
        league = League(4)
        league.fixtures.append("T0 v T1")
        self.assertIn("fixtures already exist", check(league).messages)

    def testStartNoneTrue(self):
        league = League(4)
        league.start_date = None
        self.assertIn("season dates are invalid", check(league).messages)

    def testEndBeforeStartTrue(self):
        league = League(4)
        league.end_date = date(2026, 7, 1)
        self.assertIn("season dates are invalid", check(league).messages)

    def testOddDoubleShortTrue(self):
        league = League(5)
        league.fmt = "double"
        league.end_date = date(2026, 8, 29)
        self.assertIn("not enough weekends", check(league).messages)

    def testUnavailableDays(self):
        league = League(4)
        league.teams[0].stadium = None
        league.teams[1].stadium.unavailable_dates.append(date(2026, 9, 5))
        league.teams[1].stadium.unavailable_dates.append(date(2026, 7, 5))
        self.assertEqual(check(league).messages.count("stadium unavailable"), 1)

    def testNoDerbiesTrue(self):
        league = League(4)
        league.derbies = []
        self.assertEqual(check(league).status, "READY_WITH_WARNINGS")

if __name__ == '__main__':
    unittest.main()
