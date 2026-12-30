import unittest
from datetime import date

from league.setup.JA_assign_stadium import assign_stadium


class Team:
    def __init__(self, name, status):
        self.name = name
        self.status = status
        self.stadium = None
        self.partner = None


class Stadium:
    def __init__(self, capacity):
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


def sharing_team(name):
    team = Team(name, "ACTIVE")
    mate = Team("Mate", "ACTIVE")
    old = Stadium(5000)
    old.tenants.append(team)
    old.tenants.append(mate)
    team.stadium = old
    team.partner = mate
    mate.partner = team
    return team, mate, old


class TestAssignStadiumBranch(unittest.TestCase):

    def testStadiumNoneTrue(self):
        self.assertEqual(assign_stadium(League(), Team("A", "ACTIVE"), None, False), ["stadium does not exist"])

    def testTeamNoneTrue(self):
        self.assertEqual(assign_stadium(League(), None, Stadium(5000), False), ["team does not exist"])

    def testAllFalse(self):
        self.assertEqual(assign_stadium(League(), Team("A", "ACTIVE"), Stadium(5000), False), [])

    def testFixturesNotForcedTrue(self):
        league = League()
        league.fixtures.append("A v B")
        self.assertEqual(assign_stadium(league, Team("A", "ACTIVE"), Stadium(5000), False),
                         ["existing fixtures generated, administrator should edit this"])

    def testFixturesForcedFalse(self):
        league = League()
        league.fixtures.append("A v B")
        self.assertEqual(assign_stadium(league, Team("A", "ACTIVE"), Stadium(5000), True), [])

    def testSameStadiumTrue(self):
        team = Team("A", "ACTIVE")
        ground = Stadium(5000)
        team.stadium = ground
        ground.tenants.append(team)
        self.assertIn("team already uses this stadium", assign_stadium(League(), team, ground, False))

    def testCapacityTrue(self):
        self.assertEqual(assign_stadium(League(), Team("A", "ACTIVE"), Stadium(999), False),
                         ["stadium capacity below minimum capacity"])

    def testUnavailableTrue(self):
        ground = Stadium(5000)
        busy_days(ground, 6)
        ground.unavailable_dates.append(date(2026, 7, 1))
        self.assertEqual(assign_stadium(League(), Team("A", "ACTIVE"), ground, False),
                         ["stadium is unavailable for more than 25% of the season"])

    def testDayAfterSeasonFalse(self):
        ground = Stadium(5000)
        ground.unavailable_dates.append(date(2026, 9, 1))
        self.assertEqual(assign_stadium(League(), Team("A", "ACTIVE"), ground, False), [])


    def testTwoTenantsTrue(self):
        ground = Stadium(5000)
        ground.tenants.append(Team("B", "ACTIVE"))
        ground.tenants.append(Team("C", "ACTIVE"))
        self.assertEqual(assign_stadium(League(), Team("A", "ACTIVE"), ground, False),
                         ["stadium already has 2 tenants"])


    def testWithdrawnTrue(self):
        ground = Stadium(5000)
        ground.tenants.append(Team("B", "WITHDRAWN"))
        self.assertEqual(assign_stadium(League(), Team("A", "ACTIVE"), ground, False),
                         ["cannot share with a withdrawn team"])

    def testOldPartnerShareTrue(self):
        team, mate, old = sharing_team("A")
        ground = Stadium(5000)
        other = Team("B", "ACTIVE")
        ground.tenants.append(other)
        assign_stadium(League(), team, ground, False)
        self.assertEqual((old.tenants, mate.partner, team.partner), ([mate], None, other))


    def testOldNoPartner(self):
        team = Team("A", "ACTIVE")
        old = Stadium(5000)
        old.tenants.append(team)
        team.stadium = old
        assign_stadium(League(), team, Stadium(5000), False)
        self.assertEqual(old.tenants, [])


if __name__ == '__main__':
    unittest.main()
""