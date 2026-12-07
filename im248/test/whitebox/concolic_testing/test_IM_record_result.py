# Technique: Concolic testing
# Tool(s): pytest, coverage.py (constraints negated and solved by hand)
# Owner: Ismail Mahomed
# Function under test: record_result (Ismail-1)
# Run table: docs/symbolic/im248/IM_record_result.md
#
# Start from one concrete input, record the path condition it follows, negate
# the last constraint, solve it, and run again. Only the values named in the
# negated constraint change; everything else is kept from the run before.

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


# Ismail-1 AC1 | Concolic testing run 1 (seed)
# Input: M=None, H=-4, A=40, O=False, R=None | Expected: rejected
# Path: M=None. Negate -> M exists (run 2)
def test_concolic_run_1():
    assert_rejected(record_result(None, -4, 40, TODAY), "exist")


# Ismail-1 AC2-8 | Concolic testing runs 2 to 9
# Input: solved from the negated last constraint of the run before
# Expected: the next rejection in the function
@pytest.mark.parametrize("home, away, match_date, status, override, word", [
    # Run 2: M exists, dated tomorrow, POSTPONED, has a result. Path ends H<0 or A<0
    (-4, 40, TOMORROW, MatchStatus.POSTPONED, False, "negative"),
    # Run 3: solve H>=0, A>=0 -> H=0. Path ends H>30 or A>30
    (0, 40, TOMORROW, MatchStatus.POSTPONED, False, "30"),
    # Run 4: solve H<=30, A<=30 -> A=30. Path ends D>T
    (0, 30, TOMORROW, MatchStatus.POSTPONED, False, "future"),
    # Run 5: solve D<=T -> D=T. Path ends S=POSTPONED
    (0, 30, TODAY, MatchStatus.POSTPONED, False, "postponed"),
    # Run 6: solve S!=POSTPONED -> CANCELLED. Path ends S=CANCELLED
    (0, 30, TODAY, MatchStatus.CANCELLED, False, "cancelled"),
    # Run 7: solve S!=CANCELLED too -> ABANDONED. Path ends S=ABANDONED
    (0, 30, TODAY, MatchStatus.ABANDONED, False, "abandoned"),
    # Run 8: solve S!=ABANDONED too -> PLAYED. Path ends X exists, O=False
    (0, 30, TODAY, MatchStatus.PLAYED, False, "already"),
    # Run 9: solve O=True. Path ends R missing
    (0, 30, TODAY, MatchStatus.PLAYED, True, "reason"),
])
def test_concolic_runs_2_to_9(home, away, match_date, status, override, word):
    match = make_match(match_date, status, Result("M001", 1, 1))
    assert_rejected(record_result(match, home, away, TODAY, override), word)


# Ismail-1 AC8-9 | Concolic testing run 10
# Input: solve R not blank -> R="x", the rest as run 9 | Expected: recorded
# Path: X exists, O=True, R given. Last constraint with an unexplored side: X
def test_concolic_run_10():
    match = make_match(TODAY, MatchStatus.PLAYED, Result("M001", 1, 1))
    assert_recorded(match, record_result(match, 0, 30, TODAY, True, "x"), 0, 30)


# Ismail-1 AC9 | Concolic testing run 11
# Input: solve X=None, the rest as run 10 | Expected: recorded
# Path: X=None. Every constraint has now been explored both ways, so stop
def test_concolic_run_11():
    match = make_match(TODAY, MatchStatus.PLAYED, None)
    assert_recorded(match, record_result(match, 0, 30, TODAY, True, "x"), 0, 30)
