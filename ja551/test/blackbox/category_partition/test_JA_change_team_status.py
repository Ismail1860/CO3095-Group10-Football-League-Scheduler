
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




class TestChangeTeamStatusCategoryPartition(unittest.TestCase):

    def testFrame1(self):
        affected, errors = change_team_status(make_league("ACTIVE"), None, "ACTIVE", None, None, TODAY)
        self.assertEqual(errors, ["team not found"])

    def testFrame2(self):
        self.assertIn("unknown status: BANNED", change(make_league("ACTIVE"), "BANNED")[1])

    def testFrame3(self):
        self.assertIn("team already has this status", change(suspended_league(date(2026, 10, 1)), "SUSPENDED")[1])

    def testFrame4(self):
        self.assertIn("a withdrawn team cannot change status", change(make_league("WITHDRAWN"), "SUSPENDED")[1])

    def testFrame5(self):
        self.assertIn("a reason is needed to suspend a team", change(make_league("ACTIVE"), "SUSPENDED", reason=None)[1])


    def testFrame6(self):
        self.assertIn("suspension end date must be after today", change(make_league("ACTIVE"), "SUSPENDED", end=None)[1])


    def testFrame7(self):
        self.assertIn("suspension has not ended yet", change(suspended_league(date(2026, 12, 1)), "ACTIVE")[1])


    def testFrame8(self):
        self.assertIn("withdrawal must be confirmed by an administrator", change(make_league("ACTIVE"), "WITHDRAWN")[1])

    def testFrame9(self):
        self.assertEqual(change(make_league("ACTIVE"), "SUSPENDED")[1], [])

    def testFrame10(self):
        self.assertEqual(change(suspended_league(date(2026, 8, 20)), "ACTIVE")[1], [])

    def testFrame11(self):
        self.assertEqual(change(suspended_league(date(2026, 12, 1)), "ACTIVE", override=True)[1], [])


    def testFrame12(self):
        league = make_league("ACTIVE")
        change(league, "WITHDRAWN", today=date(2026, 7, 1), confirmed=True)
        self.assertEqual(len(league.teams), 1)


    def testFrame13(self):
        league = make_league("ACTIVE")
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