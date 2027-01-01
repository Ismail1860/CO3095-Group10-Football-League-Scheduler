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
    league.teams.append(Team("C", "C", "CCC"))
    add_match(league, "M1", "A", "B", date(2026, 9, 10))
    add_match(league, "M2", "B", "A", date(2026, 9, 20))
    add_match(league, "M3", "B", "C", date(2026, 9, 25))
    return league


TODAY = date(2026, 9, 1)
LATER = date(2026, 10, 1)


def suspended_until(day):
    league = make_league("SUSPENDED")
    league.teams[0].suspension_end = day
    return league


def run(league, new_status, reason, end, today, confirmed, override):
    return change_team_status(league, league.teams[0], new_status, reason, end, today,
                              confirmed, override)


class TestChangeTeamStatusStatement(unittest.TestCase):

    def testNoTeam(self):
        affected, errors = change_team_status(make_league("ACTIVE"), None, "ACTIVE", None, None, TODAY, False, False)
        self.assertEqual(errors, ["team not found"])

    def testUnknownFromWithdrawn(self):
        self.assertEqual(len(run(make_league("WITHDRAWN"), "BANNED", "x", LATER, TODAY, False, False)[1]), 2)

    def testSameStatus(self):
        self.assertEqual(run(make_league("ACTIVE"), "ACTIVE", "x", LATER, TODAY, False, False)[1],
                         ["team already has this status"])

    def testSuspendBad(self):
        self.assertEqual(len(run(make_league("ACTIVE"), "SUSPENDED", None, None, TODAY, False, False)[1]), 2)

    def testSuspend(self):
        league = make_league("ACTIVE")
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
        self.assertEqual(run(make_league("ACTIVE"), "WITHDRAWN", "x", None, TODAY, False, False)[1],
                         ["withdrawal must be confirmed by an administrator"])

    def testWithdrawBeforeSeason(self):
        league = make_league("ACTIVE")
        affected, errors = run(league, "WITHDRAWN", "x", None, date(2026, 7, 1), True, False)
        self.assertEqual((affected, len(league.teams)), (["M1", "M2"], 2))


if __name__ == '__main__':
    unittest.main()
