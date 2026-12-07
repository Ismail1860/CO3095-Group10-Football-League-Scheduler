# Technique: Category partition
# Tool(s): pytest, coverage.py
# Owner: Ismail Mahomed
# Function under test: record_result (Ismail-1)
#
# Categories and choices ([error] choices are tested once, not combined):
#   Match     exists | None [error]
#   Score     home win | away win | draw | negative [error] | over 30 [error]
#   Date      past | today | not set | future [error]
#   Status    SCHEDULED | IN_PROGRESS | PLAYED [if result exists]
#             | POSTPONED [error] | CANCELLED [error] | ABANDONED [error]
#   Existing  none | result exists
#   Override  off | on with reason | on without reason
#
# Constraint: PLAYED goes with "result exists", the other statuses with "none".

from datetime import date

import pytest

from league.constants import MatchStatus
from league.models import Match, Result
from league.results.IM_record_result import record_result

TODAY = date(2026, 12, 7)
PAST = date(2026, 12, 5)
FUTURE = date(2026, 12, 12)


def make_match(match_date, status, existing):
    return Match("M001", 1, "T001", "T002", match_date=match_date,
                 status=status, result=existing)


# Ismail-1 AC7-9 | Category partition (valid frames)
# Input: frame = score, date, status, existing result, override, reason
# Expected: score recorded, no errors, match PLAYED
@pytest.mark.parametrize("score, match_date, status, has_result, override, reason", [
    # F1 home win, past, scheduled, none, off
    ((2, 1), PAST, MatchStatus.SCHEDULED, False, False, None),
    # F2 away win, today, in progress, none, off
    ((0, 3), TODAY, MatchStatus.IN_PROGRESS, False, False, None),
    # F3 draw, date not set, scheduled, none, off
    ((1, 1), None, MatchStatus.SCHEDULED, False, False, None),
    # F4 draw, past, scheduled, none, on with reason (nothing to replace)
    ((0, 0), PAST, MatchStatus.SCHEDULED, False, True, "Checked"),
    # F5 home win, past, scheduled, none, on without reason: there is no old
    #    result to override, so no reason is needed
    ((4, 0), PAST, MatchStatus.SCHEDULED, False, True, None),
    # F6 away win, past, played, exists, on with reason
    ((1, 2), PAST, MatchStatus.PLAYED, True, True, "Referee report"),
    # F7 draw, today, played, exists, on with reason
    ((2, 2), TODAY, MatchStatus.PLAYED, True, True, "Typing error"),
])
def test_valid_frames(score, match_date, status, has_result, override, reason):
    existing = Result("M001", 1, 0) if has_result else None
    match = make_match(match_date, status, existing)
    result, errors = record_result(match, *score, TODAY, override, reason)
    assert errors == []
    assert result == Result("M001", *score)
    assert match.result == result
    assert match.status == MatchStatus.PLAYED


# Ismail-1 AC2-8 | Category partition (error frames)
# Input: one error choice per frame, every other category valid
# Expected: rejected for that cause, match unchanged
@pytest.mark.parametrize(
    "score, match_date, status, has_result, override, reason, word", [
        # F8 negative score
        ((-1, 0), PAST, MatchStatus.SCHEDULED, False, False, None, "negative"),
        # F9 score over 30
        ((0, 31), PAST, MatchStatus.SCHEDULED, False, False, None, "30"),
        # F10 future date
        ((2, 1), FUTURE, MatchStatus.SCHEDULED, False, False, None, "future"),
        # F11 postponed, F12 cancelled, F13 abandoned
        ((2, 1), PAST, MatchStatus.POSTPONED, False, False, None, "postponed"),
        ((2, 1), PAST, MatchStatus.CANCELLED, False, False, None, "cancelled"),
        ((2, 1), PAST, MatchStatus.ABANDONED, False, False, None, "abandoned"),
        # F14 result exists, override off (a reason alone is not an override)
        ((2, 1), PAST, MatchStatus.PLAYED, True, False, "Typing error", "already"),
        # F15 result exists, override on without reason
        ((2, 1), PAST, MatchStatus.PLAYED, True, True, None, "reason"),
        # F16 override does not bypass the status check
        ((2, 1), PAST, MatchStatus.ABANDONED, True, True, "Typing error", "abandoned"),
    ])
def test_error_frames(score, match_date, status, has_result, override, reason,
                      word):
    existing = Result("M001", 1, 0) if has_result else None
    match = make_match(match_date, status, existing)
    result, errors = record_result(match, *score, TODAY, override, reason)
    assert result is None
    assert len(errors) == 1
    assert word in errors[0].lower()
    assert match == make_match(match_date, status, existing)


# Ismail-1 AC1 | Category partition (error frame F17)
# Input: match None, everything else valid | Expected: rejected
def test_missing_match_frame():
    result, errors = record_result(None, 2, 1, TODAY, True, "Typing error")
    assert result is None
    assert "exist" in errors[0].lower()
