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


class TestWithdrawTeam(unittest.TestCase):

    def testNoTeam(self):
        summary, errors = withdraw_team(make_league(2, 6), None, "money", TODAY)
        self.assertEqual(errors, ["teams does not exist"])

    def testAlreadyWithdrawn(self):
        league = make_league(2, 6)
        league.teams[0].status = TeamStatus.WITHDRAWN
        summary, errors = withdraw_team(league, league.teams[0], "money", TODAY)
        self.assertIn("teams has already been withdrawn", errors)

    def testSeasonFinished(self):
        league = make_league(2, 6)
        summary, errors = withdraw_team(league, league.teams[0], "money", date(2027, 6, 1))
        self.assertIn("season has already finished", errors)

    def testBeforeSeason(self):
        league = make_league(0, 6)
        team = league.teams[0]
        summary, errors = withdraw_team(league, team, "money", date(2026, 7, 1))
        self.assertEqual(errors, [])
        self.assertEqual(team in league.teams, False)
        self.assertEqual(league.matches, [])

    def testLessThanHalfExpunged(self):
        league = make_league(2, 6)
        summary, errors = withdraw_team(league, league.teams[0], "money", TODAY)
        self.assertEqual(summary["expunged"], ["M0", "M1"])
        self.assertEqual(league.teams[0].expunged, True)

    def testLessThanHalfCancelled(self):
        league = make_league(2, 6)
        summary, errors = withdraw_team(league, league.teams[0], "money", TODAY)
        self.assertEqual(summary["cancelled"], ["M2", "M3", "M4", "M5"])
        self.assertEqual(len(league.matches), 2)

    def testHalfPlayedKept(self):
        league = make_league(3, 6)
        summary, errors = withdraw_team(league, league.teams[0], "money", TODAY)
        self.assertEqual(summary["expunged"], [])
        self.assertEqual(league.teams[0].expunged, False)

    def testHalfPlayedAwarded(self):
        league = make_league(3, 6)
        summary, errors = withdraw_team(league, league.teams[0], "money", TODAY)
        self.assertEqual(summary["awarded"], ["M3", "M4", "M5"])
        self.assertEqual(summary["cancelled"], [])

    def testAwardedScoreAway(self):
        league = make_league(3, 6)
        withdraw_team(league, league.teams[0], "money", TODAY)
        self.assertEqual(league.matches[3].result.home_goals, 3)
        self.assertEqual(league.matches[3].result.away_goals, 0)

    def testAwardedScoreHome(self):
        league = make_league(3, 6)
        withdraw_team(league, league.teams[0], "money", TODAY)
        self.assertEqual(league.matches[4].result.home_goals, 0)
        self.assertEqual(league.matches[4].result.away_goals, 3)

    def testGroundSharePartnerFreed(self):
        league = make_league(3, 6)
        team = league.teams[0]
        partner = league.teams[1]
        team.ground_share_partner_id = partner.team_id
        partner.ground_share_partner_id = team.team_id
        withdraw_team(league, team, "money", TODAY)
        self.assertEqual(partner.ground_share_partner_id, None)

    def testFourActiveLeft(self):
        league = make_league(3, 5)
        withdraw_team(league, league.teams[0], "money", TODAY)
        self.assertEqual(league.is_void, False)

    def testThreeActiveLeft(self):
        league = make_league(3, 4)
        withdraw_team(league, league.teams[0], "money", TODAY)
        self.assertEqual(league.is_void, True)

    def testReasonAndDateRecorded(self):
        league = make_league(3, 6)
        withdraw_team(league, league.teams[0], "money", TODAY)
        self.assertEqual(league.teams[0].status, TeamStatus.WITHDRAWN)
        self.assertEqual(league.log, [LogEntry(TODAY, "Jose-7", "T0", "T0 withdrew: money")])


if __name__ == '__main__':
    unittest.main()
