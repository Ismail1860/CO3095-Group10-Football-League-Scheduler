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


class TestReadinessCheckSymbolic(unittest.TestCase):

    def testPathP1(self):
        self.assertEqual(check(League(4)).status, "READY")

    def testPathP2(self):
        self.assertEqual(check(League(2)).status, "NOT_READY")

    def testPathP3(self):
        self.assertEqual(check(League(5)).status, "READY_WITH_WARNINGS")

    def testPathP4(self):
        league = League(4)
        league.end_date = league.start_date
        self.assertIn("season dates are invalid", check(league).messages)

    def testPathP5(self):
        league = League(4)
        league.end_date = date(2026, 8, 15)
        self.assertIn("not enough weekends", check(league).messages)

    def testPathP6(self):
        league = League(4)
        league.teams[2].stadium.unavailable_dates.append(date(2026, 12, 26))
        self.assertIn("stadium unavailable", check(league).messages)

    def testPathP7(self):
        league = League(4)
        league.teams[3].stadium = None
        self.assertEqual(check(league).status, "NOT_READY")

    def testPathP8(self):
        league = League(4)
        league.teams[0].partner = league.teams[1]
        self.assertEqual(check(league).status, "READY_WITH_WARNINGS")


if __name__ == '__main__':
    unittest.main()
