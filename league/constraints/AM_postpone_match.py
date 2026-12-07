"""Anay-4: Postpone a match (owner: Anay Makan).

Formally postpone a match with a valid reason, recording why and when, and flag
teams with many postponements.
"""

from datetime import date
from typing import Dict, List, Optional, Tuple

from league.models import Match
from league.constants import ADMIN, POSTPONE_NOTICE_DAYS, POSTPONE_REVIEW_COUNT, MatchStatus, PostponementReason


def postpone_match(
        match: Optional[Match],
        reason: str,
        note: Optional[str],
        requested_by: str,
        today: date,
        postponed_counts: Dict[str, int],
) -> Tuple[List[str], bool]:
    """Anay-4: Postpone a match.

    User story:
        As the fixture secretary, I want to postpone a match and record why
        (weather, pitch, cup, international duty and so on), so that games that
        can't go ahead are handled formally rather than just disappearing.

    Acceptance criteria:
        1) Reject if the match does not exist.
        2) Reject if the match is already played.
        3) Reject if the match is already postponed.
        4) Reject if the match is in progress.
        5) Reason must be one of weather, pitch, cup, international, safety,
           other.
        6) Reason 'other' requires a free-text explanation.
        7) Cup or international postponements require at least 7 days' notice.
        8) A club cannot postpone its own match: the request must come from the
           league administrator.
        9) If a team already has 3 or more postponed matches, flag for review.
        10) Set status to POSTPONED and record reason and date.

    Args:
        match: the match, or None if not found.
        reason: a PostponementReason value.
        note: free-text explanation (required for 'other').
        requested_by: ADMIN or the requesting team's ID.
        today: date of the request.
        postponed_counts: team ID -> matches already postponed (AC9).

    Returns:
        (errors, flagged for review). Errors empty means the match is now
        POSTPONED.
    """
    if match is None:  # this is for AC1
        return ["the match does not exist."], False

    if match.status == MatchStatus.PLAYED:  # AC2
        return ["the match has been played."], False

    if match.status == MatchStatus.POSTPONED:  # AC3
        return ["the match has been postponed."], False

    if match.status == MatchStatus.IN_PROGRESS:  # AC4
        return ["the match is in progress."], False

    if reason not in PostponementReason.ALL:  # AC5
        return [
            "reason rejected as it must be one of the following: weather, pitch, cup, international, safety, other."], False

    if reason == PostponementReason.OTHER:  # AC6 + my error catching of empty spacing
        if note is None or note.strip() == "":
            return ["A reason for 'other' needs a typed explanation"], False

    if reason in (PostponementReason.CUP, PostponementReason.INTERNATIONAL):  # AC7
        if match.match_date is not None:
            if (match.match_date - today).days < POSTPONE_NOTICE_DAYS:
                return ["Postponing CUP and INTERNATIONAL matches need at least 7 days notice."], False

    if requested_by != ADMIN:  # AC8
        return ["Only the league administrator is allowed to postpone a match."], False

    flagged = False
    for team_id in (match.home_team_id, match.away_team_id):  # AC9
        count = postponed_counts.get(team_id)
        if count is None:
            count = 0
        if count >= POSTPONE_REVIEW_COUNT:
            flagged = True

    match.status = MatchStatus.POSTPONED  # AC10
    match.postponement_reason = reason
    match.postponement_note = note
    match.postponed_on = today
    return [], flagged
