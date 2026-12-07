# Technique: Equivalence partitioning
# Tool(s): pytest, coverage.py
# Owner: Ismail Mahomed
# Function under test: record_result (Ismail-1)
#
# Partitions (one test per class):
#   match          E1 exists (valid)            E2 None (invalid)
#   goals          E3 0 to 30 (valid)           E4 negative (invalid)   E5 over 30 (invalid)
#   match date     E6 today or earlier (valid)  E7 future (invalid)
#   status         E8 SCHEDULED (valid)         E9 POSTPONED  E10 CANCELLED  E11 ABANDONED (invalid)
#   existing score E12 none (valid)             E13 exists, no override (invalid)
#   override       E14 with a reason (valid)    E15 without a reason (invalid)

from datetime import date

from league.constants import MatchStatus, ResultType
from league.models import Match, Result
from league.results.IM_record_result import record_result

TODAY = date(2026, 12, 7)


def make_match(**changes):
    values = dict(match_id="M001", round_no=1, home_team_id="T001",
                  away_team_id="T002", match_date=date(2026, 12, 5))
    values.update(changes)
    return Match(**values)


def assert_rejected(outcome, word):
    """The result is None and the single error mentions the cause."""
    result, errors = outcome
    assert result is None
    assert len(errors) == 1
    assert word in errors[0].lower()


# Ismail-1 AC9 | Equivalence partitioning (E1, E3, E6, E8, E12)
# Input: scheduled match played two days ago, score 2-1
# Expected: Result M001 2-1 NORMAL, no errors, match PLAYED and holding the result
def test_valid_result_is_recorded():
    match = make_match()
    result, errors = record_result(match, 2, 1, TODAY)
    assert errors == []
    assert result == Result("M001", 2, 1, ResultType.NORMAL)
    assert match.status == MatchStatus.PLAYED
    assert match.result == result


# Ismail-1 AC1 | Equivalence partitioning (E2)
# Input: match None | Expected: rejected, match does not exist
def test_missing_match_is_rejected():
    assert_rejected(record_result(None, 2, 1, TODAY), "exist")


# Ismail-1 AC2 | Equivalence partitioning (E4)
# Input: home score -5 | Expected: rejected, negative score
def test_negative_home_score_is_rejected():
    assert_rejected(record_result(make_match(), -5, 1, TODAY), "negative")


# Ismail-1 AC2 | Equivalence partitioning (E4)
# Input: away score -5 | Expected: rejected, negative score
def test_negative_away_score_is_rejected():
    assert_rejected(record_result(make_match(), 1, -5, TODAY), "negative")


# Ismail-1 AC3 | Equivalence partitioning (E5)
# Input: home score 50 | Expected: rejected, over the limit of 30
def test_home_score_too_high_is_rejected():
    assert_rejected(record_result(make_match(), 50, 1, TODAY), "30")


# Ismail-1 AC3 | Equivalence partitioning (E5)
# Input: away score 50 | Expected: rejected, over the limit of 30
def test_away_score_too_high_is_rejected():
    assert_rejected(record_result(make_match(), 1, 50, TODAY), "30")


# Ismail-1 AC4 | Equivalence partitioning (E7)
# Input: match dated 20 Dec 2026, today 7 Dec | Expected: rejected, future match
def test_future_match_is_rejected():
    match = make_match(match_date=date(2026, 12, 20))
    assert_rejected(record_result(match, 2, 1, TODAY), "future")


# Ismail-1 AC5 | Equivalence partitioning (E9)
# Input: POSTPONED match | Expected: rejected and the match is left unchanged
def test_postponed_match_is_rejected():
    match = make_match(status=MatchStatus.POSTPONED)
    assert_rejected(record_result(match, 2, 1, TODAY), "postponed")
    assert match == make_match(status=MatchStatus.POSTPONED)


# Ismail-1 AC5 | Equivalence partitioning (E10)
# Input: CANCELLED match | Expected: rejected
def test_cancelled_match_is_rejected():
    match = make_match(status=MatchStatus.CANCELLED)
    assert_rejected(record_result(match, 2, 1, TODAY), "cancelled")


# Ismail-1 AC6 | Equivalence partitioning (E11)
# Input: ABANDONED match awaiting a decision | Expected: rejected
def test_abandoned_match_is_rejected():
    match = make_match(status=MatchStatus.ABANDONED)
    assert_rejected(record_result(match, 2, 1, TODAY), "abandoned")


# Ismail-1 AC7 | Equivalence partitioning (E13)
# Input: match already 1-0, new score 2-1, no override
# Expected: rejected and the old 1-0 result is kept
def test_existing_result_without_override_is_rejected():
    old = Result("M001", 1, 0)
    match = make_match(status=MatchStatus.PLAYED, result=old)
    assert_rejected(record_result(match, 2, 1, TODAY), "already")
    assert match.result == Result("M001", 1, 0)


# Ismail-1 AC7-8 | Equivalence partitioning (E14)
# Input: match already 1-0, new score 2-1, override with a reason
# Expected: 2-1 replaces 1-0; the old Result object is untouched so the
# caller can pass it to Ismail-2 to be reversed
def test_override_with_reason_replaces_result():
    old = Result("M001", 1, 0)
    match = make_match(status=MatchStatus.PLAYED, result=old)
    result, errors = record_result(match, 2, 1, TODAY, True, "Typing error")
    assert errors == []
    assert match.result == result == Result("M001", 2, 1)
    assert old == Result("M001", 1, 0)


# Ismail-1 AC8 | Equivalence partitioning (E15)
# Input: match already 1-0, override with no reason
# Expected: rejected and the old result is kept
def test_override_without_reason_is_rejected():
    match = make_match(status=MatchStatus.PLAYED, result=Result("M001", 1, 0))
    assert_rejected(record_result(match, 2, 1, TODAY, True), "reason")
    assert match.result == Result("M001", 1, 0)
