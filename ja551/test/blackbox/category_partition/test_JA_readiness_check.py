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



class TestReadinessCheckCategoryPartition(unittest.TestCase):

    def testFrame1(self):
        self.assertEqual(status(League(3)), "NOT_READY")


    def testFrame2(self):
        league = League()
        league.teams[2].stadium = None
        self.assertIn("team is missing stadiums", messages(league))

    def testFrame3(self):
        league = League()
        league.teams[1].players[1].position = "DF"
        self.assertIn("squad is invalid", messages(league))

    def testFrame4(self):
        league = League()
        league.fixtures = ["T2 v T3"]
        self.assertIn("fixtures already exist", messages(league))

    def testFrame5(self):
        league = League()
        league.start_date = None
        self.assertIn("season dates are invalid", messages(league))

    def testFrame6(self):
        league = League()
        league.end_date = date(2026, 8, 8)
        self.assertIn("not enough weekends", messages(league))

    def testFrame7(self):
        league = League()
        league.teams[0].partner = league.teams[1]
        self.assertEqual(status(league), "READY_WITH_WARNINGS")

    def testFrame8(self):
        league = League()
        league.derbies = []
        self.assertEqual(status(league), "READY_WITH_WARNINGS")

    def testFrame9(self):
        league = League()
        league.teams[3].stadium.unavailable_dates = [date(2026, 10, 3)]
        self.assertEqual(status(league), "READY_WITH_WARNINGS")

    def testFrame10(self):
        self.assertEqual(status(League(6)), "READY")

    def testFrame11(self):
        self.assertEqual(status(League(5)), "READY_WITH_WARNINGS")


if __name__ == '__main__':
    unittest.main()