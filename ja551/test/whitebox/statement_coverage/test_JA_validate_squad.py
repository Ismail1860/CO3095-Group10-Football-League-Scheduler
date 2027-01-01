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


class TestValidateSquadStatement(unittest.TestCase):

    def testAllValid(self):
        self.assertEqual(check(good_squad()), [])

    def testTooManyPlayers(self):
        self.assertIn(("squad contains over 25 players", None), check(squad_of(26)))

    def testEverythingWrong(self):
        players = good_squad()
        players.pop()
        players[1].is_goalkeeper = False
        for i in range(6):
            players[i].is_loan = True
        players[5].shirt_number = 1
        players[6].shirt_number = 100
        players[7].date_of_birth = date(2015, 1, 1)
        errors = validate_squad(players, "T1", ["P9"], date(2026, 7, 1),
                                date(2026, 9, 1), date(2026, 9, 30), TODAY)
        self.assertEqual(len(errors), 8)


if __name__ == '__main__':
    unittest.main()

