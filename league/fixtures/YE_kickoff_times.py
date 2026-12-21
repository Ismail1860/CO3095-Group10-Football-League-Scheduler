"""Yousef-6: Set kick-off times (owner: Yousef Rwis).

Choose an allowed kick-off time for a match using default slots,
TV picks, derby restrictions and scheduling rules.
"""

from datetime import date, time
from typing import List, Optional, Tuple


def assign_kickoff(
    match_date: date,
    is_derby: bool,
    capacity: int,
    tv_slot: Optional[time],
    played_previous_sunday: bool,
    is_final_round: bool,
    ground_share_match_same_day: bool,
    manual_time: Optional[time] = None,
) -> Tuple[Optional[time], List[str]]:
    """Yousef-6: Assign an allowed kick-off time.

    Acceptance criteria:
    - Saturday default: 15:00
    - Sunday default: 14:00
    - Midweek default: 19:45
    - Derbies cannot start after 18:00
    - High-capacity stadiums cannot host evening derbies
    - TV matches use the approved broadcaster slot
    - No Sunday match followed by Tuesday evening
    - No ground-share clashes on the same day
    - Final-round matches use a common default time
    - Manual times must be between 12:00 and 20:00

    Returns:
        (kickoff_time, errors)
    """

    errors = []

    if match_date is None or not isinstance(match_date, date):
        return None, ["A valid match date is required"]

    if not isinstance(capacity, int) or capacity < 0:
        return None, ["Capacity must be a non-negative integer"]

    if tv_slot is not None and not isinstance(tv_slot, time):
        return None, ["TV slot must be a time"]

    if manual_time is not None and not isinstance(manual_time, time):
        return None, ["Manual kick-off must be a time"]

    if manual_time is not None:
        if not time(12, 0) <= manual_time <= time(20, 0):
            errors.append(
                "Manual kick-off must be within 12:00-20:00"
            )

    if ground_share_match_same_day:
        errors.append(
            "Ground-share stadium already hosts a match"
        )

    if errors:
        return None, errors

    weekday = match_date.weekday()

    if weekday == 5:
        default = time(15, 0)
    elif weekday == 6:
        default = time(14, 0)
    else:
        default = time(19, 45)

    if is_final_round:
        chosen = default

        if tv_slot is not None and tv_slot != chosen:
            errors.append(
                "TV slot conflicts with final-round kick-off"
            )

        if manual_time is not None and manual_time != chosen:
            errors.append(
                "Manual time conflicts with final-round kick-off"
            )

    else:
        if manual_time is not None:
            chosen = manual_time
        elif tv_slot is not None:
            chosen = tv_slot
        else:
            chosen = default

        if manual_time is not None and tv_slot is not None:
            if manual_time != tv_slot:
                errors.append(
                    "Manual time conflicts with broadcaster slot"
                )

    if is_derby and chosen > time(18, 0):

        if (
            not is_final_round
            and tv_slot is None
            and manual_time is None
        ):
            chosen = time(15, 0)

        else:
            if capacity > 30000:
                errors.append(
                    "High-capacity evening derby prohibited"
                )
            else:
                errors.append(
                    "Derbies cannot kick off after 18:00"
                )

    if weekday == 1 and played_previous_sunday:
        if chosen > time(18, 0):
            errors.append(
                "Sunday match cannot be followed by Tuesday evening"
            )

    if errors:
        return None, errors

    return chosen, []