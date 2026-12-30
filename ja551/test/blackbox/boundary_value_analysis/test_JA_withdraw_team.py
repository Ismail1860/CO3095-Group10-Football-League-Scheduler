import unittest
from datetime import date

import league.setup.JA_withdraw_team
from league.setup.JA_withdraw_team import withdraw_team
from league.constants import MatchStatus, TeamStatus


class Result:
    def __init__(self, home_goals, away_goals, result_type):
        self.home_goals = home_goals
        self.away_goals = away_goals
        self.result_type = result_type


class Team:
    def __init__(self, team_id):
        self.team_id = team_id
        self.name = team_id
        self.status = "ACTIVE"
        self.expunged = False
        self.ground_share_partner = None


class Match:
    def __init__(self, match_id, home, away, day, status):
        self.match_id = match_id
        self.home_team_id = home
        self.away_team_id = away
        self.date = day
        self.status = status
        self.result = None


class League:
    def __init__(self, played, team_count):
        self.teams = []
        for number in range(team_count):
            self.teams.append(Team("T" + str(number)))
        self.fixtures = []
        for number in range(6):
            other = "T" + str(number % (team_count - 1) + 1)
            if number < played:
                day = date(2026, 8, 1 + number)
                status = MatchStatus.PLAYED
            else:
                day = date(2026, 9, 1 + number)
                status = "SCHEDULED"
            if number % 2 == 0:
                self.fixtures.append(Match("M" + str(number), "T0", other, day, status))
            else:
                self.fixtures.append(Match("M" + str(number), other, "T0", day, status))
        self.start_date = date(2026, 8, 1)
        self.end_date = date(2027, 5, 31)
        self.forfeit_score = 3
        self.status = "ACTIVE"
        self.log = []


league.setup.JA_withdraw_team.Result = Result

TODAY = date(2026, 8, 20)


def run(league, today):
    return withdraw_team(league, league.teams[0], "money", today)


class TestWithdrawTeamBVA(unittest.TestCase):

    def testOnEndDate(self):
        summary, errors = run(League(3, 6), date(2027, 5, 31))
        self.assertEqual(errors, [])

    def testDayAfterEnd(self):
        summary, errors = run(League(3, 6), date(2027, 6, 1))
        self.assertIn("season has already finished", errors)

    def testDayBeforeStart(self):
        league = League(0, 6)
        team = league.teams[0]
        run(league, date(2026, 7, 31))
        self.assertEqual(team in league.teams, False)

    def testOnStartDate(self):
        league = League(0, 6)
        team = league.teams[0]
        run(league, date(2026, 8, 1))
        self.assertEqual(team in league.teams, True)

    def testTwoOfSix(self):
        summary, errors = run(League(2, 6), TODAY)
        self.assertEqual(summary["expunged"], ["M0", "M1"])

    def testThreeOfSix(self):
        summary, errors = run(League(3, 6), TODAY)
        self.assertEqual(summary["expunged"], [])

    def testFourOfSix(self):
        summary, errors = run(League(4, 6), TODAY)
        self.assertEqual((summary["expunged"], summary["awarded"]), ([], ["M4", "M5"]))

    def testFourLeft(self):
        league = League(3, 5)
        run(league, TODAY)
        self.assertEqual(league.status, "ACTIVE")

    def testThreeLeft(self):
        league = League(3, 4)
        run(league, TODAY)
        self.assertEqual(league.status, "VOID")


if __name__ == '__main__':
    unittest.main()
