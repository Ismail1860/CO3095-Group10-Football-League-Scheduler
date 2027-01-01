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


def messages(league):
    return check_readiness(league, TODAY).messages


class TestReadinessCheck(unittest.TestCase):

    def testReady(self):
        self.assertEqual(check_readiness(make_league(4), TODAY).status, "READY")

    def testTooFewTeams(self):
        league = make_league(4)
        league.teams.pop()
        self.assertIn("there are less than 4 active teams", messages(league))

    def testOddTeams(self):
        league = make_league(4)
        add_team(league, "T4")
        self.assertIn("team is odd number", messages(league))

    def testMissingStadium(self):
        league = make_league(4)
        league.teams[0].stadium_id = None
        self.assertIn("team is missing stadiums", messages(league))

    def testInvalidSquad(self):
        league = make_league(4)
        league.players.remove(squad(league, 0)[0])
        self.assertIn("squad is invalid", messages(league))

    def testFixturesExist(self):
        league = make_league(4)
        league.matches.append(Match("M1", 1, "T0", "T1"))
        self.assertIn("fixtures already exist", messages(league))

    def testMissingDates(self):
        league = make_league(4)
        league.season_start = None
        self.assertIn("season dates are invalid", messages(league))

    def testNotEnoughWeekends(self):
        league = make_league(4)
        league.season_end = date(2026, 8, 10)
        self.assertIn("not enough weekends", messages(league))

    def testGroundShare(self):
        league = make_league(4)
        league.teams[0].ground_share_partner_id = league.teams[1].team_id
        self.assertIn("there are ground share pairs", messages(league))

    def testNoDerbies(self):
        league = make_league(4)
        league.derby_pairs = []
        self.assertIn("no derbies found", messages(league))

    def testStadiumUnavailable(self):
        league = make_league(4)
        league.stadiums[0].unavailable_dates = [date(2026, 9, 5)]
        self.assertIn("stadium unavailable", messages(league))

    def testStatusWithWarnings(self):
        league = make_league(4)
        league.derby_pairs = []
        self.assertEqual(check_readiness(league, TODAY).status, "READY_WITH_WARNINGS")

    def testStatusNotReady(self):
        league = make_league(4)
        league.matches.append(Match("M1", 1, "T0", "T1"))
        self.assertEqual(check_readiness(league, TODAY).status, "NOT_READY")


if __name__ == '__main__':
    unittest.main()

    "user story validate squad needs to be completed first"