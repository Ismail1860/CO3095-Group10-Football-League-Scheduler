import unittest
from datetime import date

from league.models import League, Team, Match, LogEntry
from league.setup.JA_change_team_status import change_team_status


def add_match(league, match_id, home, away, day):
    match = Match(match_id, 1, home, away)
    match.match_date = day
    league.matches.append(match)


def make_league(status):
    league = League("Sunday", 4, "single", date(2026, 8, 1), date(2027, 5, 1), 3, 1, 0)
    first = Team("A", "A", "AAA")
    first.status = status
    league.teams.append(first)
    league.teams.append(Team("B", "B", "BBB"))
    add_match(league, "M1", "A", "B", date(2026, 9, 10))
    add_match(league, "M2", "B", "A", date(2026, 9, 20))
    return league


TODAY = date(2026, 9, 1)


def change(league, new_status, reason="fighting", end=date(2026, 10, 1), today=TODAY,
           confirmed=False, override=False):
    return change_team_status(league, league.teams[0], new_status, reason, end, today,
                              confirmed, override)


def suspended_league(until):
    league = make_league("SUSPENDED")
    league.teams[0].suspension_end = until
    return league


class TestChangeTeamStatusEP(unittest.TestCase):

    def testNoTeam(self):
        affected, errors = change_team_status(make_league("ACTIVE"), None, "SUSPENDED", "x", None, TODAY)
        self.assertEqual(errors, ["team not found"])

    def testUnknownStatus(self):
        self.assertIn("unknown status: RELEGATED", change(make_league("ACTIVE"), "RELEGATED")[1])

    def testSameStatus(self):
        self.assertIn("team already has this status", change(make_league("ACTIVE"), "ACTIVE")[1])

    def testNoReason(self):
        self.assertIn("a reason is needed to suspend a team", change(make_league("ACTIVE"), "SUSPENDED", reason="")[1])

    def testEndInPast(self):
        self.assertIn("suspension end date must be after today",
                      change(make_league("ACTIVE"), "SUSPENDED", end=date(2026, 8, 1))[1])

    def testValidSuspend(self):
        league = make_league("ACTIVE")
        affected, errors = change(league, "SUSPENDED")
        self.assertEqual((errors, league.teams[0].status), ([], "SUSPENDED"))

    def testReactivateEarly(self):
        self.assertIn("suspension has not ended yet", change(suspended_league(date(2026, 10, 1)), "ACTIVE")[1])

    def testReactivateOverride(self):
        self.assertEqual(change(suspended_league(date(2026, 10, 1)), "ACTIVE", override=True)[1], [])

    def testReactivateAfterEnd(self):
        self.assertEqual(change(suspended_league(date(2026, 8, 15)), "ACTIVE")[1], [])


    def testWithdrawNotConfirmed(self):
        self.assertIn("withdrawal must be confirmed by an administrator", change(make_league("ACTIVE"), "WITHDRAWN")[1])

    def testFromWithdrawn(self):
        self.assertIn("a withdrawn team cannot change status", change(make_league("WITHDRAWN"), "ACTIVE")[1])


    def testWithdrawBeforeSeason(self):
        league = make_league("ACTIVE")
        change(league, "WITHDRAWN", today=date(2026, 7, 1), confirmed=True)
        self.assertEqual(len(league.teams), 1)

    def testLogged(self):
        league = make_league("ACTIVE")
        change(league, "SUSPENDED")
        self.assertEqual(league.log, [LogEntry(TODAY, "Jose-5", "A", "ACTIVE to SUSPENDED: fighting")])

    def testAffectedFixtures(self):
        affected, errors = change(make_league("ACTIVE"), "WITHDRAWN", confirmed=True)
        self.assertEqual(affected, ["M1", "M2"])


if __name__ == '__main__':
    unittest.main()

