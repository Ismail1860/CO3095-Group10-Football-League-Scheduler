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

class TestAssignStadiumPath(unittest.TestCase):

    def setUp(self):
        ALL_TEAMS.clear()
        ALL_STADIUMS.clear()

    def testPath1(self):
        self.assertEqual(assign_stadium(League(), Team("A", "ACTIVE"), None, False), ["stadium does not exist"])

    def testPath2LoopsZero(self):
        self.assertEqual(assign_stadium(League(), Team("A", "ACTIVE"), Stadium(5000), False), [])

    def testPath3LoopsOnce(self):
        team = Team("A", "ACTIVE")
        other = Team("B", "ACTIVE")
        ground = Stadium(5000)
        busy_days(ground, 1)
        ground.tenant_ids.append(other.team_id)
        self.assertEqual(assign_stadium(League(), team, ground, False), [])
        self.assertEqual(team.ground_share_partner_id, other.team_id)

    def testPath4LoopsMany(self):
        ground = Stadium(5000)
        busy_days(ground, 5)
        self.assertEqual(assign_stadium(League(), Team("A", "ACTIVE"), ground, False), [])

    def testPath5(self):
        team = Team("A", "ACTIVE")
        errors = assign_stadium(League(), team, Stadium(999), False)
        self.assertEqual((errors, team.stadium_id), (["stadium capacity below minimum capacity"], None))

    def testPath6(self):
        ground = Stadium(5000)
        ground.tenant_ids.append(Team("B", "WITHDRAWN").team_id)
        ground.tenant_ids.append(Team("C", "ACTIVE").team_id)
        self.assertEqual(assign_stadium(League(), Team("A", "ACTIVE"), ground, False),
                         ["stadium already has 2 tenants", "cannot share with a withdrawn team"])

    def testPath7(self):
        league = League()
        league.matches.append("A v B")
        team, mate, old = sharing_team("A")
        self.assertEqual(assign_stadium(league, team, Stadium(5000), True), [])
        self.assertEqual((mate.ground_share_partner_id, team.ground_share_partner_id), (None, None))


if __name__ == '__main__':
    unittest.main()