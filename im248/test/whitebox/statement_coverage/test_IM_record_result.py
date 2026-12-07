# Technique: Statement coverage
# Tool(s): pytest, coverage.py
# Owner: Ismail Mahomed
# Function under test: record_result (Ismail-1)
# Goal: run every statement at least once. Each rejection has its own return
# statement, so there is one test per return (10).

from datetime import date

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


# Ismail-1 AC1 | Statement coverage | Input: match None
# Expected: "does not exist" return
def test_statement_match_missing():
    assert_rejected(record_result(None, 1, 0, TODAY), "exist")


# Ismail-1 AC2 | Statement coverage | Input: score -1 to 0
# Expected: "negative" return
def test_statement_negative_score():
    assert_rejected(record_result(make_match(), -1, 0, TODAY), "negative")


# Ismail-1 AC3 | Statement coverage | Input: score 31 to 0
# Expected: "over 30" return
def test_statement_score_over_limit():
    assert_rejected(record_result(make_match(), 31, 0, TODAY), "30")


# Ismail-1 AC4 | Statement coverage | Input: match dated tomorrow
# Expected: "future" return
def test_statement_future_match():
    assert_rejected(record_result(make_match(TOMORROW), 1, 0, TODAY), "future")


# Ismail-1 AC5 | Statement coverage | Input: POSTPONED match
# Expected: "postponed" return
def test_statement_postponed():
    match = make_match(status=MatchStatus.POSTPONED)
    assert_rejected(record_result(match, 1, 0, TODAY), "postponed")


# Ismail-1 AC5 | Statement coverage | Input: CANCELLED match
# Expected: "cancelled" return
def test_statement_cancelled():
    match = make_match(status=MatchStatus.CANCELLED)
    assert_rejected(record_result(match, 1, 0, TODAY), "cancelled")


# Ismail-1 AC6 | Statement coverage | Input: ABANDONED match
# Expected: "abandoned" return
def test_statement_abandoned():
    match = make_match(status=MatchStatus.ABANDONED)
    assert_rejected(record_result(match, 1, 0, TODAY), "abandoned")


# Ismail-1 AC7 | Statement coverage | Input: existing 0-0, override off
# Expected: "already has a result" return
def test_statement_existing_result():
    match = make_match(status=MatchStatus.PLAYED, existing=Result("M001", 0, 0))
    assert_rejected(record_result(match, 1, 0, TODAY), "already")


# Ismail-1 AC8 | Statement coverage | Input: existing 0-0, override, no reason
# Expected: "needs a reason" return
def test_statement_override_without_reason():
    match = make_match(status=MatchStatus.PLAYED, existing=Result("M001", 0, 0))
    assert_rejected(record_result(match, 1, 0, TODAY, True), "reason")


# Ismail-1 AC9 | Statement coverage | Input: scheduled past match, score 1-0
# Expected: the final statements store the result and set PLAYED
def test_statement_recorded():
    match = make_match()
    assert_recorded(match, record_result(match, 1, 0, TODAY), 1, 0)
