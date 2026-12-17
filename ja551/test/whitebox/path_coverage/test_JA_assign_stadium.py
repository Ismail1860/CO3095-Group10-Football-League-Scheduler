from datetime import date

import pytest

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


def team(name):
    return Team(name, "ACTIVE")


def ground(capacity=5000, tenants=0, days_unavailable=0):
    tenant_list = []
    for number in range(tenants):
        tenant_list.append(team("Tenant " + str(number)))
    dates = []
    for day in range(1, days_unavailable + 1):
        dates.append(date(2026, 8, day))
    return Stadium(capacity, tenant_list, dates)


@pytest.mark.parametrize("step, rejected", [(-1, True), (0, False), (1, False)])
def test_capacity_boundary(step, rejected):
    errors = assign_stadium(League([]), team("Ashford"), ground(capacity=1000 + step))
    assert ("stadium capacity below minimum capacity" in errors) == rejected


@pytest.mark.parametrize("tenants, rejected", [(0, False), (1, False), (2, True)])
def test_tenant_count_boundary(tenants, rejected):
    errors = assign_stadium(League([]), team("Ashford"), ground(tenants=tenants))
    assert ("stadium already has 2 tenants" in errors) == rejected


@pytest.mark.parametrize("days, rejected", [(4, False), (5, False), (6, True)])
def test_unavailable_dates_boundary(days, rejected):
    errors = assign_stadium(League([]), team("Ashford"), ground(days_unavailable=days))
    assert ("stadium is unavailable for more than 25% of the season" in errors) == rejected


@pytest.mark.parametrize("fixtures, force, rejected", [
    ([], False, False), (["match"], False, True), (["match"], True, False)])
def test_fixtures_boundary(fixtures, force, rejected):
    errors = assign_stadium(League(fixtures), team("Ashford"), ground(), force)
    assert ("existing fixtures generated, administrator should edit this" in errors) == rejected

    ""