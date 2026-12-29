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

def frame(forced, partner, old_stadium):
    league = League()
    team = Team("A")
    ground = Stadium()
    if forced:
        league.fixtures = ["A v B"]
    if partner:
        ground.tenants = [Team("B")]
    old = None
    if old_stadium:
        old = Stadium()
        assign_stadium(League(), team, old)
    errors = assign_stadium(league, team, ground, forced)
    return team, ground, old, errors


class TestAssignStadiumCategoryPartition(unittest.TestCase):

    def testFrame1(self):
        self.assertIn("stadium does not exist", assign_stadium(League(), Team("A"), None))

    def testFrame2(self):
        self.assertIn("team does not exist", assign_stadium(League(), None, Stadium()))

    def testFrame3(self):
        league = League()
        league.fixtures = ["A v B"]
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
        ground.tenants = [Team("B", "WITHDRAWN")]
        self.assertIn("cannot share with a withdrawn team", assign_stadium(League(), Team("A"), ground))

    def testFrame8(self):
        ground = Stadium()
        ground.tenants = [Team("B"), Team("C")]
        self.assertIn("stadium already has 2 tenants", assign_stadium(League(), Team("A"), ground))

    def testFrame9(self):
        team, ground, old, errors = frame(False, False, False)
        self.assertEqual((errors, team.stadium), ([], ground))

    def testFrame10(self):
        team, ground, old, errors = frame(False, False, True)
        self.assertEqual((errors, old.tenants), ([], []))

    def testFrame11(self):
        team, ground, old, errors = frame(False, True, False)
        self.assertEqual((errors, team.partner.name), ([], "B"))

    def testFrame12(self):
        team, ground, old, errors = frame(False, True, True)
        self.assertEqual((errors, team.partner.name, old.tenants), ([], "B", []))

    def testFrame13(self):
        team, ground, old, errors = frame(True, False, False)
        self.assertEqual(errors, [])

    def testFrame14(self):
        team, ground, old, errors = frame(True, False, True)
        self.assertEqual((errors, old.tenants), ([], []))

    def testFrame15(self):
        team, ground, old, errors = frame(True, True, False)
        self.assertEqual((errors, team.partner.name), ([], "B"))

    def testFrame16(self):
        team, ground, old, errors = frame(True, True, True)
        self.assertEqual((errors, team.partner.name, old.tenants), ([], "B", []))


if __name__ == '__main__':
    unittest.main()

""