"""Yousef-8: Black-box equivalence partitioning tests."""

from datetime import date

from league.constants import TeamStatus
from league.models import League, Team
from league.fixtures.YE_regenerate_fixtures import regenerate_fixtures


TODAY = date(2026, 7, 1)
START = date(2026, 9, 1)
END = date(2027, 5, 31)


def make_league():
    teams = [
        Team("A", "Arsenal", "ARS", status=TeamStatus.ACTIVE),
        Team("B", "Chelsea", "CHE", status=TeamStatus.ACTIVE),
        Team("C", "Liverpool", "LIV", status=TeamStatus.ACTIVE),
        Team("D", "Everton", "EVE", status=TeamStatus.ACTIVE),
    ]

    return League(
        name="Test League",
        team_count=4,
        fmt="single",
        season_start=START,
        season_end=END,
        win_points=3,
        draw_points=1,
        loss_points=0,
        teams=teams,
        generated_team_ids=["A", "B", "C", "D"],
    )


def test_reject_after_season_starts():
    league = make_league()

    result, errors = regenerate_fixtures(
        league,
        date(2026, 9, 2),
        "Team changed",
    )

    assert result is False
    assert errors


def test_reject_on_season_start():
    league = make_league()

    result, errors = regenerate_fixtures(
        league,
        START,
        "Team changed",
    )

    assert result is False
    assert errors


def test_reject_no_team_changes():
    league = make_league()

    result, errors = regenerate_fixtures(
        league,
        TODAY,
        "No changes",
    )

    assert result is False
    assert any(
        "No team changes" in message
        for message in errors
    )


def test_reject_too_few_active_teams():
    league = make_league()

    for team in league.teams[1:]:
        team.status = TeamStatus.WITHDRAWN

    result, errors = regenerate_fixtures(
        league,
        TODAY,
        "Teams withdrew",
    )

    assert result is False
    assert any(
        "At least two" in message
        for message in errors
    )


def test_reject_duplicate_active_teams():
    league = make_league()

    league.teams.append(
        Team("A", "Duplicate Arsenal", "DUP")
    )

    result, errors = regenerate_fixtures(
        league,
        TODAY,
        "Duplicate team",
    )

    assert result is False
    assert errors


def test_reject_missing_season_start():
    league = make_league()
    league.season_start = None

    result, errors = regenerate_fixtures(
        league,
        TODAY,
        "Season date missing",
    )

    assert result is False
    assert errors