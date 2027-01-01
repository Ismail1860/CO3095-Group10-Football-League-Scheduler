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


class TestWithdrawTeamBranch(unittest.TestCase):

    def testTeamNoneTrue(self):
        summary, errors = withdraw_team(make_league(3, 6), None, "money", TODAY)
        self.assertEqual(errors, ["teams does not exist"])

    def testWithdrawnTrue(self):
        league = make_league(3, 6)
        league.teams[0].status = TeamStatus.WITHDRAWN
        summary, errors = run(league, TODAY)
        self.assertIn("teams has already been withdrawn", errors)

    def testFinishedTrue(self):
        summary, errors = run(make_league(3, 6), date(2027, 6, 1))
        self.assertIn("season has already finished", errors)

    def testBeforeStartTrue(self):
        league = make_league(0, 6)
        run(league, date(2026, 7, 1))
        self.assertEqual(len(league.teams), 5)

    def testOtherMatchFalse(self):
        league = make_league(3, 6)
        league.matches.append(Match("X1", "T1", "T2", date(2026, 9, 20), "SCHEDULED"))
        summary, errors = run(league, TODAY)
        self.assertEqual("X1" in summary["awarded"] + summary["cancelled"], False)

    def testLessThanHalfTrue(self):
        summary, errors = run(make_league(2, 6), TODAY)
        self.assertEqual(summary["expunged"], ["M0", "M1"])

    def testHalfOrMoreFalse(self):
        league = make_league(3, 6)
        run(league, TODAY)
        self.assertEqual((league.matches[3].result.home_goals, league.matches[4].result.away_goals), (3, 3))


    def testPastUnplayedFalse(self):
        league = make_league(2, 6)
        league.matches[2].match_date = date(2026, 8, 10)
        summary, errors = run(league, TODAY)
        self.assertEqual("M2" in summary["cancelled"], False)

    def testPartnerTrue(self):
        league = make_league(3, 6)
        league.teams[0].ground_share_partner_id = league.teams[1].team_id
        league.teams[1].ground_share_partner_id = league.teams[0].team_id
        run(league, TODAY)
        self.assertEqual(league.teams[1].ground_share_partner_id, None)

    def testOtherWithdrawnAndVoid(self):
        league = make_league(3, 5)
        league.teams[4].status = TeamStatus.WITHDRAWN
        run(league, TODAY)
        self.assertEqual(league.is_void, True)

    def testActiveFalse(self):
        league = make_league(3, 6)
        run(league, TODAY)
        self.assertEqual(league.is_void, False)


if __name__ == '__main__':
    unittest.main()