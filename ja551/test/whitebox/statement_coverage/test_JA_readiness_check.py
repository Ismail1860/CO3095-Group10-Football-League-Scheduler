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


class TestReadinessCheckStatement(unittest.TestCase):

    def testReady(self):
        self.assertEqual(check(make_league(4)).status, "READY")

    def testEverythingWrong(self):
        league = make_league(3)
        league.teams[0].stadium_id = None
        league.teams[1].ground_share_partner_id = league.teams[2].team_id
        league.players.remove(squad(league, 2)[0])
        league.stadiums[2].unavailable_dates.append(date(2026, 8, 3))
        league.matches.append(Match("M1", 1, "T0", "T1"))
        league.derby_pairs = []
        league.fmt = "double"
        league.season_end = date(2026, 8, 8)
        result = check(league)
        self.assertEqual((result.status, len(result.messages)), ("NOT_READY", 9))

    def testNoEndDate(self):
        league = make_league(4)
        league.season_end = None
        self.assertIn("season dates are invalid", check(league).messages)


if __name__ == '__main__':
    unittest.main()