import unittest
from datetime import date

from league.setup.JA_assign_stadium import assign_stadium


class Team:
    def __init__(self, name, status="ACTIVE"):
        self.name = name
        self.status = status
        self.stadium = None
        self.partner = None


class Stadium:
    def __init__(self, capacity=5000):
        self.capacity = capacity
        self.unavailable_dates = []
        self.tenants = []


class League:
    def __init__(self):
        self.fixtures = []
        self.min_capacity = 1000
        self.start_date = date(2026, 8, 1)
        self.end_date = date(2026, 8, 20)


def busy_days(stadium, count):
    for day in range(1, count + 1):
        stadium.unavailable_dates.append(date(2026, 8, day))


class TestAssignStadiumEP(unittest.TestCase):
    def testValid(self):
        team = Team("A")
        ground = Stadium()
        self.assertEqual(assign_stadium(League(), team, ground), [])
        self.assertEqual(team.stadium, ground)

    def testNoStadium(self):
        self.assertIn("stadium does not exist", assign_stadium(League(), Team("A"), None))

    def testNoTeam(self):
        self.assertIn("team does not exist", assign_stadium(League(), None, Stadium()))

    def testFixturesNotForced(self):
        league = League()
        league.fixtures = ["A v B"]
        self.assertIn("existing fixtures generated, administrator should edit this",
                      assign_stadium(league, Team("A"), Stadium()))
    def testFixturesForced(self):
        league = League()
        league.fixtures = ["A v B"]
        self.assertEqual(assign_stadium(league, Team("A"), Stadium(), True), [])


    def testSameStadium(self):
        team = Team("A")
        ground = Stadium()
        assign_stadium(League(), team, ground)
        self.assertIn("team already uses this stadium", assign_stadium(League(), team, ground))

    def testLowCapacity(self):
        self.assertIn("stadium capacity below minimum capacity", assign_stadium(League(), Team("A"), Stadium(500)))

    def testOftenUnavailable(self):
        ground = Stadium()
        busy_days(ground, 10)
        self.assertIn("stadium is unavailable for more than 25% of the season",
                      assign_stadium(League(), Team("A"), ground))

    def testTwoTenants(self):
        ground = Stadium()
        ground.tenants = [Team("B"), Team("C")]
        self.assertIn("stadium already has 2 tenants", assign_stadium(League(), Team("A"), ground))

    def testWithdrawnTenant(self):
        ground = Stadium()
        ground.tenants = [Team("B", "WITHDRAWN")]
        self.assertIn("cannot share with a withdrawn team", assign_stadium(League(), Team("A"), ground))

    def testGroundShare(self):
        team = Team("A")
        other = Team("B")
        ground = Stadium()
        ground.tenants = [other]
        assign_stadium(League(), team, ground)
        self.assertEqual((team.partner, other.partner), (other, team))

    def testOldStadiumReleased(self):
        team = Team("A")
        old = Stadium()
        assign_stadium(League(), team, old)
        assign_stadium(League(), team, Stadium())
        self.assertEqual(old.tenants, [])


if __name__ == '__main__':
    unittest.main()
""