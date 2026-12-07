from datetime import date, timedelta

import pytest

from league.setup.JA_create_league import create_league


START = date(2026, 8, 1)

def make(name="Sunday", team_count=10, weeks=40, fmt="single",
         win_pts=3, draw_pts=1, loss_pts=0):
    return create_league(name, team_count, START,
                         START + timedelta(weeks=weeks), fmt,
                         win_pts, draw_pts, loss_pts, ["Cup"])

@pytest.mark.parametrize("count, rejected", [(3, True), (4, False), (5, False)])
def test_team_count_minimum_boundary(count, rejected):
    league, errors = make(team_count=count)
    assert ("there are less teams than the minimum" in errors) == rejected


@pytest.mark.parametrize("count, rejected", [(23, False), (24, False), (25, True)])
def test_team_count_maximum_boundary(count, rejected):
    league, errors = make(team_count=count)
    assert ("there are more teams than the maximum" in errors) == rejected


@pytest.mark.parametrize("days, rejected", [(-1, True), (0, True), (1, False)])
def test_end_date_boundary(days, rejected):
    league, errors = create_league("Sunday", 10, START,
                                   START + timedelta(days=days), "single",
                                   3, 1, 0, ["Cup"])
    assert ("start date must be before end date" in errors) == rejected


@pytest.mark.parametrize("fmt, needed", [("single", 9), ("double", 18)])
@pytest.mark.parametrize("step, rejected", [(-1, True), (0, False), (1, False)])
def test_season_length_boundary(fmt, needed, step, rejected):
    league, errors = make(weeks=needed + step, fmt=fmt)
    assert (league is None) == rejected

@pytest.mark.parametrize("count, needed", [(9, 9), (11, 11)])
@pytest.mark.parametrize("step, rejected", [(-1, True), (0, False), (1, False)])
def test_season_length_odd_teams_boundary(count, needed, step, rejected):
    league, errors = make(team_count=count, weeks=needed + step)
    assert (league is None) == rejected


@pytest.mark.parametrize("draw", [1, 0, 5])
@pytest.mark.parametrize("step, rejected", [(-1, True), (0, True), (1, False)])
def test_win_points_boundary(draw, step, rejected):
    league, errors = make(win_pts=draw + step, draw_pts=draw, loss_pts=0)
    assert ("a win must be worth more than a draw" in errors) == rejected


@pytest.mark.parametrize("draw", [2, 5])
@pytest.mark.parametrize("step, rejected", [(-1, False), (0, True), (1, True)])
def test_loss_points_boundary(draw, step, rejected):
    league, errors = make(win_pts=10, draw_pts=draw, loss_pts=draw + step)
    assert ("a loss must be 0 or worth less than a draw" in errors) == rejected

@pytest.mark.parametrize("draw, rejected", [(0, False), (1, False)])
def test_loss_of_zero_boundary(draw, rejected):
    league, errors = make(win_pts=3, draw_pts=draw, loss_pts=0)
    assert ("a loss must be 0 or worth less than a draw" in errors) == rejected