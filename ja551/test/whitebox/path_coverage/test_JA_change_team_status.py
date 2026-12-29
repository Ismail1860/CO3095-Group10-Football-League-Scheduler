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


class TestChangeTeamStatusPath(unittest.TestCase):

    def testPath1(self):
        affected, errors = change_team_status(League("ACTIVE"), None, "ACTIVE", None, None, TODAY, False, False)
        self.assertEqual(errors, ["team not found"])

    def testPath2(self):
        self.assertEqual(run(League("WITHDRAWN"), "SUSPENDED", "x", LATER, TODAY, False, False)[1],
                         ["a withdrawn team cannot change status"])

    def testPath3(self):
        self.assertEqual(run(League("ACTIVE"), "SUSPENDED", "x", date(2026, 8, 1), TODAY, False, False)[1],
                         ["suspension end date must be after today"])

    def testPath4LoopZero(self):
        league = League("ACTIVE")
        league.fixtures = []
        self.assertEqual(run(league, "SUSPENDED", "x", LATER, TODAY, False, False), ([], []))

    def testPath5LoopOnce(self):
        league = League("ACTIVE")
        league.fixtures = [league.fixtures[0]]
        self.assertEqual(run(league, "SUSPENDED", "x", LATER, TODAY, False, False), (["M1"], []))

    def testPath6LoopMany(self):
        league = suspended_until(date(2026, 8, 20))
        affected, errors = run(league, "ACTIVE", None, None, TODAY, False, False)
        self.assertEqual((affected, league.teams[0].status), (["M1", "M2"], "ACTIVE"))

    def testPath7(self):
        league = League("ACTIVE")
        run(league, "WITHDRAWN", "x", None, date(2026, 7, 1), True, False)
        self.assertEqual(len(league.log), 1)

    def testPath8(self):
        league = League("ACTIVE")
        run(league, "WITHDRAWN", "x", None, TODAY, True, False)
        self.assertEqual(league.log, [(TODAY, "A", "ACTIVE", "WITHDRAWN", "x")])


if __name__ == '__main__':
    unittest.main()