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


class TestValidateSquadSymbolic(unittest.TestCase):

    def testPathN1(self):
        self.assertIn(("squad contains under 18 players", None), check(squad_of(17)))

    def testPathN2(self):
        self.assertEqual(check(squad_of(20)), [])

    def testPathN3(self):
        self.assertIn(("squad contains over 25 players", None), check(squad_of(26)))

    def testPathP1(self):
        self.assertEqual(check_dates(None, None, None), [])

    def testPathP2(self):
        self.assertEqual(check_dates(date(2026, 8, 1), None, None), [])

    def testPathP3(self):
        self.assertIn(("registration is closed outside the transfer window", None),
                      check_dates(date(2026, 7, 1), None, None))

    def testPathP4(self):
        self.assertIn(("registration is closed outside the transfer window", None),
                      check_dates(date(2026, 7, 1), date(2026, 8, 2), date(2026, 8, 31)))

    def testPathP5(self):
        self.assertIn(("registration is closed outside the transfer window", None),
                      check_dates(date(2026, 7, 1), date(2026, 7, 1), date(2026, 7, 31)))

    def testPathP6(self):
        self.assertEqual(check_dates(date(2026, 7, 1), date(2026, 8, 1), date(2026, 8, 1)), [])


if __name__ == '__main__':
    unittest.main()
