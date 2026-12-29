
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
    def __init__(self, capacity, tenants, unavailable_dates):
        self.capacity = capacity
        self.tenants = tenants
        self.unavailable_dates = unavailable_dates


class League:
    def __init__(self, fixtures):
        self.fixtures = fixtures
        self.min_capacity = 1000
        self.start_date = date(2026, 8, 1)
        self.end_date = date(2026, 8, 20)


def busy_days(stadium, count):
    for day in range(1, count + 1):
        stadium.unavailable_dates.append(date(2026, 8, day))


class TestAssignStadiumBVA(unittest.TestCase):

    def testCapacity999(self):
        self.assertIn("stadium capacity below minimum capacity",
                      assign_stadium(League([]), Team("A", "ACTIVE"), Stadium(999, [], []), False))

    def testCapacity1000(self):
        self.assertEqual(assign_stadium(League([]), Team("A", "ACTIVE"), Stadium(1000, [], []), False), [])

    def testCapacity1001(self):
        self.assertEqual(assign_stadium(League([]), Team("A", "ACTIVE"), Stadium(1001, [], []), False), [])

    def testFiveDays(self):
        ground = Stadium(5000, [], [])
        busy_days(ground, 5)
        self.assertEqual(assign_stadium(League([]), Team("A", "ACTIVE"), ground, False), [])

    def testSixDays(self):
        ground = Stadium(5000, [], [])
        busy_days(ground, 6)
        self.assertIn("stadium is unavailable for more than 25% of the season",
                      assign_stadium(League([]), Team("A", "ACTIVE"), ground, False))

    def testDayBeforeSeasonNotCounted(self):
        ground = Stadium(5000, [], [])
        busy_days(ground, 5)
        ground.unavailable_dates.append(date(2026, 7, 31))
        self.assertEqual(assign_stadium(League([]), Team("A", "ACTIVE"), ground, False), [])

    def testLastDayCounted(self):
        ground = Stadium(5000, [], [])
        busy_days(ground, 5)
        ground.unavailable_dates.append(date(2026, 8, 20))
        self.assertIn("stadium is unavailable for more than 25% of the season",
                      assign_stadium(League([]), Team("A", "ACTIVE"), ground, False))

    def testZeroTenants(self):
        self.assertEqual(assign_stadium(League([]), Team("A", "ACTIVE"), Stadium(5000, [], []), False), [])

    def testOneTenant(self):
        ground = Stadium(5000, [Team("B", "ACTIVE")], [])
        self.assertEqual(assign_stadium(League([]), Team("A", "ACTIVE"), ground, False), [])

    def testTwoTenants(self):
        ground = Stadium(5000, [Team("B", "ACTIVE"), Team("C", "ACTIVE")], [])
        self.assertIn("stadium already has 2 tenants",
                      assign_stadium(League([]), Team("A", "ACTIVE"), ground, False))


if __name__ == '__main__':
    unittest.main()

""