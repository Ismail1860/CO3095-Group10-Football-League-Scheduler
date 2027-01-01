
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

class TestValidateSquadConcolic(unittest.TestCase):


    def testRun1Seed(self):
        self.assertEqual(check_dates(None, None, None), [])

    def testRun2(self):
        self.assertEqual(check_dates(date(2026, 9, 1), None, None), [])

    def testRun3(self):
        self.assertIn(("registration is closed outside the transfer window", None),
                      check_dates(date(2026, 7, 1), None, None))

    def testRun4(self):
        self.assertEqual(check_dates(date(2026, 7, 1), date(2026, 7, 15), date(2026, 8, 31)), [])

    def testRun5(self):
        self.assertIn(("registration is closed outside the transfer window", None),
                      check_dates(date(2026, 7, 1), date(2026, 7, 15), date(2026, 7, 31)))

    def testRun6(self):
        self.assertIn(("registration is closed outside the transfer window", None),
                      check_dates(date(2026, 7, 1), date(2026, 8, 15), date(2026, 8, 31)))

if __name__ == '__main__':
    unittest.main()