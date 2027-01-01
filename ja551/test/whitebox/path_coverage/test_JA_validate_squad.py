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


class TestValidateSquadPath(unittest.TestCase):

    def testLoopZeroTimes(self):
        self.assertEqual(check([]), [("squad contains under 18 players", None),
                                     ("less than 2 goalkeepers", None)])

    def testLoopOneTime(self):
        players = [Player("P1", 1, "GK")]
        self.assertEqual(check(players), [("squad contains under 18 players", None),
                                          ("less than 2 goalkeepers", None)])

    def testLoopManyTimesValid(self):
        self.assertEqual(check(good_squad()), [])

    def testTooBigAndLoans(self):
        players = squad_of(26)
        for i in range(6):
            players[i].is_loan = True
        self.assertEqual(check(players), [("squad contains over 25 players", None),
                                          ("more than 5 loan players", None)])

    def testOnePlayerManyErrors(self):
        players = good_squad()
        players[5].shirt_number = 0
        players[6].shirt_number = 0
        players[6].date_of_birth = date(2015, 1, 1)
        errors = validate_squad(players, "T1", ["P7"], None, None, None, TODAY)
        self.assertEqual(errors, [("shirt number must be around 1 to 99", "P6"),
                                  ("shirt number currently used", "P7"),
                                  ("shirt number must be around 1 to 99", "P7"),
                                  ("player is under 16", "P7"),
                                  ("player is in other team", "P7")])

    def testDeadlinePassedInsideWindow(self):
        self.assertEqual(check_dates(date(2026, 7, 1), date(2026, 7, 15), date(2026, 8, 31)), [])

    def testDeadlinePassedOutsideWindow(self):
        self.assertEqual(check_dates(date(2026, 7, 1), date(2026, 9, 1), date(2026, 9, 30)),
                         [("registration is closed outside the transfer window", None)])


if __name__ == '__main__':
    unittest.main()