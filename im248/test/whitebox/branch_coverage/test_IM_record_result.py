# Technique: Branch coverage
# Tool(s): pytest, coverage.py (run with --branch)
# Owner: Ismail Mahomed
# Function under test: record_result (Ismail-1)
# Goal: make each of the 10 decisions both true and false. Decisions with
# "and"/"or" also have each condition inside them made true and false.
#
#   D1 match is None             D6 status CANCELLED
#   D2 home < 0 or away < 0      D7 status ABANDONED
#   D3 home > 30 or away > 30    D8 match.result is not None
#   D4 date set and date > today D9 not override
#   D5 status POSTPONED          D10 reason None or blank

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


# Ismail-1 AC1 | Branch coverage | Input: match None
# Expected: D1 true, rejected
def test_branch_d1_true():
    assert_rejected(record_result(None, 1, 0, TODAY), "exist")


# Ismail-1 AC2-3 | Branch coverage
# Input: one score out of range at a time
# Expected: D2 or D3 true through the named condition, rejected
@pytest.mark.parametrize("home, away, word", [
    (-1, 0, "negative"),  # D2 true, home condition
    (0, -1, "negative"),  # D2 true, away condition
    (31, 0, "30"),        # D3 true, home condition
    (0, 31, "30"),        # D3 true, away condition
])
def test_branch_d2_d3_true(home, away, word):
    assert_rejected(record_result(make_match(), home, away, TODAY), word)


# Ismail-1 AC4 | Branch coverage | Input: match dated tomorrow
# Expected: D4 true, rejected
def test_branch_d4_true():
    assert_rejected(record_result(make_match(TOMORROW), 1, 0, TODAY), "future")


# Ismail-1 AC5-6 | Branch coverage | Input: each blocked status
# Expected: D5, D6 or D7 true, rejected
@pytest.mark.parametrize("status, word", [
    (MatchStatus.POSTPONED, "postponed"),  # D5 true
    (MatchStatus.CANCELLED, "cancelled"),  # D6 true
    (MatchStatus.ABANDONED, "abandoned"),  # D7 true
])
def test_branch_d5_d6_d7_true(status, word):
    assert_rejected(record_result(make_match(status=status), 1, 0, TODAY), word)


# Ismail-1 AC4, AC9 | Branch coverage
# Input: match with a past date, then with no date
# Expected: D1 to D8 all false (D4 false through each condition), recorded
@pytest.mark.parametrize("match_date", [PAST, None])
def test_branch_d1_to_d8_false(match_date):
    match = make_match(match_date)
    assert_recorded(match, record_result(match, 1, 0, TODAY), 1, 0)


# Ismail-1 AC7 | Branch coverage | Input: existing 0-0, override off
# Expected: D8 true, D9 true, rejected
def test_branch_d8_d9_true():
    match = make_match(status=MatchStatus.PLAYED, existing=Result("M001", 0, 0))
    assert_rejected(record_result(match, 1, 0, TODAY), "already")


# Ismail-1 AC8 | Branch coverage
# Input: existing 0-0, override on, reason None then blank
# Expected: D9 false, D10 true through each condition, rejected
@pytest.mark.parametrize("reason", [None, " "])
def test_branch_d10_true(reason):
    match = make_match(status=MatchStatus.PLAYED, existing=Result("M001", 0, 0))
    assert_rejected(record_result(match, 1, 0, TODAY, True, reason), "reason")


# Ismail-1 AC8-9 | Branch coverage
# Input: existing 0-0, override on, reason "Typing error"
# Expected: D9 false, D10 false, new score recorded
def test_branch_d9_d10_false():
    match = make_match(status=MatchStatus.PLAYED, existing=Result("M001", 0, 0))
    outcome = record_result(match, 1, 0, TODAY, True, "Typing error")
    assert_recorded(match, outcome, 1, 0)
