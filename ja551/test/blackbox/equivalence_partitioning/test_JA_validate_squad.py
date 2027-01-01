import unittest
from datetime import date

from league.setup.JA_validate_squad import validate_squad


class Player:
    def __init__(self, id, shirt_number, position):
        self.player_id = id
        self.shirt_number = shirt_number
        self.is_goalkeeper = position == "GK"
        self.is_loan = False
        self.date_of_birth = date(2000, 1, 1)


def good_squad():
    players = []
    for number in range(1, 19):
        players.append(Player("P" + str(number), number, "DF"))
    players[0].is_goalkeeper = True
    players[1].is_goalkeeper = True
    return players


def squad_of(size):
    players = []
    for number in range(1, size + 1):
        players.append(Player("P" + str(number), number, "DF"))
    if size > 0:
        players[0].is_goalkeeper = True
    if size > 1:
        players[1].is_goalkeeper = True
    return players


TODAY = date(2026, 8, 1)


def check(players):
    return validate_squad(players, "T1", [], None, None, None, TODAY)


def check_dates(deadline, start, end):
    return validate_squad(good_squad(), "T1", [], deadline, start, end, TODAY)


class TestValidateSquadEP(unittest.TestCase):

    def testValidSquad(self):
        self.assertEqual(check(good_squad()), [])

    def testTenPlayers(self):
        self.assertIn(("squad contains under 18 players", None), check(squad_of(10)))

    def testThirtyPlayers(self):
        self.assertIn(("squad contains over 25 players", None), check(squad_of(30)))

    def testNoGoalkeepers(self):
        players = good_squad()
        players[0].is_goalkeeper = False
        players[1].is_goalkeeper = False
        self.assertIn(("less than 2 goalkeepers", None), check(players))

    def testEightLoans(self):
        players = good_squad()
        for i in range(8):
            players[i].is_loan = True
        self.assertIn(("more than 5 loan players", None), check(players))

    def testDuplicateShirt(self):
        players = good_squad()
        players[5].shirt_number = 1
        self.assertIn(("shirt number currently used", "P6"), check(players))

    def testNegativeShirt(self):
        players = good_squad()
        players[5].shirt_number = -5
        self.assertIn(("shirt number must be around 1 to 99", "P6"), check(players))

    def testLargeShirt(self):
        players = good_squad()
        players[5].shirt_number = 150
        self.assertIn(("shirt number must be around 1 to 99", "P6"), check(players))

    def testTwelveYearOld(self):
        players = good_squad()
        players[5].date_of_birth = date(2014, 5, 5)
        self.assertIn(("player is under 16", "P6"), check(players))

    def testPlayerInOtherTeam(self):
        errors = validate_squad(good_squad(), "T1", ["P6"], None, None, None, TODAY)
        self.assertIn(("player is in other team", "P6"), errors)

    def testNoDeadline(self):
        self.assertEqual(check_dates(None, None, None), [])

    def testBeforeDeadline(self):
        self.assertEqual(check_dates(date(2026, 9, 1), None, None), [])

    def testInsideWindow(self):
        self.assertEqual(check_dates(date(2026, 7, 1), date(2026, 7, 15), date(2026, 8, 31)), [])

    def testNoWindow(self):
        self.assertIn(("registration is closed outside the transfer window", None),
                      check_dates(date(2026, 7, 1), None, None))

    def testOutsideWindow(self):
        self.assertIn(("registration is closed outside the transfer window", None),
                      check_dates(date(2026, 7, 1), date(2026, 9, 1), date(2026, 9, 30)))


if __name__ == '__main__':
    unittest.main()
