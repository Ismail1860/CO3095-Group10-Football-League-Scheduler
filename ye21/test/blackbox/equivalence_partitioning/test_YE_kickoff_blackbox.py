"""Black-box tests for Yousef-6 kick-off scheduling."""

from datetime import date, time

from league.fixtures.YE_kickoff_times import assign_kickoff


def schedule(day, **overrides):
    args = dict(
        match_date=day,
        is_derby=False,
        capacity=25000,
        tv_slot=None,
        played_previous_sunday=False,
        is_final_round=False,
        ground_share_match_same_day=False,
    )

    args.update(overrides)
    return assign_kickoff(**args)


def test_saturday_default():
    result, errors = schedule(date(2026, 12, 26))

    assert result == time(15, 0)
    assert errors == []


def test_sunday_default():
    result, errors = schedule(date(2026, 12, 27))

    assert result == time(14, 0)
    assert errors == []


def test_midweek_default():
    result, errors = schedule(date(2026, 12, 29))

    assert result == time(19, 45)
    assert errors == []


def test_derby_restriction():
    result, errors = schedule(
        date(2026, 12, 26),
        is_derby=True,
        tv_slot=time(19, 0),
    )

    assert result is None
    assert errors


def test_tv_kickoff():
    result, errors = schedule(
        date(2026, 12, 26),
        tv_slot=time(17, 30),
    )

    assert result == time(17, 30)
    assert errors == []


def test_ground_share_conflict():
    result, errors = schedule(
        date(2026, 12, 26),
        ground_share_match_same_day=True,
    )

    assert result is None
    assert errors


def test_invalid_manual_time():
    result, errors = schedule(
        date(2026, 12, 26),
        manual_time=time(21, 0),
    )

    assert result is None
    assert errors