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


class TestAssignStadiumSymbolic(unittest.TestCase):

    def testPathP1(self):
        self.assertEqual(assign_stadium(League(), None, Stadium(5000), False), ["team does not exist"])

    def testPathP2(self):
        league = League()
        league.fixtures.append("A v B")
        self.assertEqual(assign_stadium(league, Team("A", "ACTIVE"), Stadium(5000), False),
                         ["existing fixtures generated, administrator should edit this"])

    def testPathP3(self):
        self.assertEqual(assign_stadium(League(), Team("A", "ACTIVE"), Stadium(800), False),
                         ["stadium capacity below minimum capacity"])

    def testPathP4(self):
        ground = Stadium(5000)
        busy_days(ground, 6)
        self.assertEqual(assign_stadium(League(), Team("A", "ACTIVE"), ground, False),
                         ["stadium is unavailable for more than 25% of the season"])

    def testPathP5(self):
        team = Team("A", "ACTIVE")
        assign_stadium(League(), team, Stadium(5000), False)
        self.assertEqual(team.partner, None)

    def testPathP6(self):
        team = Team("A", "ACTIVE")
        other = Team("B", "ACTIVE")
        ground = Stadium(5000)
        ground.tenants.append(other)
        assign_stadium(League(), team, ground, False)
        self.assertEqual(other.partner, team)

    def testPathP7(self):
        ground = Stadium(5000)
        ground.tenants.append(Team("B", "WITHDRAWN"))
        self.assertEqual(assign_stadium(League(), Team("A", "ACTIVE"), ground, False),
                         ["cannot share with a withdrawn team"])

    def testPathP8(self):
        team, mate, old = sharing_team("A")
        assign_stadium(League(), team, Stadium(5000), False)
        self.assertEqual(old.tenants, [mate])


if __name__ == '__main__':
    unittest.main()
    ""
