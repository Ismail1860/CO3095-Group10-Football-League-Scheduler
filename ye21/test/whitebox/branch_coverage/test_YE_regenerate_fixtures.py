"""Yousef-8: White-box branch coverage tests."""

from copy import deepcopy
from datetime import date

import league.fixtures.YE_regenerate_fixtures as regen_module

from league.constants import CheckStatus, TeamStatus
from league.models import CheckResult, League, Match, Team


TODAY = date(2026, 7, 1)
START = date(2026, 9, 1)
END = date(2027, 5, 31)


def make_league():
    teams = [
        Team("A", "Arsenal", "ARS", status=TeamStatus.ACTIVE),
        Team("B", "Chelsea", "CHE", status=TeamStatus.ACTIVE),
        Team("C", "Liverpool", "LIV", status=TeamStatus.ACTIVE),
        Team("D", "Everton", "EVE", status=TeamStatus.ACTIVE),
        Team("E", "Fulham", "FUL", status=TeamStatus.ACTIVE),
    ]

    league = League(
        name="Test League",
        team_count=5,
        fmt="single",
        season_start=START,
        season_end=END,
        win_points=3,
        draw_points=1,
        loss_points=0,
        teams=teams,
        generated_team_ids=["A", "B", "C", "D"],
    )

    league.matches = [
        Match(
            match_id="OLD1",
            round_no=1,
            home_team_id="A",
            away_team_id="B",
            stadium_id="S1",
            match_date=date(2026, 9, 5),
        )
    ]

    return league


def fake_builder(league, today):
    league.matches = [
        Match(
            match_id="NEW1",
            round_no=1,
            home_team_id="A",
            away_team_id="C",
            stadium_id="S1",
            match_date=date(2026, 9, 12),
        )
    ]

    league.byes = [(1, "E")]
    league.generated_team_ids = ["A", "B", "C", "D", "E"]

    return True, ["Generated"]


def valid_result(**kwargs):
    return CheckResult(CheckStatus.VALID, [])


def invalid_result(**kwargs):
    return CheckResult(
        CheckStatus.INVALID,
        ["Invalid regenerated schedule"],
    )


def test_builder_failure_restores_previous_state(monkeypatch):
    league = make_league()

    old_matches = deepcopy(league.matches)
    old_ids = deepcopy(league.generated_team_ids)

    def failing_builder(league, today):
        league.matches = []
        league.generated_team_ids = ["X"]
        return False, ["Generation failed"]

    monkeypatch.setattr(
        regen_module,
        "generate_fixture_list",
        failing_builder,
    )

    success, errors = regen_module.regenerate_fixtures(
        league,
        TODAY,
        "Team joined",
    )

    assert success is False
    assert league.matches == old_matches
    assert league.generated_team_ids == old_ids
    assert errors


def test_validation_failure_restores_fixtures(monkeypatch):
    league = make_league()

    league.matches.append(
        Match("OLD2", 2, "C", "D")
    )

    old_matches = deepcopy(league.matches)
    old_byes = deepcopy(league.byes)

    monkeypatch.setattr(
        regen_module,
        "generate_fixture_list",
        fake_builder,
    )

    monkeypatch.setattr(
        regen_module,
        "validate_fixtures",
        invalid_result,
    )

    success, errors = regen_module.regenerate_fixtures(
        league,
        TODAY,
        "Team joined",
    )

    assert success is False
    assert league.matches == old_matches
    assert league.byes == old_byes
    assert any(
        "validation" in error.lower()
        for error in errors
    )


def test_successful_regeneration_logs_reason(monkeypatch):
    league = make_league()

    league.matches.append(
        Match("OLD2", 2, "C", "D")
    )

    monkeypatch.setattr(
        regen_module,
        "generate_fixture_list",
        fake_builder,
    )

    monkeypatch.setattr(
        regen_module,
        "validate_fixtures",
        valid_result,
    )

    success, messages = regen_module.regenerate_fixtures(
        league,
        TODAY,
        "Fulham joined",
    )

    assert success is True
    assert league.generated_team_ids == ["A", "B", "C", "D", "E"]
    assert len(league.byes) == 1
    assert len(league.log) == 1
    assert league.log[0].source == "Yousef-8"
    assert "Fulham joined" in league.log[0].message


def test_even_team_count_removes_byes(monkeypatch):
    league = make_league()

    league.teams[-1].status = TeamStatus.WITHDRAWN
    league.generated_team_ids = ["A", "B", "C", "D", "E"]

    league.byes = [(1, "E")]

    league.matches.append(
        Match("OLD2", 2, "C", "D")
    )

    def even_builder(league, today):
        league.matches = [
            Match(
                match_id="NEW1",
                round_no=1,
                home_team_id="A",
                away_team_id="B",
                match_date=date(2026, 9, 5),
            )
        ]

        league.byes = []
        league.generated_team_ids = ["A", "B", "C", "D"]

        return True, []

    monkeypatch.setattr(
        regen_module,
        "generate_fixture_list",
        even_builder,
    )

    monkeypatch.setattr(
        regen_module,
        "validate_fixtures",
        valid_result,
    )

    success, messages = regen_module.regenerate_fixtures(
        league,
        TODAY,
        "Fulham withdrew",
    )

    assert success is True
    assert league.byes == []
    assert "E" not in league.generated_team_ids


def test_exception_restores_previous_state(monkeypatch):
    league = make_league()

    original_matches = deepcopy(league.matches)
    original_ids = deepcopy(league.generated_team_ids)

    def crashing_builder(league, today):
        league.matches = []
        league.generated_team_ids = []
        raise RuntimeError("Unexpected generator failure")

    monkeypatch.setattr(
        regen_module,
        "generate_fixture_list",
        crashing_builder,
    )

    success, errors = regen_module.regenerate_fixtures(
        league,
        TODAY,
        "Team added",
    )

    assert success is False
    assert league.matches == original_matches
    assert league.generated_team_ids == original_ids
    assert errors