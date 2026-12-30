"""Yousef-9: White-box branch coverage tests."""

from datetime import date, time

from league.constants import MatchStatus
from league.models import Match
from league.fixtures.YE_filter_fixtures import filter_fixtures


TEAM_NAMES = {
    "A": "Arsenal",
    "B": "Chelsea",
}


def make_match(
    mid,
    round_no,
    home,
    away,
    kickoff=time(15, 0),
    status=MatchStatus.SCHEDULED,
):
    return Match(
        match_id=mid,
        round_no=round_no,
        home_team_id=home,
        away_team_id=away,
        match_date=date(2027, 1, 2),
        kickoff=kickoff,
        status=status,
    )


def test_postponed_excluded():
    fixtures = [
        make_match(
            "M1", 1, "A", "B",
            status=MatchStatus.POSTPONED,
        )
    ]

    matches, truncated, errors = filter_fixtures(
        fixtures, TEAM_NAMES, 1
    )

    assert matches == []
    assert errors == []


def test_postponed_included():
    fixtures = [
        make_match(
            "M1", 1, "A", "B",
            status=MatchStatus.POSTPONED,
        )
    ]

    matches, _, errors = filter_fixtures(
        fixtures,
        TEAM_NAMES,
        1,
        include_postponed=True,
    )

    assert len(matches) == 1
    assert errors == []


def test_case_insensitive_team():
    fixtures = [
        make_match("M1", 1, "A", "B")
    ]

    matches, _, errors = filter_fixtures(
        fixtures,
        TEAM_NAMES,
        1,
        team="arsenal",
    )

    assert len(matches) == 1
    assert errors == []


def test_sort_by_kickoff():
    fixtures = [
        make_match(
            "M1", 1, "A", "B",
            kickoff=time(17, 0),
        ),
        make_match(
            "M2", 1, "B", "A",
            kickoff=time(14, 0),
        ),
    ]

    matches, _, errors = filter_fixtures(
        fixtures, TEAM_NAMES, 1
    )

    assert matches[0].match_id == "M2"
    assert errors == []


def test_truncation():
    fixtures = [
        make_match(
            f"M{i}", 1, "A", "B"
        )
        for i in range(55)
    ]

    matches, truncated, errors = filter_fixtures(
        fixtures, TEAM_NAMES, 1
    )

    assert len(matches) == 50
    assert truncated is True
    assert errors == []


def test_exactly_fifty_not_truncated():
    fixtures = [
        make_match(
            f"M{i}", 1, "A", "B"
        )
        for i in range(50)
    ]

    matches, truncated, errors = filter_fixtures(
        fixtures, TEAM_NAMES, 1
    )

    assert len(matches) == 50
    assert truncated is False
    assert errors == []


def test_invalid_round_zero():
    matches, _, errors = filter_fixtures(
        [],
        TEAM_NAMES,
        3,
        round_no=0,
    )

    assert matches == []
    assert errors


def test_date_filter_excludes_undated():
    fixtures = [
        make_match("M1", 1, "A", "B")
    ]

    fixtures[0].match_date = None

    matches, _, errors = filter_fixtures(
        fixtures,
        TEAM_NAMES,
        1,
        date_from=date(2027, 1, 1),
    )

    assert matches == []
    assert errors == []