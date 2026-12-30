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


class TestChangeTeamStatusEP(unittest.TestCase):

    def testNoTeam(self):
        affected, errors = change_team_status(League(), None, "SUSPENDED", "x", None, TODAY)
        self.assertEqual(errors, ["team not found"])

    def testUnknownStatus(self):
        self.assertIn("unknown status: RELEGATED", change(League(), "RELEGATED")[1])

    def testSameStatus(self):
        self.assertIn("team already has this status", change(League(), "ACTIVE")[1])

    def testNoReason(self):
        self.assertIn("a reason is needed to suspend a team", change(League(), "SUSPENDED", reason="")[1])

    def testEndInPast(self):
        self.assertIn("suspension end date must be after today",
                      change(League(), "SUSPENDED", end=date(2026, 8, 1))[1])

    def testValidSuspend(self):
        league = League()
        affected, errors = change(league, "SUSPENDED")
        self.assertEqual((errors, league.teams[0].status), ([], "SUSPENDED"))

    def testReactivateEarly(self):
        self.assertIn("suspension has not ended yet", change(suspended_league(date(2026, 10, 1)), "ACTIVE")[1])

    def testReactivateOverride(self):
        self.assertEqual(change(suspended_league(date(2026, 10, 1)), "ACTIVE", override=True)[1], [])

    def testReactivateAfterEnd(self):
        self.assertEqual(change(suspended_league(date(2026, 8, 15)), "ACTIVE")[1], [])


    def testWithdrawNotConfirmed(self):
        self.assertIn("withdrawal must be confirmed by an administrator", change(League(), "WITHDRAWN")[1])

    def testFromWithdrawn(self):
        self.assertIn("a withdrawn team cannot change status", change(League("WITHDRAWN"), "ACTIVE")[1])


    def testWithdrawBeforeSeason(self):
        league = League()
        change(league, "WITHDRAWN", today=date(2026, 7, 1), confirmed=True)
        self.assertEqual(len(league.teams), 1)

    def testLogged(self):
        league = League()
        change(league, "SUSPENDED")
        self.assertEqual(league.log, [(TODAY, "A", "ACTIVE", "SUSPENDED", "fighting")])

    def testAffectedFixtures(self):
        affected, errors = change(League(), "WITHDRAWN", confirmed=True)
        self.assertEqual(affected, ["M1", "M2"])


if __name__ == '__main__':
    unittest.main()

