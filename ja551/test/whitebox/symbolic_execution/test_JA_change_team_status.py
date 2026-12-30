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


class TestChangeTeamStatusSymbolic(unittest.TestCase):

    def testPathP1(self):
        affected, errors = change_team_status(make_league("ACTIVE"), None, "ACTIVE", None, None, TODAY, False, False)
        self.assertEqual(errors, ["team not found"])

    def testPathP2(self):
        self.assertEqual(run(make_league("ACTIVE"), "OFF", "x", LATER, TODAY, False, False)[1], ["unknown status: OFF"])

    def testPathP3(self):
        self.assertEqual(run(make_league("WITHDRAWN"), "ACTIVE", "x", None, TODAY, False, False)[1],
                         ["a withdrawn team cannot change status"])

    def testPathP4(self):
        self.assertEqual(run(make_league("ACTIVE"), "SUSPENDED", "x", LATER, TODAY, False, False)[1], [])

    def testPathP5(self):
        self.assertEqual(run(suspended_until(LATER), "ACTIVE", None, None, TODAY, False, False)[1],
                         ["suspension has not ended yet"])

    def testPathP6(self):
        self.assertEqual(run(suspended_until(TODAY), "ACTIVE", None, None, TODAY, False, False)[1], [])

    def testPathP7(self):
        self.assertEqual(run(make_league("ACTIVE"), "WITHDRAWN", "x", None, TODAY, False, False)[1],
                         ["withdrawal must be confirmed by an administrator"])

    def testPathP8(self):
        league = make_league("ACTIVE")
        run(league, "WITHDRAWN", "x", None, date(2026, 7, 31), True, False)
        self.assertEqual(len(league.teams), 2)

    def testPathP9(self):
        league = make_league("ACTIVE")
        run(league, "WITHDRAWN", "x", None, date(2026, 8, 1), True, False)
        self.assertEqual(league.teams[0].status, "WITHDRAWN")


if __name__ == '__main__':
    unittest.main()