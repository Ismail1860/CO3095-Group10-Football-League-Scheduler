from datetime import date, datetime

import pytest

import league.fixtures.YE_assign_dates as mod
from league.fixtures.YE_assign_dates import (
    assign_round_dates,
    SeasonDoesNotFitError,
)


# ---- _to_date / _to_date_set ----

def test_to_date_none():
    assert mod._to_date(None) is None


def test_to_date_datetime_converted():
    assert mod._to_date(datetime(2026, 1, 3, 10, 30)) == date(2026, 1, 3)


def test_to_date_date_unchanged():
    assert mod._to_date(date(2026, 1, 3)) == date(2026, 1, 3)


def test_to_date_rejects_string():
    with pytest.raises(TypeError):
        mod._to_date("2026-01-03")


def test_to_date_set_none_is_empty():
    assert mod._to_date_set(None) == set()


def test_to_date_set_converts_datetimes():
    result = mod._to_date_set([datetime(2026, 1, 10, 9, 0), date(2026, 1, 11)])
    assert result == {date(2026, 1, 10), date(2026, 1, 11)}


# ---- _weekend_slots ----

def test_weekend_slots_plain_saturdays():
    slots = mod._weekend_slots(date(2026, 1, 3), date(2026, 1, 17), set())
    assert slots == [date(2026, 1, 3), date(2026, 1, 10), date(2026, 1, 17)]


def test_weekend_slots_start_on_sunday_uses_that_sunday():
    slots = mod._weekend_slots(date(2026, 1, 4), date(2026, 1, 18), set())
    assert slots == [date(2026, 1, 4), date(2026, 1, 10), date(2026, 1, 17)]


def test_weekend_slots_saturday_blackout_falls_back_to_sunday():
    slots = mod._weekend_slots(date(2026, 1, 3), date(2026, 1, 17),
                               {date(2026, 1, 10)})
    assert slots == [date(2026, 1, 3), date(2026, 1, 11), date(2026, 1, 17)]


def test_weekend_slots_both_days_blacked_out_skips_week():
    slots = mod._weekend_slots(date(2026, 1, 3), date(2026, 1, 17),
                               {date(2026, 1, 10), date(2026, 1, 11)})
    assert slots == [date(2026, 1, 3), date(2026, 1, 17)]


def test_weekend_slots_sunday_after_end_not_used():
    # Saturday Jan 10 is the end date and is blacked out; Sunday is out of range.
    slots = mod._weekend_slots(date(2026, 1, 3), date(2026, 1, 10),
                               {date(2026, 1, 10)})
    assert slots == [date(2026, 1, 3)]


# ---- _midweek_ok ----

def test_midweek_ok_first_round_always_ok():
    assert mod._midweek_ok(date(2026, 1, 6), []) is True


def test_midweek_ok_too_close_rejected():
    assert mod._midweek_ok(date(2026, 1, 13), [date(2026, 1, 6)]) is False


def test_midweek_ok_two_weeks_apart_accepted():
    assert mod._midweek_ok(date(2026, 1, 20), [date(2026, 1, 6)]) is True


def test_midweek_ok_third_within_28_days_rejected(monkeypatch):
    # Relax the gap so only the 4-week window rule can reject it.
    monkeypatch.setattr(mod, "MIN_MIDWEEK_GAP_DAYS", 7)
    chosen = [date(2026, 1, 6), date(2026, 1, 13)]
    assert mod._midweek_ok(date(2026, 1, 20), chosen) is False


def test_midweek_ok_third_exactly_28_days_after_first_accepted():
    chosen = [date(2026, 1, 6), date(2026, 1, 20)]
    assert mod._midweek_ok(date(2026, 2, 3), chosen) is True


# ---- _pick_midweek ----

def test_pick_midweek_stops_at_needed():
    picked = mod._pick_midweek(date(2026, 1, 3), date(2026, 3, 7), set(),
                               date(2026, 3, 7), 1)
    assert picked == [date(2026, 1, 6)]


def test_pick_midweek_respects_rules_and_last_weekend():
    picked = mod._pick_midweek(date(2026, 1, 3), date(2026, 1, 24), set(),
                               date(2026, 1, 24), 5)
    assert picked == [date(2026, 1, 6), date(2026, 1, 20)]


def test_pick_midweek_skips_blackout():
    picked = mod._pick_midweek(date(2026, 1, 3), date(2026, 1, 24),
                               {date(2026, 1, 6)}, date(2026, 1, 24), 1)
    assert picked == [date(2026, 1, 13)]


def test_pick_midweek_never_on_or_after_last_weekend():
    # Last weekend round is Sat Jan 10; Tuesday Jan 13 must not be picked.
    picked = mod._pick_midweek(date(2026, 1, 3), date(2026, 1, 24), set(),
                               date(2026, 1, 10), 5)
    assert picked == [date(2026, 1, 6)]


# ---- assign_round_dates branches ----

def test_branch_enough_weekends_no_midweek():
    result = assign_round_dates(2, date(2026, 1, 3), date(2026, 2, 28), [], [])
    assert result["midweek_dates"] == []


def test_branch_no_weekend_slots_raises_with_all_missing():
    with pytest.raises(SeasonDoesNotFitError) as exc:
        assign_round_dates(3, date(2026, 1, 5), date(2026, 1, 9), [], [])
    assert exc.value.missing_rounds == 3
    assert exc.value.scheduled_rounds == 0


def test_branch_midweek_used_when_short():
    result = assign_round_dates(5, date(2026, 1, 3), date(2026, 1, 24), [], [])
    assert len(result["midweek_dates"]) == 1


def test_branch_still_short_after_midweek_raises():
    with pytest.raises(SeasonDoesNotFitError):
        assign_round_dates(9, date(2026, 1, 3), date(2026, 1, 24), [], [])


def test_none_blackout_and_stadium_lists_accepted():
    result = assign_round_dates(2, date(2026, 1, 3), date(2026, 2, 28),
                                None, None)
    assert len(result["round_dates"]) == 2
    assert result["stadium_conflicts"] == []


def test_datetime_inputs_accepted():
    result = assign_round_dates(2, datetime(2026, 1, 3, 9, 0),
                                datetime(2026, 2, 28, 9, 0),
                                [datetime(2026, 1, 10, 12, 0)], [])
    assert result["round_dates"] == [date(2026, 1, 3), date(2026, 1, 11)]


def test_zero_rounds_rejected():
    with pytest.raises(ValueError):
        assign_round_dates(0, date(2026, 1, 3), date(2026, 2, 28), [], [])


def test_non_int_rounds_rejected():
    with pytest.raises(ValueError):
        assign_round_dates("5", date(2026, 1, 3), date(2026, 2, 28), [], [])


def test_stadium_conflict_on_midweek_round():
    result = assign_round_dates(5, date(2026, 1, 3), date(2026, 1, 24),
                                [], [date(2026, 1, 6)])
    assert result["stadium_conflicts"] == [(2, date(2026, 1, 6))]