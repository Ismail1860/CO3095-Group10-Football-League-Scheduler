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


def run(league, new_status, reason, end, today, confirmed, override):
    return change_team_status(league, league.teams[0], new_status, reason, end, today,
                              confirmed, override)


def suspended_until(day):
    league = make_league("SUSPENDED")
    league.teams[0].suspension_end = day
    return league


class TestChangeTeamStatusBVA(unittest.TestCase):

    def testEndToday(self):
        self.assertIn("suspension end date must be after today",
                      run(make_league("ACTIVE"), "SUSPENDED", "fighting", TODAY, TODAY, False, False)[1])

    def testEndTomorrow(self):
        self.assertEqual(run(make_league("ACTIVE"), "SUSPENDED", "fighting", date(2026, 9, 2), TODAY, False, False)[1], [])

    def testDayBeforeEnd(self):
        self.assertIn("suspension has not ended yet",
                      run(suspended_until(date(2026, 9, 2)), "ACTIVE", None, None, TODAY, False, False)[1])

    def testOnEndDay(self):
        self.assertEqual(run(suspended_until(TODAY), "ACTIVE", None, None, TODAY, False, False)[1], [])

    def testWithdrawDayBeforeSeason(self):
        league = make_league("ACTIVE")
        run(league, "WITHDRAWN", "fighting", None, date(2026, 7, 31), True, False)
        self.assertEqual(len(league.teams), 1)

    def testWithdrawFirstDay(self):
        league = make_league("ACTIVE")
        run(league, "WITHDRAWN", "fighting", None, date(2026, 8, 1), True, False)
        self.assertEqual((len(league.teams), league.teams[0].status), (2, "WITHDRAWN"))

    def testMatchToday(self):
        affected, errors = run(make_league("ACTIVE"), "WITHDRAWN", "fighting", None, date(2026, 9, 10), True, False)
        self.assertEqual(affected, ["M2"])

    def testMatchTomorrow(self):
        affected, errors = run(make_league("ACTIVE"), "WITHDRAWN", "fighting", None, date(2026, 9, 9), True, False)
        self.assertEqual(affected, ["M1", "M2"])


if __name__ == '__main__':
    unittest.main()