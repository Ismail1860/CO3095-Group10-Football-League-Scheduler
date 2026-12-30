import unittest
from datetime import date

from league.models import League, Team, Match, LogEntry
from league.setup.JA_withdraw_team import withdraw_team
from league.constants import MatchStatus, TeamStatus


def make_league(played, team_count):
    league = League("Sunday", team_count, "single", date(2026, 8, 1), date(2027, 5, 31), 3, 1, 0)
    for number in range(team_count):
        team_id = "T" + str(number)
        league.teams.append(Team(team_id, team_id, team_id))
    for number in range(6):
        other = "T" + str(number % (team_count - 1) + 1)
        if number < played:
            day = date(2026, 8, 1 + number)
            status = MatchStatus.PLAYED
        else:
            day = date(2026, 9, 1 + number)
            status = MatchStatus.SCHEDULED
        if number % 2 == 0:
            match = Match("M" + str(number), 1, "T0", other)
        else:
            match = Match("M" + str(number), 1, other, "T0")
        match.match_date = day
        match.status = status
        league.matches.append(match)
    return league


TODAY = date(2026, 8, 20)


def run(league, today):
    return withdraw_team(league, league.teams[0], "money", today)


class TestWithdrawTeamBVA(unittest.TestCase):

    def testOnEndDate(self):
        summary, errors = run(make_league(3, 6), date(2027, 5, 31))
        self.assertEqual(errors, [])

    def testDayAfterEnd(self):
        summary, errors = run(make_league(3, 6), date(2027, 6, 1))
        self.assertIn("season has already finished", errors)

    def testDayBeforeStart(self):
        league = make_league(0, 6)
        team = league.teams[0]
        run(league, date(2026, 7, 31))
        self.assertEqual(team in league.teams, False)

    def testOnStartDate(self):
        league = make_league(0, 6)
        team = league.teams[0]
        run(league, date(2026, 8, 1))
        self.assertEqual(team in league.teams, True)

    def testTwoOfSix(self):
        summary, errors = run(make_league(2, 6), TODAY)
        self.assertEqual(summary["expunged"], ["M0", "M1"])

    def testThreeOfSix(self):
        summary, errors = run(make_league(3, 6), TODAY)
        self.assertEqual(summary["expunged"], [])

    def testFourOfSix(self):
        summary, errors = run(make_league(4, 6), TODAY)
        self.assertEqual((summary["expunged"], summary["awarded"]), ([], ["M4", "M5"]))

    def testFourLeft(self):
        league = make_league(3, 5)
        run(league, TODAY)
        self.assertEqual(league.is_void, False)

    def testThreeLeft(self):
        league = make_league(3, 4)
        run(league, TODAY)
        self.assertEqual(league.is_void, True)


if __name__ == '__main__':
    unittest.main()
