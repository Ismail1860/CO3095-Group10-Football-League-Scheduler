"""Yousef-9: Black-box equivalence partitioning tests."""

from datetime import date, time

from league.constants import CheckStatus, MatchStatus
from league.models import Match
from league.fixtures.YE_filter_fixtures import filter_fixtures


TEAM_NAMES = {
    "A": "Arsenal",
    "B": "Chelsea",
    "C": "Liverpool",
}


def make_match(
    mid,
    round_no,
    home,
    away,
    match_date,
    kickoff=time(15, 0),
    status=MatchStatus.SCHEDULED,
):
    return Match(
        match_id=mid,
        round_no=round_no,
        home_team_id=home,
        away_team_id=away,
        match_date=match_date,
        kickoff=kickoff,
        status=status,
    )


def sample_fixtures():
    return [
        make_match(
            "M1", 1, "A", "B",
            date(2027, 1, 2)
        ),
        make_match(
            "M2", 2, "B", "C",
            date(2027, 1, 9)
        ),
        make_match(
            "M3", 3, "C", "A",
            date(2027, 1, 16)
        ),
    ]


def search(**kwargs):
    return filter_fixtures(
        sample_fixtures(),
        TEAM_NAMES,
        total_rounds=3,
        **kwargs,
    )


def test_no_filters():
    matches, truncated, errors = search()

    assert len(matches) == 3
    assert truncated is False
    assert errors == []


def test_filter_by_team():
    matches, _, errors = search(team="Arsenal")

    assert len(matches) == 2
    assert errors == []


def test_filter_by_round():
    matches, _, errors = search(round_no=2)

    assert len(matches) == 1
    assert matches[0].round_no == 2


def test_filter_home():
    matches, _, errors = search(
        team="Arsenal",
        venue="home",
    )

    assert len(matches) == 1
    assert matches[0].home_team_id == "A"


def test_filter_away():
    matches, _, errors = search(
        team="Arsenal",
        venue="away",
    )

    assert len(matches) == 1
    assert matches[0].away_team_id == "A"


def test_unknown_team():
    matches, truncated, errors = search(
        team="Unknown FC"
    )

    assert matches == []
    assert truncated is False
    assert errors


def test_invalid_round():
    matches, _, errors = search(round_no=5)

    assert matches == []
    assert errors


def test_invalid_date_range():
    matches, _, errors = search(
        date_from=date(2027, 2, 1),
        date_to=date(2027, 1, 1),
    )

    assert matches == []
    assert errors


def test_invalid_venue():
    matches, _, errors = search(venue="neutral")

    assert matches == []
    assert errors


def test_venue_without_team():
    matches, _, errors = search(venue="home")

    assert matches == []
    assert errors


def test_no_matches():
    matches, truncated, errors = search(
        date_from=date(2028, 1, 1)
    )

    assert matches == []
    assert truncated is False
    assert errors == []
