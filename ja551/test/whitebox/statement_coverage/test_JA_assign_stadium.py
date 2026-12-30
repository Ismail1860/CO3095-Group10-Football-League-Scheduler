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


class TestAssignStadiumStatement(unittest.TestCase):

    def testBothMissing(self):
        self.assertEqual(assign_stadium(League(), None, None, False),
                         ["stadium does not exist", "team does not exist"])

    def testEverythingWrong(self):
        league = League()
        league.fixtures.append("A v B")
        team = Team("A", "ACTIVE")
        ground = Stadium(500)
        busy_days(ground, 10)
        ground.tenants.append(Team("B", "WITHDRAWN"))
        ground.tenants.append(Team("C", "ACTIVE"))
        team.stadium = ground
        self.assertEqual(len(assign_stadium(league, team, ground, False)), 6)

    def testMoveAndShare(self):
        team, mate, old = sharing_team("A")
        ground = Stadium(5000)
        other = Team("B", "ACTIVE")
        ground.tenants.append(other)
        self.assertEqual(assign_stadium(League(), team, ground, False), [])
        self.assertEqual((mate.partner, team.partner, team.stadium), (None, other, ground))


if __name__ == '__main__':
    unittest.main()

""