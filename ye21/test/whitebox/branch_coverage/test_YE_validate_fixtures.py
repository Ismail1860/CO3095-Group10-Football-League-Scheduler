"""Yousef-7: White-box branch coverage tests."""

from datetime import date

from league.fixtures.YE_validate_fixtures import validate_fixtures
from league.models import Match
from league.constants import CheckStatus


def make_match(mid, round_no, home, away):
    return Match(
        match_id=mid,
        round_no=round_no,
        home_team_id=home,
        away_team_id=away,
        stadium_id=home,
        match_date=date(2026, 9, round_no),
    )


def check(matches, **overrides):
    args = dict(
        fixtures=matches,
        team_ids=["A", "B"],
        fmt="double",
        season_start=date(2026, 9, 1),
        season_end=date(2027, 5, 31),
        byes=[],
        derby_pairs=[],
    )

    args.update(overrides)
    return validate_fixtures(**args)


def valid_double():
    return [
        make_match("M1", 1, "A", "B"),
        make_match("M2", 2, "B", "A"),
    ]


def test_valid_branch():
    result = check(valid_double())

    assert result.status == CheckStatus.VALID


def test_invalid_format_branch():
    result = check(valid_double(), fmt="invalid")

    assert result.status == CheckStatus.INVALID


def test_missing_season_date_branch():
    result = check(
        valid_double(),
        season_start=None,
    )

    assert result.status == CheckStatus.INVALID


def test_invalid_season_range_branch():
    result = check(
        valid_double(),
        season_start=date(2027, 6, 1),
    )

    assert result.status == CheckStatus.INVALID


def test_home_away_imbalance_branch():
    matches = [
        make_match("M1", 1, "A", "B"),
        make_match("M2", 2, "A", "B"),
    ]

    result = check(matches)

    assert result.status == CheckStatus.INVALID


def test_missing_pair_branch():
    result = check([])

    assert result.status == CheckStatus.INVALID


def test_derby_warning_branch():
    result = check(
        valid_double(),
        derby_pairs=[("A", "B")],
    )

    assert result.status == CheckStatus.VALID_WITH_WARNINGS


def test_invalid_gap_branch():
    result = check(
        valid_double(),
        min_gap=0,
    )

    assert result.status == CheckStatus.INVALID