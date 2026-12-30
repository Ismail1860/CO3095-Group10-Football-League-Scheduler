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
        self.teams = [Team("A", status), Team("B", "ACTIVE")]
        self.fixtures = [Match("M1", self.teams[0], self.teams[1], date(2026, 9, 10)),
                         Match("M2", self.teams[1], self.teams[0], date(2026, 9, 20))]
        self.start_date = date(2026, 8, 1)
        self.log = []


TODAY = date(2026, 9, 1)


def run(league, new_status, reason, end, today, confirmed, override):
    return change_team_status(league, league.teams[0], new_status, reason, end, today,
                              confirmed, override)


def suspended_until(day):
    league = League("SUSPENDED")
    league.teams[0].suspension_end = day
    return league


class TestChangeTeamStatusBVA(unittest.TestCase):

    def testEndToday(self):
        self.assertIn("suspension end date must be after today",
                      run(League("ACTIVE"), "SUSPENDED", "fighting", TODAY, TODAY, False, False)[1])

    def testEndTomorrow(self):
        self.assertEqual(run(League("ACTIVE"), "SUSPENDED", "fighting", date(2026, 9, 2), TODAY, False, False)[1], [])

    def testDayBeforeEnd(self):
        self.assertIn("suspension has not ended yet",
                      run(suspended_until(date(2026, 9, 2)), "ACTIVE", None, None, TODAY, False, False)[1])

    def testOnEndDay(self):
        self.assertEqual(run(suspended_until(TODAY), "ACTIVE", None, None, TODAY, False, False)[1], [])

    def testWithdrawDayBeforeSeason(self):
        league = League("ACTIVE")
        run(league, "WITHDRAWN", "fighting", None, date(2026, 7, 31), True, False)
        self.assertEqual(len(league.teams), 1)

    def testWithdrawFirstDay(self):
        league = League("ACTIVE")
        run(league, "WITHDRAWN", "fighting", None, date(2026, 8, 1), True, False)
        self.assertEqual((len(league.teams), league.teams[0].status), (2, "WITHDRAWN"))

    def testMatchToday(self):
        affected, errors = run(League("ACTIVE"), "WITHDRAWN", "fighting", None, date(2026, 9, 10), True, False)
        self.assertEqual(affected, ["M2"])

    def testMatchTomorrow(self):
        affected, errors = run(League("ACTIVE"), "WITHDRAWN", "fighting", None, date(2026, 9, 9), True, False)
        self.assertEqual(affected, ["M1", "M2"])


if __name__ == '__main__':
    unittest.main()
