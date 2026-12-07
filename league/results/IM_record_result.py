"""Ismail-1: Record a match result (owner: Ismail Mahomed).

Validate and record the final score of a match, marking it PLAYED.
"""

from datetime import date
from typing import List, Optional, Tuple

from league.constants import MAX_SCORE, MatchStatus
from league.models import Match, Result


def record_result(
    match: Optional[Match],
    home_goals: int,
    away_goals: int,
    today: date,
    override: bool = False,
    reason: Optional[str] = None,
) -> Tuple[Optional[Result], List[str]]:
    """Ismail-1: Record a match result.

    User story:
        As the fixture secretary, I want to enter the final score of a match,
        so that the league table is built from accurate results.

    Acceptance criteria:
        1) Reject if the match does not exist.
        2) Reject a negative score.
        3) Reject a score over 30 (likely data entry error).
        4) Reject a result for a match dated in the future.
        5) Reject a result for a postponed or cancelled match.
        6) Reject a result for an abandoned match awaiting decision.
        7) If a result already exists, reject unless 'override' is set.
        8) An override requires a reason and is logged.
        9) Set status to PLAYED.
        10) Trigger a team record update (Ismail-2).

    Args:
        match: the match, or None if not found.
        home_goals: home score.
        away_goals: away score.
        today: date of entry.
        override: replace an existing result (AC7).
        reason: reason for the override (AC8).

    Returns:
        (new Result, []) when recorded; (None, errors) when rejected. For an
        accepted override the caller, which passed override=True, logs it
        (AC8). Stops at the first rejection and leaves the match unchanged.
    """
    if match is None:  # AC1
        return None, ["The match does not exist."]
    if home_goals < 0 or away_goals < 0:  # AC2
        return None, ["A score cannot be negative."]
    if home_goals > MAX_SCORE or away_goals > MAX_SCORE:  # AC3
        return None, [f"A score cannot be over {MAX_SCORE}."]
    if match.match_date is not None and match.match_date > today:  # AC4
        return None, ["The match is dated in the future."]
    if match.status == MatchStatus.POSTPONED:  # AC5
        return None, ["The match is postponed."]
    if match.status == MatchStatus.CANCELLED:  # AC5
        return None, ["The match is cancelled."]
    if match.status == MatchStatus.ABANDONED:  # AC6
        return None, ["The match was abandoned and is awaiting a decision."]
    if match.result is not None:
        if not override:  # AC7
            return None, ["The match already has a result."]
        if reason is None or not reason.strip():  # AC8
            return None, ["An override needs a reason."]

    # A new Result is created so the caller still holds the old one, which
    # Ismail-2 needs in order to reverse it (AC10).
    result = Result(match.match_id, home_goals, away_goals)
    match.result = result
    match.status = MatchStatus.PLAYED  # AC9
    return result, []
