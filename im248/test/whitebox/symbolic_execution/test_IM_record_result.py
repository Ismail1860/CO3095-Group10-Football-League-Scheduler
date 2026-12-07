# Technique: Symbolic execution
# Tool(s): pytest, coverage.py (path conditions solved by hand)
# Owner: Ismail Mahomed
# Function under test: record_result (Ismail-1)
# Tree and path conditions: docs/symbolic/im248/IM_record_result.md
#
# Symbols: M match, H home goals, A away goals, D match date, T today,
#          S status, X existing result, O override, R reason
# Each test input is a solution of one path condition (PC).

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


# Ismail-1 AC1 | Symbolic execution PC1: M = None
# Input: M=None | Expected: rejected, match does not exist
def test_symbolic_pc1():
    assert_rejected(record_result(None, 0, 0, TODAY), "exist")


# Ismail-1 AC2-8 | Symbolic execution PC2 to PC9
# Input: a solution of each rejecting path condition
# Expected: the rejection at the end of that path
@pytest.mark.parametrize("home, away, match_date, status, has_result, override, word", [
    # PC2: M exists, H<0 or A<0. Solution H=-1, A=0
    (-1, 0, PAST, MatchStatus.SCHEDULED, False, False, "negative"),
    # PC3: H>=0, A>=0, H>30 or A>30. Solution H=31, A=0
    (31, 0, PAST, MatchStatus.SCHEDULED, False, False, "30"),
    # PC4: 0<=H,A<=30, D set, D>T. Solution D=T+1
    (0, 0, TOMORROW, MatchStatus.SCHEDULED, False, False, "future"),
    # PC5: ... D<=T, S=POSTPONED
    (0, 0, TODAY, MatchStatus.POSTPONED, False, False, "postponed"),
    # PC6: ... S!=POSTPONED, S=CANCELLED
    (0, 0, TODAY, MatchStatus.CANCELLED, False, False, "cancelled"),
    # PC7: ... S not in {POSTPONED, CANCELLED}, S=ABANDONED
    (0, 0, TODAY, MatchStatus.ABANDONED, False, False, "abandoned"),
    # PC8: ... S not blocked, X exists, O=False
    (0, 0, TODAY, MatchStatus.PLAYED, True, False, "already"),
    # PC9: ... X exists, O=True, R missing. Solution R=None
    (0, 0, TODAY, MatchStatus.PLAYED, True, True, "reason"),
])
def test_symbolic_pc2_to_pc9(home, away, match_date, status, has_result,
                             override, word):
    existing = Result("M001", 1, 1) if has_result else None
    match = make_match(match_date, status, existing)
    assert_rejected(record_result(match, home, away, TODAY, override), word)


# Ismail-1 AC8-9 | Symbolic execution
# PC10: scores in range, D<=T, S not blocked, X exists, O=True, R not blank
# Input: H=0, A=0, D=T, S=PLAYED, X=1-1, R="x" | Expected: 0-0 recorded
def test_symbolic_pc10():
    match = make_match(TODAY, MatchStatus.PLAYED, Result("M001", 1, 1))
    assert_recorded(match, record_result(match, 0, 0, TODAY, True, "x"), 0, 0)


# Ismail-1 AC9 | Symbolic execution
# PC11: scores in range, D<=T, S not blocked, X=None
# Input: H=0, A=0, D=T, S=SCHEDULED | Expected: 0-0 recorded
def test_symbolic_pc11():
    match = make_match(TODAY)
    assert_recorded(match, record_result(match, 0, 0, TODAY), 0, 0)
