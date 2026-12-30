"""Yousef-7: Black-box equivalence partitioning tests.

Owner: Yousef Rwis
Function: validate_fixtures
Tool: pytest
"""

from datetime import date

from league.fixtures.YE_validate_fixtures import validate_fixtures
from league.models import Match
from league.constants import CheckStatus


START = date(2026, 8, 1)
END = date(2027, 5, 31)


def create_match(mid, round_no, home, away, stadium):
    return Match(
        match_id=mid,
        round_no=round_no,
        home_team_id=home,
        away_team_id=away,
        stadium_id=stadium,
        match_date=date(2026, 8, round_no + 1),
    )


def valid_fixtures():
    """Create a balanced four-team single round-robin schedule."""
    return [
        create_match("M1", 1, "A", "B", "S1"),
        create_match("M2", 1, "C", "D", "S3"),
        create_match("M3", 2, "C", "A", "S3"),
        create_match("M4", 2, "D", "B", "S4"),
        create_match("M5", 3, "A", "D", "S1"),
        create_match("M6", 3, "B", "C", "S2"),
    ]


def validate(matches, **overrides):
    args = dict(
        fixtures=matches,
        team_ids=["A", "B", "C", "D"],
        fmt="single",
        season_start=START,
        season_end=END,
        byes=[],
        derby_pairs=[],
    )

    args.update(overrides)
    return validate_fixtures(**args)


def test_valid_schedule():
    # Valid complete schedule should have no errors.
    result = validate(valid_fixtures())

    assert result.status == CheckStatus.VALID
    assert result.messages == []


def test_missing_meetings():
    # Removing a match should make the schedule invalid.
    result = validate(valid_fixtures()[:-1])

    assert result.status == CheckStatus.INVALID
    assert result.messages


def test_team_plays_itself():
    # A team cannot play against itself.
    matches = valid_fixtures()
    matches[0].away_team_id = "A"

    result = validate(matches)

    assert result.status == CheckStatus.INVALID
    assert any(
        "plays itself" in message
        for message in result.messages
    )


def test_duplicate_team_in_round():
    # A team cannot play twice in one round.
    matches = valid_fixtures()

    matches.append(
        create_match("M7", 1, "A", "D", "S4")
    )

    result = validate(matches)

    assert result.status == CheckStatus.INVALID
    assert any(
        "plays twice" in message
        for message in result.messages
    )


def test_missing_date():
    # Every match must have a date.
    matches = valid_fixtures()
    matches[0].match_date = None

    result = validate(matches)

    assert result.status == CheckStatus.INVALID
    assert any(
        "no date" in message
        for message in result.messages
    )


def test_stadium_clash():
    # Two matches cannot use the same stadium on the same date.
    matches = valid_fixtures()
    matches[1].stadium_id = "S1"

    result = validate(matches)

    assert result.status == CheckStatus.INVALID
    assert any(
        "multiple matches" in message
        for message in result.messages
    )


def test_multiple_byes_warning():
    # Multiple byes should produce a warning.
    result = validate(
        valid_fixtures(),
        byes=[(1, "A"), (2, "A")]
    )

    assert result.status == CheckStatus.VALID_WITH_WARNINGS
    assert any(
        "byes" in message
        for message in result.messages
    )


def test_outside_season_warning():
    # A match outside the season should produce a warning.
    matches = valid_fixtures()
    matches[0].match_date = date(2027, 6, 1)

    result = validate(matches)

    assert result.status == CheckStatus.VALID_WITH_WARNINGS
    assert any(
        "outside season" in message
        for message in result.messages
    )