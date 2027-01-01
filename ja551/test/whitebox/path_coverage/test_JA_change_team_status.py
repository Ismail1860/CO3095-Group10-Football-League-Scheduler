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


class TestChangeTeamStatusPath(unittest.TestCase):

    def testPath1(self):
        affected, errors = change_team_status(make_league("ACTIVE"), None, "ACTIVE", None, None, TODAY, False, False)
        self.assertEqual(errors, ["team not found"])

    def testPath2(self):
        self.assertEqual(run(make_league("WITHDRAWN"), "SUSPENDED", "x", LATER, TODAY, False, False)[1],
                         ["a withdrawn team cannot change status"])

    def testPath3(self):
        self.assertEqual(run(make_league("ACTIVE"), "SUSPENDED", "x", date(2026, 8, 1), TODAY, False, False)[1],
                         ["suspension end date must be after today"])

    def testPath4LoopZero(self):
        league = make_league("ACTIVE")
        league.matches = []
        self.assertEqual(run(league, "SUSPENDED", "x", LATER, TODAY, False, False), ([], []))

    def testPath5LoopOnce(self):
        league = make_league("ACTIVE")
        league.matches = [league.matches[0]]
        self.assertEqual(run(league, "SUSPENDED", "x", LATER, TODAY, False, False), (["M1"], []))

    def testPath6LoopMany(self):
        league = suspended_until(date(2026, 8, 20))
        affected, errors = run(league, "ACTIVE", None, None, TODAY, False, False)
        self.assertEqual((affected, league.teams[0].status), (["M1", "M2"], "ACTIVE"))

    def testPath7(self):
        league = make_league("ACTIVE")
        run(league, "WITHDRAWN", "x", None, date(2026, 7, 1), True, False)
        self.assertEqual(len(league.log), 1)

    def testPath8(self):
        league = make_league("ACTIVE")
        run(league, "WITHDRAWN", "x", None, TODAY, True, False)
        self.assertEqual(league.log, [LogEntry(TODAY, "Jose-5", "A", "ACTIVE to WITHDRAWN: x")])


if __name__ == '__main__':
    unittest.main()