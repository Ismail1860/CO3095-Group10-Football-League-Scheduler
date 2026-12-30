from datetime import date

import pytest

from league.fixtures.YE_assign_dates import (
    assign_round_dates,
    SeasonDoesNotFitError,
)

# 2026: Jan 3 is a Saturday, Jan 4 Sunday, Jan 6 Tuesday.
START = date(2026, 1, 3)


def test_missing_start_date_rejected():
    with pytest.raises(ValueError):
        assign_round_dates(5, None, date(2026, 3, 28), [], [])


def test_missing_end_date_rejected():
    with pytest.raises(ValueError):
        assign_round_dates(5, START, None, [], [])


def test_start_after_end_rejected():
    with pytest.raises(ValueError):
        assign_round_dates(5, date(2026, 3, 28), START, [], [])


def test_defaults_to_saturdays():
    result = assign_round_dates(5, START, date(2026, 3, 28), [], [])
    assert result["round_dates"] == [
        date(2026, 1, 3), date(2026, 1, 10), date(2026, 1, 17),
        date(2026, 1, 24), date(2026, 1, 31),
    ]
    assert all(d.weekday() == 5 for d in result["round_dates"])


def test_returns_date_for_every_round():
    result = assign_round_dates(8, START, date(2026, 6, 27), [], [])
    assert len(result["round_dates"]) == 8


def test_blackout_saturday_uses_sunday():
    result = assign_round_dates(3, START, date(2026, 3, 28),
                                [date(2026, 1, 10)], [])
    assert result["round_dates"] == [
        date(2026, 1, 3), date(2026, 1, 11), date(2026, 1, 17),
    ]


def test_blackout_saturday_and_sunday_skips_week():
    blackouts = [date(2026, 1, 10), date(2026, 1, 11)]
    result = assign_round_dates(3, START, date(2026, 2, 28), blackouts, [])
    assert result["round_dates"] == [
        date(2026, 1, 3), date(2026, 1, 17), date(2026, 1, 24),
    ]


def test_blackout_dates_never_used():
    blackouts = [date(2026, 1, 10), date(2026, 1, 17), date(2026, 1, 18)]
    result = assign_round_dates(5, START, date(2026, 4, 25), blackouts, [])
    for d in blackouts:
        assert d not in result["round_dates"]


def test_midweek_tuesday_inserted_when_needed():
    # Only 4 weekends between Jan 3 and Jan 24, but 5 rounds required.
    result = assign_round_dates(5, START, date(2026, 1, 24), [], [])
    assert result["round_dates"] == [
        date(2026, 1, 3), date(2026, 1, 6), date(2026, 1, 10),
        date(2026, 1, 17), date(2026, 1, 24),
    ]
    assert result["midweek_dates"] == [date(2026, 1, 6)]
    assert date(2026, 1, 6).weekday() == 1


def test_midweek_blackout_is_skipped():
    result = assign_round_dates(5, START, date(2026, 1, 24),
                                [date(2026, 1, 6)], [])
    assert result["midweek_dates"] == [date(2026, 1, 13)]


def test_midweek_rounds_are_spaced_and_limited():
    result = assign_round_dates(14, START, date(2026, 3, 7), [], [])
    midweek = result["midweek_dates"]
    assert midweek == [
        date(2026, 1, 6), date(2026, 1, 20),
        date(2026, 2, 3), date(2026, 2, 17),
    ]
    for a, b in zip(midweek, midweek[1:]):
        assert (b - a).days >= 14
    for m in midweek:  # no 28-day window starting at a midweek round has >2
        in_window = [x for x in midweek if 0 <= (x - m).days < 28]
        assert len(in_window) <= 2


def test_cannot_fit_reports_missing_rounds():
    # 4 weekends + at most 2 Tuesdays (Jan 6, Jan 20) = 6 slots, 8 needed.
    with pytest.raises(SeasonDoesNotFitError) as exc:
        assign_round_dates(8, START, date(2026, 1, 24), [], [])
    assert exc.value.missing_rounds == 2
    assert exc.value.scheduled_rounds == 6
    assert "2 round(s)" in str(exc.value)


def test_cannot_fit_is_also_a_value_error():
    with pytest.raises(ValueError):
        assign_round_dates(50, START, date(2026, 1, 24), [], [])


def test_no_weekend_available_cannot_fit():
    # Mon 5 Jan - Fri 9 Jan: no weekend at all.
    with pytest.raises(SeasonDoesNotFitError):
        assign_round_dates(1, date(2026, 1, 5), date(2026, 1, 9), [], [])


def test_last_round_is_on_weekend():
    result = assign_round_dates(5, START, date(2026, 1, 24), [], [])
    assert result["round_dates"][-1].weekday() in (5, 6)


def test_dates_ascending_and_within_season():
    end = date(2026, 3, 7)
    result = assign_round_dates(14, START, end, [], [])
    dates = result["round_dates"]
    assert dates == sorted(dates)
    assert len(set(dates)) == len(dates)
    assert dates[0] >= START and dates[-1] <= end


def test_stadium_unavailability_flagged():
    result = assign_round_dates(3, START, date(2026, 2, 28), [],
                                [date(2026, 1, 10)])
    assert result["stadium_conflicts"] == [(2, date(2026, 1, 10))]


def test_no_stadium_conflicts_when_none_unavailable():
    result = assign_round_dates(3, START, date(2026, 2, 28), [], [])
    assert result["stadium_conflicts"] == []