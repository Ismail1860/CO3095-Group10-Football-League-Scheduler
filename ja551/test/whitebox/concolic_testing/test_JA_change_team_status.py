from datetime import date, timedelta

import pytest

from league.setup.JA_create_league import create_league


START = date(2026, 8, 1)


def make(name="Sunday", team_count=10, weeks=40, fmt="single",
         win_pts=3, draw_pts=2, loss_pts=0):
    return create_league(name, team_count, START,
                         START + timedelta(weeks=weeks), fmt,
                         win_pts, draw_pts, loss_pts, ["Cup"])


@pytest.mark.parametrize("name, expected", [
    ("   ", ["name must not be empty"]),
    ("Cup", ["name in use by another league"]),
    ("Sunday", [])])
def test_name_partition(name, expected):
    league, errors = make(name=name)
    assert errors == expected


@pytest.mark.parametrize("count, expected", [
    (3, ["there are less teams than the minimum"]),
    (25, ["there are more teams than the maximum"]),
    (10, []),
    (9, [])])
def test_team_count_partition(count, expected):
    league, errors = make(team_count=count)
    assert errors == expected


@pytest.mark.parametrize("fmt, expected", [
    ("single", []),
    ("double", []),
    ("triple", ["fmt must be single or double"])])
def test_format_partition(fmt, expected):
    league, errors = make(fmt=fmt)
    assert errors == expected


@pytest.mark.parametrize("weeks, expected", [
    (-1, ["start date must be before end date"]),
    (8, ["season is too short: needs at least 9 weeks"]),
    (40, [])])
def test_dates_partition(weeks, expected):
    league, errors = make(weeks=weeks)
    assert errors == expected


@pytest.mark.parametrize("win, expected", [
    (2, ["a win must be worth more than a draw"]),
    (3, [])])
def test_win_partition(win, expected):
    league, errors = make(win_pts=win)
    assert errors == expected


@pytest.mark.parametrize("loss, expected", [
    (0, []),
    (1, []),
    (2, ["a loss must be 0 or worth less than a draw"])])
def test_loss_partition(loss, expected):
    league, errors = make(loss_pts=loss)
    assert errors == expected


@pytest.mark.parametrize("count", [10, 9])
@pytest.mark.parametrize("fmt", ["single", "double"])
@pytest.mark.parametrize("loss", [0, 1])
def test_valid_frames(count, fmt, loss):
    league, errors = make(team_count=count, fmt=fmt, loss_pts=loss)
    assert league is not None
    assert errors == []

    ""