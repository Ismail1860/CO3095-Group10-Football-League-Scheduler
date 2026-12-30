"""White-box branch tests for Yousef-6 kick-off scheduling."""

from datetime import date, time

from league.fixtures.YE_kickoff_times import assign_kickoff


def kickoff(day, **overrides):
    args = dict(
        match_date=day,
        is_derby=False,
        capacity=20000,
        tv_slot=None,
        played_previous_sunday=False,
        is_final_round=False,
        ground_share_match_same_day=False,
    )

    args.update(overrides)
    return assign_kickoff(**args)


def test_sunday_to_tuesday_rejected():
    result, errors = kickoff(
        date(2026, 12, 29),
        played_previous_sunday=True,
    )

    assert result is None
    assert errors


def test_sunday_to_tuesday_early_allowed():
    result, errors = kickoff(
        date(2026, 12, 29),
        played_previous_sunday=True,
        manual_time=time(17, 0),
    )

    assert result == time(17, 0)
    assert errors == []


def test_final_round():
    result, errors = kickoff(
        date(2026, 12, 26),
        is_final_round=True,
    )

    assert result == time(15, 0)
    assert errors == []


def test_final_round_conflict():
    result, errors = kickoff(
        date(2026, 12, 26),
        is_final_round=True,
        manual_time=time(16, 0),
    )

    assert result is None
    assert errors


def test_high_capacity_derby():
    result, errors = kickoff(
        date(2026, 12, 26),
        is_derby=True,
        capacity=40000,
        tv_slot=time(19, 0),
    )

    assert result is None
    assert errors


def test_manual_tv_conflict():
    result, errors = kickoff(
        date(2026, 12, 26),
        tv_slot=time(17, 0),
        manual_time=time(16, 0),
    )

    assert result is None
    assert errors


def test_invalid_capacity():
    result, errors = kickoff(
        date(2026, 12, 26),
        capacity=-1,
    )

    assert result is None
    assert errors