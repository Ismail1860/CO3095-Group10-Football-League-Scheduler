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


def status(league):
    return check_readiness(league, TODAY).status


def messages(league):
    return check_readiness(league, TODAY).messages



class TestReadinessCheckCategoryPartition(unittest.TestCase):

    def testFrame1(self):
        self.assertEqual(status(make_league(3)), "NOT_READY")


    def testFrame2(self):
        league = make_league(4)
        league.teams[2].stadium_id = None
        self.assertIn("team is missing stadiums", messages(league))

    def testFrame3(self):
        league = make_league(4)
        squad(league, 1)[1].is_goalkeeper = False
        self.assertIn("squad is invalid", messages(league))

    def testFrame4(self):
        league = make_league(4)
        league.matches.append(Match("M1", 1, "T0", "T1"))
        self.assertIn("fixtures already exist", messages(league))

    def testFrame5(self):
        league = make_league(4)
        league.season_start = None
        self.assertIn("season dates are invalid", messages(league))

    def testFrame6(self):
        league = make_league(4)
        league.season_end = date(2026, 8, 8)
        self.assertIn("not enough weekends", messages(league))

    def testFrame7(self):
        league = make_league(4)
        league.teams[0].ground_share_partner_id = league.teams[1].team_id
        self.assertEqual(status(league), "READY_WITH_WARNINGS")

    def testFrame8(self):
        league = make_league(4)
        league.derby_pairs = []
        self.assertEqual(status(league), "READY_WITH_WARNINGS")

    def testFrame9(self):
        league = make_league(4)
        league.stadiums[3].unavailable_dates = [date(2026, 10, 3)]
        self.assertEqual(status(league), "READY_WITH_WARNINGS")

    def testFrame10(self):
        self.assertEqual(status(make_league(6)), "READY")

    def testFrame11(self):
        self.assertEqual(status(make_league(5)), "READY_WITH_WARNINGS")


if __name__ == '__main__':
    unittest.main()