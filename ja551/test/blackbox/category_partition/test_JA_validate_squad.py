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


TODAY = date(2026, 8, 1)


def check(players):
    return validate_squad(players, "T1", [], None, None, None, TODAY)


class TestValidateSquadCategoryPartition(unittest.TestCase):

    def testFrame1SquadTooSmall(self):
        players = good_squad()
        players.pop()
        self.assertIn(("squad contains under 18 players", None), check(players))

    def testFrame2SquadTooBig(self):
        players = good_squad()
        for number in range(19, 27):
            players.append(Player("P" + str(number), number, "DF"))
        self.assertIn(("squad contains over 25 players", None), check(players))

    def testFrame3OneGoalkeeper(self):
        players = good_squad()
        players[1].is_goalkeeper = False
        self.assertIn(("less than 2 goalkeepers", None), check(players))

    def testFrame4TooManyLoans(self):
        players = good_squad()
        for i in range(6):
            players[i].is_loan = True
        self.assertIn(("more than 5 loan players", None), check(players))

    def testFrame5DuplicateShirt(self):
        players = good_squad()
        players[5].shirt_number = 1
        self.assertIn(("shirt number currently used", "P6"), check(players))

    def testFrame6ShirtOutOfRange(self):
        players = good_squad()
        players[5].shirt_number = 100
        self.assertIn(("shirt number must be around 1 to 99", "P6"), check(players))

    def testFrame7UnderSixteen(self):
        players = good_squad()
        players[5].date_of_birth = date(2015, 1, 1)
        self.assertIn(("player is under 16", "P6"), check(players))

    def testFrame8RegisteredElsewhere(self):
        errors = validate_squad(good_squad(), "T1", ["P6"], None, None, None, TODAY)
        self.assertIn(("player is in other team", "P6"), errors)

    def testFrame9OutsideWindow(self):
        errors = validate_squad(good_squad(), "T1", [], date(2026, 7, 1),
                                date(2026, 9, 1), date(2026, 9, 30), TODAY)
        self.assertIn(("registration is closed outside the transfer window", None), errors)

    def testFrame10ValidBeforeDeadline(self):
        errors = validate_squad(good_squad(), "T1", [], date(2026, 9, 1),
                                None, None, TODAY)
        self.assertEqual(errors, [])

    def testFrame11ValidInsideWindow(self):
        errors = validate_squad(good_squad(), "T1", [], date(2026, 7, 1),
                                date(2026, 7, 15), date(2026, 8, 31), TODAY)
        self.assertEqual(errors, [])


if __name__ == '__main__':
    unittest.main()
