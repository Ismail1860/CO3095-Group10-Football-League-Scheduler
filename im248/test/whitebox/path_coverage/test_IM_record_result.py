# Technique: Path coverage
# Tool(s): pytest, coverage.py
# Owner: Ismail Mahomed
# Function under test: record_result (Ismail-1)
# Goal: run every independent path. Cyclomatic complexity is 10 decisions + 1
# = 11, and the function has exactly 11 entry-to-exit paths (no loops), so the
# basis set is also the full set. Decisions D1 to D10 are numbered in order.
#
#   P1  D1T                  P7  D1F..D6F D7T
#   P2  D1F D2T              P8  D1F..D7F D8T D9T
#   P3  D1F D2F D3T          P9  D1F..D7F D8T D9F D10T
#   P4  D1F..D3F D4T         P10 D1F..D7F D8T D9F D10F
#   P5  D1F..D4F D5T         P11 D1F..D7F D8F
#   P6  D1F..D5F D6T

from datetime import date

import pytest

from league.constants import MatchStatus
from league.models import Match, Result
from league.results.IM_record_result import record_result

TODAY = date(2026, 12, 7)
PAST = date(2026, 12, 5)
TOMORROW = date(2026, 12, 8)


def make_match(match_date=PAST, status=MatchStatus.SCHEDULED, existing=None):
    return Match("M001", 1, "T001", "T002", match_date=match_date,
                 status=status, result=existing)


def assert_rejected(outcome, word):
    """The result is None and the single error mentions the cause."""
    result, errors = outcome
    assert result is None
    assert len(errors) == 1
    assert word in errors[0].lower()


def assert_recorded(match, outcome, home, away):
    """The score is stored on the match, which is now PLAYED."""
    result, errors = outcome
    assert errors == []
    assert result == Result("M001", home, away)
    assert match.result == result
    assert match.status == MatchStatus.PLAYED


# Ismail-1 AC1 | Path coverage P1 | Input: match None | Expected: rejected
def test_path_p1():
    assert_rejected(record_result(None, 3, 2, TODAY), "exist")


# Ismail-1 AC2-7 | Path coverage P2 to P9
# Input: the first true decision on each rejecting path
# Expected: rejected with that decision's message
@pytest.mark.parametrize(
    "home, away, match_date, status, has_result, override, word", [
        (3, -2, PAST, MatchStatus.SCHEDULED, False, False, "negative"),    # P2
        (3, 32, PAST, MatchStatus.SCHEDULED, False, False, "30"),          # P3
        (3, 2, TOMORROW, MatchStatus.SCHEDULED, False, False, "future"),   # P4
        (3, 2, PAST, MatchStatus.POSTPONED, False, False, "postponed"),    # P5
        (3, 2, PAST, MatchStatus.CANCELLED, False, False, "cancelled"),    # P6
        (3, 2, PAST, MatchStatus.ABANDONED, False, False, "abandoned"),    # P7
        (3, 2, PAST, MatchStatus.PLAYED, True, False, "already"),          # P8
        (3, 2, PAST, MatchStatus.PLAYED, True, True, "reason"),            # P9
    ])
def test_paths_p2_to_p9(home, away, match_date, status, has_result, override,
                        word):
    existing = Result("M001", 1, 1) if has_result else None
    match = make_match(match_date, status, existing)
    assert_rejected(record_result(match, home, away, TODAY, override), word)


# Ismail-1 AC8-9 | Path coverage P10
# Input: existing 1-1, new score 3-2, override with a reason
# Expected: 3-2 recorded
def test_path_p10():
    match = make_match(status=MatchStatus.PLAYED, existing=Result("M001", 1, 1))
    outcome = record_result(match, 3, 2, TODAY, True, "Referee report")
    assert_recorded(match, outcome, 3, 2)


# Ismail-1 AC9 | Path coverage P11
# Input: scheduled past match with no result, score 3-2 | Expected: recorded
def test_path_p11():
    match = make_match()
    assert_recorded(match, record_result(match, 3, 2, TODAY), 3, 2)
