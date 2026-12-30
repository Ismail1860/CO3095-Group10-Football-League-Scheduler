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

class TestAssignStadiumPath(unittest.TestCase):

class TestAssignStadiumPath(unittest.TestCase):

    def testPath1(self):
        self.assertEqual(assign_stadium(League(), Team("A", "ACTIVE"), None, False), ["stadium does not exist"])

    def testPath2LoopsZero(self):
        self.assertEqual(assign_stadium(League(), Team("A", "ACTIVE"), Stadium(5000), False), [])

    def testPath3LoopsOnce(self):
        team = Team("A", "ACTIVE")
        other = Team("B", "ACTIVE")
        ground = Stadium(5000)
        busy_days(ground, 1)
        ground.tenants.append(other)
        self.assertEqual(assign_stadium(League(), team, ground, False), [])
        self.assertEqual(team.partner, other)

    def testPath4LoopsMany(self):
        ground = Stadium(5000)
        busy_days(ground, 5)
        self.assertEqual(assign_stadium(League(), Team("A", "ACTIVE"), ground, False), [])

    def testPath5(self):
        team = Team("A", "ACTIVE")
        errors = assign_stadium(League(), team, Stadium(999), False)
        self.assertEqual((errors, team.stadium), (["stadium capacity below minimum capacity"], None))

    def testPath6(self):
        ground = Stadium(5000)
        ground.tenants.append(Team("B", "WITHDRAWN"))
        ground.tenants.append(Team("C", "ACTIVE"))
        self.assertEqual(assign_stadium(League(), Team("A", "ACTIVE"), ground, False),
                         ["stadium already has 2 tenants", "cannot share with a withdrawn team"])

    def testPath7(self):
        league = League()
        league.fixtures.append("A v B")
        team, mate, old = sharing_team("A")
        self.assertEqual(assign_stadium(league, team, Stadium(5000), True), [])
        self.assertEqual((mate.partner, team.partner), (None, None))


if __name__ == '__main__':
    unittest.main()