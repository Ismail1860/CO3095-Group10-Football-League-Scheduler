import unittest
from datetime import date

from league.setup.JA_assign_stadium import assign_stadium

ALL_TEAMS = []
ALL_STADIUMS = []


class Team:
    def __init__(self, name, status):
        self.team_id = name
        self.name = name
        self.status = status
        self.stadium_id = None
        self.ground_share_partner_id = None
        ALL_TEAMS.append(self)


class Stadium:
    def __init__(self, capacity):
        self.stadium_id = "S" + str(len(ALL_STADIUMS) + 1)
        ALL_STADIUMS.append(self)
        self.capacity = capacity
        self.unavailable_dates = []
        self.tenant_ids = []


class League:
    def __init__(self):
        self.matches = []
        self.min_capacity = 1000
        self.teams = ALL_TEAMS
        self.stadiums = ALL_STADIUMS
        self.season_start = date(2026, 8, 1)
        self.season_end = date(2026, 8, 20)


def busy_days(stadium, count):
    for day in range(1, count + 1):
        stadium.unavailable_dates.append(date(2026, 8, day))


def sharing_team(name):
    team = Team(name, "ACTIVE")
    mate = Team("Mate", "ACTIVE")
    old = Stadium(5000)
    old.tenant_ids.append(team.team_id)
    old.tenant_ids.append(mate.team_id)
    team.stadium_id = old.stadium_id
    team.ground_share_partner_id = mate.team_id
    mate.ground_share_partner_id = team.team_id
    return team, mate, old


class TestAssignStadiumStatement(unittest.TestCase):

    def setUp(self):
        ALL_TEAMS.clear()
        ALL_STADIUMS.clear()

    def testBothMissing(self):
        self.assertEqual(assign_stadium(League(), None, None, False),
                         ["stadium does not exist", "team does not exist"])

    def testEverythingWrong(self):
        league = League()
        league.matches.append("A v B")
        team = Team("A", "ACTIVE")
        ground = Stadium(500)
        busy_days(ground, 10)
        ground.tenant_ids.append(Team("B", "WITHDRAWN").team_id)
        ground.tenant_ids.append(Team("C", "ACTIVE").team_id)
        team.stadium_id = ground.stadium_id
        self.assertEqual(len(assign_stadium(league, team, ground, False)), 6)

    def testMoveAndShare(self):
        team, mate, old = sharing_team("A")
        ground = Stadium(5000)
        other = Team("B", "ACTIVE")
        ground.tenant_ids.append(other.team_id)
        self.assertEqual(assign_stadium(League(), team, ground, False), [])
        self.assertEqual((mate.ground_share_partner_id, team.ground_share_partner_id, team.stadium_id), (None, other.team_id, ground.stadium_id))


if __name__ == '__main__':
    unittest.main()
