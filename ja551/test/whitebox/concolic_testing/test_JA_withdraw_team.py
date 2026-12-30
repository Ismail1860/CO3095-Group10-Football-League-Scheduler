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



class TestWithdrawTeamConcolic(unittest.TestCase):

    def testRun1Seed(self):
        summary, errors = run(League(3, 6), TODAY)
        self.assertEqual(summary["awarded"], ["M3", "M4", "M5"])

    def testRun2(self):
        summary, errors = run(League(2, 6), TODAY)
        self.assertEqual(summary["expunged"], ["M0", "M1"])

    def testRun3(self):
        league = League(3, 4)
        league.teams[0].ground_share_partner = league.teams[1]
        league.teams[1].ground_share_partner = league.teams[0]
        run(league, TODAY)
        self.assertEqual(league.status, "VOID")

    def testRun4(self):
        league = League(0, 6)
        run(league, date(2026, 7, 1))
        self.assertEqual(len(league.teams), 5)

    def testRun5(self):
        league = League(3, 6)
        league.teams[0].status = TeamStatus.WITHDRAWN
        summary, errors = run(league, TODAY)
        self.assertIn("teams has already been withdrawn", errors)

    def testRun6(self):
        summary, errors = withdraw_team(League(3, 6), None, "money", TODAY)
        self.assertEqual(errors, ["teams does not exist"])

if __name__ == '__main__':
    unittest.main()