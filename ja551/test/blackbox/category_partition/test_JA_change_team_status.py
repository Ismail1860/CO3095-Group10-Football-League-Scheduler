

import unittest
from datetime import date

from league.setup.JA_change_team_status import change_team_status


class Team:
    def __init__(self, name, status="ACTIVE"):
        self.name = name
        self.status = status
        self.suspension_end = None


class Match:
    def __init__(self, id, home, away, day):
        self.id = id
        self.home = home
        self.away = away
        self.date = day


class League:
    def __init__(self, status="ACTIVE"):
        self.teams = [Team("A", status), Team("B")]
        self.fixtures = [Match("M1", self.teams[0], self.teams[1], date(2026, 9, 10)),
                         Match("M2", self.teams[1], self.teams[0], date(2026, 9, 20))]
        self.start_date = date(2026, 8, 1)
        self.log = []


TODAY = date(2026, 9, 1)


def change(league, new_status, reason="fighting", end=date(2026, 10, 1), today=TODAY,
           confirmed=False, override=False):
    return change_team_status(league, league.teams[0], new_status, reason, end, today,
                              confirmed, override)


def suspended_league(until):
    league = League("SUSPENDED")
    league.teams[0].suspension_end = until
    return league




class TestChangeTeamStatusCategoryPartition(unittest.TestCase):

    def testFrame1(self):
        affected, errors = change_team_status(League(), None, "ACTIVE", None, None, TODAY)
        self.assertEqual(errors, ["team not found"])

    def testFrame2(self):
        self.assertIn("unknown status: BANNED", change(League(), "BANNED")[1])

    def testFrame3(self):
        self.assertIn("team already has this status", change(suspended_league(date(2026, 10, 1)), "SUSPENDED")[1])

    def testFrame4(self):
        self.assertIn("a withdrawn team cannot change status", change(League("WITHDRAWN"), "SUSPENDED")[1])

    def testFrame5(self):
        self.assertIn("a reason is needed to suspend a team", change(League(), "SUSPENDED", reason=None)[1])


    def testFrame6(self):
        self.assertIn("suspension end date must be after today", change(League(), "SUSPENDED", end=None)[1])


    def testFrame7(self):
        self.assertIn("suspension has not ended yet", change(suspended_league(date(2026, 12, 1)), "ACTIVE")[1])


    def testFrame8(self):
        self.assertIn("withdrawal must be confirmed by an administrator", change(League(), "WITHDRAWN")[1])

    def testFrame9(self):
        self.assertEqual(change(League(), "SUSPENDED")[1], [])

    def testFrame10(self):
        self.assertEqual(change(suspended_league(date(2026, 8, 20)), "ACTIVE")[1], [])

    def testFrame11(self):
        self.assertEqual(change(suspended_league(date(2026, 12, 1)), "ACTIVE", override=True)[1], [])


    def testFrame12(self):
        league = League()
        change(league, "WITHDRAWN", today=date(2026, 7, 1), confirmed=True)
        self.assertEqual(len(league.teams), 1)


    def testFrame13(self):
        league = League()
        change(league, "WITHDRAWN", confirmed=True)
        self.assertEqual(league.teams[0].status, "WITHDRAWN")

    def testFrame14(self):
        league = suspended_league(date(2026, 12, 1))
        change(league, "WITHDRAWN", today=date(2026, 7, 1), confirmed=True)
        self.assertEqual(len(league.teams), 1)

    def testFrame15(self):
        league = suspended_league(date(2026, 12, 1))
        change(league, "WITHDRAWN", confirmed=True)
        self.assertEqual(league.teams[0].status, "WITHDRAWN")


if __name__ == '__main__':
    unittest.main()
