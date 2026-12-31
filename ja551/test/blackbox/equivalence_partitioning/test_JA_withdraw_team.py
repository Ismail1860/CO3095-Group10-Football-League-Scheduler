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


class TestWithdrawTeam(unittest.TestCase):

    def testNoTeam(self):
        summary, errors = withdraw_team(League(2, 6), None, "money", TODAY)
        self.assertEqual(errors, ["teams does not exist"])

    def testAlreadyWithdrawn(self):
        league = League(2, 6)
        league.teams[0].status = TeamStatus.WITHDRAWN
        summary, errors = withdraw_team(league, league.teams[0], "money", TODAY)
        self.assertIn("teams has already been withdrawn", errors)

    def testSeasonFinished(self):
        league = League(2, 6)
        summary, errors = withdraw_team(league, league.teams[0], "money", date(2027, 6, 1))
        self.assertIn("season has already finished", errors)

    def testBeforeSeason(self):
        league = League(0, 6)
        team = league.teams[0]
        summary, errors = withdraw_team(league, team, "money", date(2026, 7, 1))
        self.assertEqual(errors, [])
        self.assertEqual(team in league.teams, False)
        self.assertEqual(league.fixtures, [])

    def testLessThanHalfExpunged(self):
        league = League(2, 6)
        summary, errors = withdraw_team(league, league.teams[0], "money", TODAY)
        self.assertEqual(summary["expunged"], ["M0", "M1"])
        self.assertEqual(league.teams[0].expunged, True)

    def testLessThanHalfCancelled(self):
        league = League(2, 6)
        summary, errors = withdraw_team(league, league.teams[0], "money", TODAY)
        self.assertEqual(summary["cancelled"], ["M2", "M3", "M4", "M5"])
        self.assertEqual(len(league.fixtures), 2)

    def testHalfPlayedKept(self):
        league = League(3, 6)
        summary, errors = withdraw_team(league, league.teams[0], "money", TODAY)
        self.assertEqual(summary["expunged"], [])
        self.assertEqual(league.teams[0].expunged, False)

    def testHalfPlayedAwarded(self):
        league = League(3, 6)
        summary, errors = withdraw_team(league, league.teams[0], "money", TODAY)
        self.assertEqual(summary["awarded"], ["M3", "M4", "M5"])
        self.assertEqual(summary["cancelled"], [])

    def testAwardedScoreAway(self):
        league = League(3, 6)
        withdraw_team(league, league.teams[0], "money", TODAY)
        self.assertEqual(league.fixtures[3].result.home_goals, 3)
        self.assertEqual(league.fixtures[3].result.away_goals, 0)

    def testAwardedScoreHome(self):
        league = League(3, 6)
        withdraw_team(league, league.teams[0], "money", TODAY)
        self.assertEqual(league.fixtures[4].result.home_goals, 0)
        self.assertEqual(league.fixtures[4].result.away_goals, 3)

    def testGroundSharePartnerFreed(self):
        league = League(3, 6)
        team = league.teams[0]
        partner = league.teams[1]
        team.ground_share_partner = partner
        partner.ground_share_partner = team
        withdraw_team(league, team, "money", TODAY)
        self.assertEqual(partner.ground_share_partner, None)

    def testFourActiveLeft(self):
        league = League(3, 5)
        withdraw_team(league, league.teams[0], "money", TODAY)
        self.assertEqual(league.status, "ACTIVE")

    def testThreeActiveLeft(self):
        league = League(3, 4)
        withdraw_team(league, league.teams[0], "money", TODAY)
        self.assertEqual(league.status, "VOID")

    def testReasonAndDateRecorded(self):
        league = League(3, 6)
        withdraw_team(league, league.teams[0], "money", TODAY)
        self.assertEqual(league.teams[0].status, TeamStatus.WITHDRAWN)
        self.assertEqual(league.log, ["T0 withdrew on 2026-08-20: money"])


if __name__ == '__main__':
    unittest.main()
