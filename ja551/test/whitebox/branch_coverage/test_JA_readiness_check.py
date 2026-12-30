
import unittest
from datetime import date

from league.models import League, Team, Stadium, Player, Match
from league.setup.JA_readiness_check import check_readiness


def add_team(league, team_id):
    team = Team(team_id, team_id, team_id)
    stadium = Stadium("S" + team_id, "Ground " + team_id, 5000)
    stadium.tenant_ids.append(team_id)
    team.stadium_id = stadium.stadium_id
    league.teams.append(team)
    league.stadiums.append(stadium)
    for number in range(1, 19):
        player = Player(team_id + "P" + str(number), "Player", team_id, number, date(2000, 1, 1))
        player.is_goalkeeper = number <= 2
        league.players.append(player)


def make_league(team_count):
    league = League("Sunday", team_count, "single", date(2026, 8, 1), date(2027, 5, 1), 3, 1, 0)
    league.derby_pairs = [("T0", "T1")]
    league.registration_deadline = date(2026, 7, 20)
    league.transfer_window_start = date(2026, 6, 1)
    league.transfer_window_end = date(2026, 8, 31)
    for number in range(team_count):
        add_team(league, "T" + str(number))
    return league


def squad(league, index):
    players = []
    for player in league.players:
        if player.team_id == league.teams[index].team_id:
            players.append(player)
    return players


TODAY = date(2026, 7, 1)


def check(league):
    return check_readiness(league, TODAY)


class TestReadinessCheckBranch(unittest.TestCase):

    def testAllFalse(self):
        self.assertEqual(check(make_league(4)).status, "READY")

    def testNotActive(self):
        league = make_league(4)
        league.teams[0].status = "SUSPENDED"
        self.assertIn("there are less than 4 active teams", check(league).messages)


    def testNoStadiumTrue(self):
        league = make_league(4)
        league.teams[0].stadium_id = None
        self.assertIn("team is missing stadiums", check(league).messages)

    def testPartnerTrue(self):
        league = make_league(4)
        league.teams[0].ground_share_partner_id = league.teams[1].team_id
        self.assertIn("there are ground share pairs", check(league).messages)

    def testSquadTrue(self):
        league = make_league(4)
        league.players.remove(squad(league, 0)[0])
        self.assertIn("squad is invalid", check(league).messages)

    def testOddTrue(self):
        self.assertIn("team is odd number", check(make_league(5)).messages)


    def testFixturesTrue(self):
        league = make_league(4)
        league.matches.append(Match("M1", 1, "T0", "T1"))
        self.assertIn("fixtures already exist", check(league).messages)

    def testStartNoneTrue(self):
        league = make_league(4)
        league.season_start = None
        self.assertIn("season dates are invalid", check(league).messages)

    def testEndBeforeStartTrue(self):
        league = make_league(4)
        league.season_end = date(2026, 7, 1)
        self.assertIn("season dates are invalid", check(league).messages)

    def testOddDoubleShortTrue(self):
        league = make_league(5)
        league.fmt = "double"
        league.season_end = date(2026, 8, 29)
        self.assertIn("not enough weekends", check(league).messages)

    def testUnavailableDays(self):
        league = make_league(4)
        league.teams[0].stadium_id = None
        league.stadiums[1].unavailable_dates.append(date(2026, 9, 5))
        league.stadiums[1].unavailable_dates.append(date(2026, 7, 5))
        self.assertEqual(check(league).messages.count("stadium unavailable"), 1)

    def testNoDerbiesTrue(self):
        league = make_league(4)
        league.derby_pairs = []
        self.assertEqual(check(league).status, "READY_WITH_WARNINGS")

if __name__ == '__main__':
    unittest.main()
