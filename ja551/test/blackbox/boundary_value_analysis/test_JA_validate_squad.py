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


class TestValidateSquad(unittest.TestCase):

    def testValidSquad(self):
        self.assertEqual(check(good_squad()), [])

    def testSeventeenPlayers(self):
        players = good_squad()
        players.pop()
        self.assertIn(("squad contains under 18 players", None), check(players))

    def testTwentyFivePlayers(self):
        players = good_squad()
        for number in range(19, 26):
            players.append(Player("P" + str(number), number, "DF"))
        self.assertEqual(check(players), [])

    def testTwentySixPlayers(self):
        players = good_squad()
        for number in range(19, 27):
            players.append(Player("P" + str(number), number, "DF"))
        self.assertIn(("squad contains over 25 players", None), check(players))

    def testOneGoalkeeper(self):
        players = good_squad()
        players[1].is_goalkeeper = False
        self.assertIn(("less than 2 goalkeepers", None), check(players))

    def testFiveLoans(self):
        players = good_squad()
        for i in range(5):
            players[i].is_loan = True
        self.assertEqual(check(players), [])

    def testSixLoans(self):
        players = good_squad()
        for i in range(6):
            players[i].is_loan = True
        self.assertIn(("more than 5 loan players", None), check(players))

    def testDuplicateShirt(self):
        players = good_squad()
        players[5].shirt_number = 1
        self.assertIn(("shirt number currently used", "P6"), check(players))

    def testShirtZero(self):
        players = good_squad()
        players[5].shirt_number = 0
        self.assertIn(("shirt number must be around 1 to 99", "P6"), check(players))

    def testShirtHundred(self):
        players = good_squad()
        players[5].shirt_number = 100
        self.assertIn(("shirt number must be around 1 to 99", "P6"), check(players))

    def testShirtNinetyNine(self):
        players = good_squad()
        players[5].shirt_number = 99
        self.assertEqual(check(players), [])

    def testUnderSixteen(self):
        players = good_squad()
        players[5].date_of_birth = date(2015, 1, 1)
        self.assertIn(("player is under 16", "P6"), check(players))

    def testOtherTeamPlayer(self):
        errors = validate_squad(good_squad(), "T1", ["P6"], None, None, None, TODAY)
        self.assertIn(("player is in other team", "P6"), errors)

    def testAfterDeadlineInWindow(self):
        errors = validate_squad(good_squad(), "T1", [], date(2026, 7, 1),
                                date(2026, 7, 15), date(2026, 8, 31), TODAY)
        self.assertEqual(errors, [])

    def testAfterDeadlineOutsideWindow(self):
        errors = validate_squad(good_squad(), "T1", [], date(2026, 7, 1),
                                date(2026, 9, 1), date(2026, 9, 30), TODAY)
        self.assertIn(("registration is closed outside the transfer window", None), errors)


if __name__ == '__main__':
    unittest.main()
