import unittest
from datetime import date

from league.setup.JA_change_team_status import change_team_status


class Team:
    def __init__(self, name, status):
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
    def __init__(self, status):
        self.teams = [Team("A", status), Team("B", "ACTIVE"), Team("C", "ACTIVE")]
        self.fixtures = [Match("M1", self.teams[0], self.teams[1], date(2026, 9, 10)),
                         Match("M2", self.teams[1], self.teams[0], date(2026, 9, 20)),
                         Match("M3", self.teams[1], self.teams[2], date(2026, 9, 25))]
        self.start_date = date(2026, 8, 1)
        self.log = []


TODAY = date(2026, 9, 1)
LATER = date(2026, 10, 1)


def suspended_until(day):
    league = League("SUSPENDED")
    league.teams[0].suspension_end = day
    return league


def run(league, new_status, reason, end, today, confirmed, override):
    return change_team_status(league, league.teams[0], new_status, reason, end, today,
                              confirmed, override)


class TestChangeTeamStatusStatement(unittest.TestCase):

    def testNoTeam(self):
        affected, errors = change_team_status(League("ACTIVE"), None, "ACTIVE", None, None, TODAY, False, False)
        self.assertEqual(errors, ["team not found"])

    def testUnknownFromWithdrawn(self):
        self.assertEqual(len(run(League("WITHDRAWN"), "BANNED", "x", LATER, TODAY, False, False)[1]), 2)

    def testSameStatus(self):
        self.assertEqual(run(League("ACTIVE"), "ACTIVE", "x", LATER, TODAY, False, False)[1],
                         ["team already has this status"])

    def testSuspendBad(self):
        self.assertEqual(len(run(League("ACTIVE"), "SUSPENDED", None, None, TODAY, False, False)[1]), 2)

    def testSuspend(self):
        league = League("ACTIVE")
        affected, errors = run(league, "SUSPENDED", "fighting", LATER, TODAY, False, False)
        self.assertEqual((errors, league.teams[0].suspension_end), ([], LATER))

    def testReactivateEarly(self):
        self.assertEqual(run(suspended_until(LATER), "ACTIVE", None, None, TODAY, False, False)[1],
                         ["suspension has not ended yet"])

    def testReactivateOverride(self):
        league = suspended_until(LATER)
        run(league, "ACTIVE", None, None, TODAY, False, True)
        self.assertEqual(league.teams[0].suspension_end, None)

    def testWithdrawNotConfirmed(self):
        self.assertEqual(run(League("ACTIVE"), "WITHDRAWN", "x", None, TODAY, False, False)[1],
                         ["withdrawal must be confirmed by an administrator"])

    def testWithdrawBeforeSeason(self):
        league = League("ACTIVE")
        affected, errors = run(league, "WITHDRAWN", "x", None, date(2026, 7, 1), True, False)
        self.assertEqual((affected, len(league.teams)), (["M1", "M2"], 2))


if __name__ == '__main__':
    unittest.main()
