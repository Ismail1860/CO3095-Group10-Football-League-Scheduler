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


class TestReadinessCheckStatement(unittest.TestCase):

    def testReady(self):
        self.assertEqual(check(League(4)).status, "READY")

    def testEverythingWrong(self):
        league = League(3)
        league.teams[0].stadium = None
        league.teams[1].partner = league.teams[2]
        league.teams[2].players.pop()
        league.teams[2].stadium.unavailable_dates.append(date(2026, 8, 3))
        league.fixtures.append("T1 v T2")
        league.derbies = []
        league.fmt = "double"
        league.end_date = date(2026, 8, 8)
        result = check(league)
        self.assertEqual((result.status, len(result.messages)), ("NOT_READY", 9))

    def testNoEndDate(self):
        league = League(4)
        league.end_date = None
        self.assertIn("season dates are invalid", check(league).messages)


if __name__ == '__main__':
    unittest.main()