import unittest
from datetime import date

from league.setup.JA_assign_stadium import assign_stadium

ALL_TEAMS = []
ALL_STADIUMS = []


class Team:
    def __init__(self, name, status="ACTIVE"):
        self.team_id = name
        self.name = name
        self.status = status
        self.stadium_id = None
        self.ground_share_partner_id = None
        ALL_TEAMS.append(self)


class Stadium:
    def __init__(self, capacity=5000):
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

def frame(forced, partner, old_stadium):
    league = League()
    team = Team("A")
    ground = Stadium()
    if forced:
        league.matches = ["A v B"]
    if partner:
        ground.tenant_ids = [Team("B").team_id]
    old = None
    if old_stadium:
        old = Stadium()
        assign_stadium(League(), team, old)
    errors = assign_stadium(league, team, ground, forced)
    return team, ground, old, errors


class TestAssignStadiumCategoryPartition(unittest.TestCase):

    def setUp(self):
        ALL_TEAMS.clear()
        ALL_STADIUMS.clear()

    def testFrame1(self):
        self.assertIn("stadium does not exist", assign_stadium(League(), Team("A"), None))

    def testFrame2(self):
        self.assertIn("team does not exist", assign_stadium(League(), None, Stadium()))

    def testFrame3(self):
        league = League()
        league.matches = ["A v B"]
        self.assertIn("existing fixtures generated, administrator should edit this",
                      assign_stadium(league, Team("A"), Stadium()))

    def testFrame4(self):
        team = Team("A")
        ground = Stadium()
        assign_stadium(League(), team, ground)
        self.assertIn("team already uses this stadium", assign_stadium(League(), team, ground))

    def testFrame5(self):
        self.assertIn("stadium capacity below minimum capacity", assign_stadium(League(), Team("A"), Stadium(100)))

    def testFrame6(self):
        ground = Stadium()
        busy_days(ground, 8)
        self.assertIn("stadium is unavailable for more than 25% of the season",
                      assign_stadium(League(), Team("A"), ground))

    def testFrame7(self):
        ground = Stadium()
        ground.tenant_ids = [Team("B", "WITHDRAWN").team_id]
        self.assertIn("cannot share with a withdrawn team", assign_stadium(League(), Team("A"), ground))

    def testFrame8(self):
        ground = Stadium()
        ground.tenant_ids = [Team("B").team_id, Team("C").team_id]
        self.assertIn("stadium already has 2 tenants", assign_stadium(League(), Team("A"), ground))

    def testFrame9(self):
        team, ground, old, errors = frame(False, False, False)
        self.assertEqual((errors, team.stadium_id), ([], ground.stadium_id))

    def testFrame10(self):
        team, ground, old, errors = frame(False, False, True)
        self.assertEqual((errors, old.tenant_ids), ([], []))

    def testFrame11(self):
        team, ground, old, errors = frame(False, True, False)
        self.assertEqual((errors, team.ground_share_partner_id), ([], "B"))

    def testFrame12(self):
        team, ground, old, errors = frame(False, True, True)
        self.assertEqual((errors, team.ground_share_partner_id, old.tenant_ids), ([], "B", []))

    def testFrame13(self):
        team, ground, old, errors = frame(True, False, False)
        self.assertEqual(errors, [])

    def testFrame14(self):
        team, ground, old, errors = frame(True, False, True)
        self.assertEqual((errors, old.tenant_ids), ([], []))

    def testFrame15(self):
        team, ground, old, errors = frame(True, True, False)
        self.assertEqual((errors, team.ground_share_partner_id), ([], "B"))

    def testFrame16(self):
        team, ground, old, errors = frame(True, True, True)
        self.assertEqual((errors, team.ground_share_partner_id, old.tenant_ids), ([], "B", []))


if __name__ == '__main__':
    unittest.main()

