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


class TestWithdrawTeamStatement(unittest.TestCase):

    def testNoTeam(self):
        summary, errors = withdraw_team(make_league(3, 6), None, "money", TODAY)
        self.assertEqual(errors, ["teams does not exist"])

    def testBothErrors(self):
        league = make_league(3, 6)
        league.teams[0].status = TeamStatus.WITHDRAWN
        summary, errors = run(league, date(2027, 6, 1))
        self.assertEqual(len(errors), 2)

    def testBeforeSeason(self):
        league = make_league(0, 6)
        run(league, date(2026, 7, 1))
        self.assertEqual(len(league.teams), 5)

    def testLessThanHalf(self):
        league = make_league(2, 4)
        league.teams[0].ground_share_partner_id = league.teams[1].team_id
        league.teams[1].ground_share_partner_id = league.teams[0].team_id
        summary, errors = run(league, TODAY)
        self.assertEqual((len(summary["expunged"]), len(summary["cancelled"]), league.is_void), (2, 4, True))

    def testHalfOrMore(self):
        summary, errors = run(make_league(3, 6), TODAY)
        self.assertEqual(summary["awarded"], ["M3", "M4", "M5"])


if __name__ == '__main__':
    unittest.main()