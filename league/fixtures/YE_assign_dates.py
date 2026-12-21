"""Yousef-4: Put dates on each round."""

from datetime import date, datetime, timedelta

TUESDAY = 1
SATURDAY = 5

MIN_MIDWEEK_GAP_DAYS = 14   # midweek rounds must be at least 2 weeks apart
WINDOW_DAYS = 28            # "4-week period"
MAX_MIDWEEK_PER_WINDOW = 2  # documented rule (enforced in _midweek_ok)


class SeasonDoesNotFitError(ValueError):
    """Raised when the season is too short to give every round a date."""

    def __init__(self, missing_rounds, scheduled_rounds):
        self.missing_rounds = missing_rounds
        self.scheduled_rounds = scheduled_rounds
        super().__init__(
            f"Season cannot fit all rounds: {missing_rounds} round(s) have no "
            f"date ({scheduled_rounds} scheduled)."
        )


def _to_date(value):
    """Convert a date/datetime to a date. None stays None."""
    if value is None:
        return None
    if isinstance(value, datetime):
        return value.date()
    if isinstance(value, date):
        return value
    raise TypeError(f"Expected a date, got {type(value).__name__}")


def _to_date_set(values):
    """Convert an iterable of dates (or None) to a set of dates."""
    if values is None:
        return set()
    return {_to_date(v) for v in values}


def _weekend_slots(start, end, blackouts):
    """One weekend date per week: Saturday, else Sunday, else the week is skipped."""
    slots = []
    week_start = start - timedelta(days=start.weekday())  # Monday of first week
    saturday = week_start + timedelta(days=SATURDAY)
    while saturday <= end:
        for candidate in (saturday, saturday + timedelta(days=1)):
            if start <= candidate <= end and candidate not in blackouts:
                slots.append(candidate)
                break
        saturday += timedelta(days=7)
    return slots


def _midweek_ok(day, chosen):
    """Check spacing and the 'max 2 midweek rounds in 4 weeks' rule."""
    for other in chosen:
        if abs((day - other).days) < MIN_MIDWEEK_GAP_DAYS:
            return False
    ordered = sorted(chosen + [day])
    for i in range(len(ordered) - MAX_MIDWEEK_PER_WINDOW):
        span = (ordered[i + MAX_MIDWEEK_PER_WINDOW] - ordered[i]).days
        if span < WINDOW_DAYS:
            return False
    return True


def _pick_midweek(start, end, blackouts, last_weekend, needed):
    """Choose up to `needed` Tuesdays before the last weekend round."""
    chosen = []
    day = start + timedelta(days=(TUESDAY - start.weekday()) % 7)
    while day < last_weekend and day <= end and len(chosen) < needed:
        if day not in blackouts and _midweek_ok(day, chosen):
            chosen.append(day)
        day += timedelta(days=7)
    return chosen


def assign_round_dates(num_rounds, start_date, end_date,
                       blackout_dates=None, stadium_unavailable=None):
    """Assign a date to every round.

    Returns a dict with:
      "round_dates":       list of dates, one per round, in order
      "midweek_dates":     the Tuesday dates used
      "stadium_conflicts": list of (round_number, date) on unavailable stadium dates

    Raises:
      ValueError if season dates are missing or invalid.
      SeasonDoesNotFitError if not every round can be given a date.
    """
    start = _to_date(start_date)
    end = _to_date(end_date)
    if start is None or end is None:
        raise ValueError("Season start and end dates are required.")
    if start > end:
        raise ValueError("Season start date must not be after the end date.")
    if not isinstance(num_rounds, int) or num_rounds < 1:
        raise ValueError("num_rounds must be a positive integer.")

    blackouts = _to_date_set(blackout_dates)
    unavailable = _to_date_set(stadium_unavailable)

    weekend = _weekend_slots(start, end, blackouts)

    if len(weekend) >= num_rounds:
        dates = weekend[:num_rounds]
        midweek = []
    else:
        if not weekend:
            raise SeasonDoesNotFitError(num_rounds, 0)
        shortfall = num_rounds - len(weekend)
        midweek = _pick_midweek(start, end, blackouts, weekend[-1], shortfall)
        dates = sorted(weekend + midweek)
        if len(dates) < num_rounds:
            raise SeasonDoesNotFitError(num_rounds - len(dates), len(dates))

    conflicts = [(i + 1, d) for i, d in enumerate(dates) if d in unavailable]

    return {
        "round_dates": dates,
        "midweek_dates": midweek,
        "stadium_conflicts": conflicts,
    }