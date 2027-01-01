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


class TestValidateSquadBranch(unittest.TestCase):

    def testSizeBelowTrue(self):
        self.assertIn(("squad contains under 18 players", None), check(squad_of(17)))

    def testSizeBothFalse(self):
        self.assertEqual(check(squad_of(18)), [])

    def testSizeAboveTrue(self):
        self.assertIn(("squad contains over 25 players", None), check(squad_of(26)))

    def testGoalkeepersBelowTrue(self):
        players = good_squad()
        players[1].is_goalkeeper = False
        self.assertIn(("less than 2 goalkeepers", None), check(players))

    def testLoansAboveTrue(self):
        players = good_squad()
        for i in range(6):
            players[i].is_loan = True
        self.assertIn(("more than 5 loan players", None), check(players))

    def testLoansAboveFalse(self):
        players = good_squad()
        for i in range(5):
            players[i].is_loan = True
        self.assertEqual(check(players), [])

    def testShirtSeenTrue(self):
        players = good_squad()
        players[5].shirt_number = 1
        self.assertIn(("shirt number currently used", "P6"), check(players))

    def testShirtBelowOneTrue(self):
        players = good_squad()
        players[5].shirt_number = 0
        self.assertIn(("shirt number must be around 1 to 99", "P6"), check(players))

    def testShirtAboveTrue(self):
        players = good_squad()
        players[5].shirt_number = 100
        self.assertIn(("shirt number must be around 1 to 99", "P6"), check(players))

    def testAgeTrue(self):
        players = good_squad()
        players[5].date_of_birth = date(2015, 1, 1)
        self.assertIn(("player is under 16", "P6"), check(players))

    def testOtherTeamTrue(self):
        errors = validate_squad(good_squad(), "T1", ["P6"], None, None, None, TODAY)
        self.assertIn(("player is in other team", "P6"), errors)

    def testDeadlineNone(self):
        self.assertEqual(check_dates(None, None, None), [])

    def testDeadlineNotPassed(self):
        self.assertEqual(check_dates(date(2026, 9, 1), None, None), [])

    def testWindowStartNone(self):
        self.assertIn(("registration is closed outside the transfer window", None),
                      check_dates(date(2026, 7, 1), None, date(2026, 8, 31)))

    def testWindowEndNone(self):
        self.assertIn(("registration is closed outside the transfer window", None),
                      check_dates(date(2026, 7, 1), date(2026, 7, 15), None))

    def testBeforeWindow(self):
        self.assertIn(("registration is closed outside the transfer window", None),
                      check_dates(date(2026, 7, 1), date(2026, 9, 1), date(2026, 9, 30)))

    def testAfterWindow(self):
        self.assertIn(("registration is closed outside the transfer window", None),
                      check_dates(date(2026, 7, 1), date(2026, 7, 1), date(2026, 7, 31)))

    def testInsideWindow(self):
        self.assertEqual(check_dates(date(2026, 7, 1), date(2026, 7, 15), date(2026, 8, 31)), [])


if __name__ == '__main__':
    unittest.main()
