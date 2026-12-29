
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



class TestAssignStadiumConcolic(unittest.TestCase):


    def testRun1(self):
        self.assertEqual(assign_stadium(League(), Team("A", "ACTIVE"), Stadium(5000), False), [])


    def testRun2(self):
        ground = Stadium(5000)
        ground.tenants.append(Team("B", "ACTIVE"))
        self.assertEqual(assign_stadium(League(), Team("A", "ACTIVE"), ground, False), [])

    def testRun3(self):
        ground = Stadium(5000)
        ground.tenants.append(Team("B", "WITHDRAWN"))
        self.assertEqual(assign_stadium(League(), Team("A", "ACTIVE"), ground, False),
                         ["cannot share with a withdrawn team"])

    def testRun4(self):
        ground = Stadium(5000)
        busy_days(ground, 6)
        self.assertEqual(assign_stadium(League(), Team("A", "ACTIVE"), ground, False),
                         ["stadium is unavailable for more than 25% of the season"])

    def testRun5(self):
        self.assertEqual(assign_stadium(League(), Team("A", "ACTIVE"), Stadium(999), False),
                         ["stadium capacity below minimum capacity"])

    def testRun6(self):
        league = League()
        league.fixtures.append("A v B")
        self.assertEqual(assign_stadium(league, Team("A", "ACTIVE"), Stadium(5000), False),
                         ["existing fixtures generated, administrator should edit this"])

    def testRun7(self):
        self.assertEqual(assign_stadium(League(), None, Stadium(5000), False), ["team does not exist"])

    def testRun8(self):
        team, mate, old = sharing_team("A")
        self.assertEqual(assign_stadium(League(), team, Stadium(5000), False), [])


if __name__ == '__main__':
    unittest.main()
    ""