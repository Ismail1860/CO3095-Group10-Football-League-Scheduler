# Technique: Boundary value analysis
# Tool(s): pytest, coverage.py
# Owner: Ismail Mahomed
# Function under test: record_result (Ismail-1)
#
# Boundaries:
#   score       lower limit 0: -1, 0, 1      upper limit 30: 29, 30, 31
#   match date  today: yesterday, today, tomorrow
#   reason      length 0, blank, 1 character

from datetime import date

import pytest

from league.constants import MatchStatus
from league.models import Match, Result
from league.results.IM_record_result import record_result

TODAY = date(2026, 12, 7)


def make_match(**changes):
    values = dict(match_id="M001", round_no=1, home_team_id="T001",
                  away_team_id="T002", match_date=date(2026, 12, 5))
    values.update(changes)
    return Match(**values)


# Ismail-1 AC2-3 | Boundary value analysis
# Input: each score at 0, 1, 29 and 30 with the other score at 15
# Expected: recorded with exactly those goals
@pytest.mark.parametrize("home, away", [
    (0, 15), (1, 15), (29, 15), (30, 15),
    (15, 0), (15, 1), (15, 29), (15, 30),
])
def test_scores_on_or_inside_limits_are_recorded(home, away):
    result, errors = record_result(make_match(), home, away, TODAY)
    assert errors == []
    assert (result.home_goals, result.away_goals) == (home, away)


# Ismail-1 AC2 | Boundary value analysis
# Input: one score at -1, just below the lower limit
# Expected: rejected as negative, match still SCHEDULED
@pytest.mark.parametrize("home, away", [(-1, 15), (15, -1)])
def test_score_just_below_zero_is_rejected(home, away):
    match = make_match()
    result, errors = record_result(match, home, away, TODAY)
    assert result is None
    assert "negative" in errors[0].lower()
    assert match.status == MatchStatus.SCHEDULED


# Ismail-1 AC3 | Boundary value analysis
# Input: one score at 31, just above the upper limit
# Expected: rejected as over 30, match still SCHEDULED
@pytest.mark.parametrize("home, away", [(31, 15), (15, 31)])
def test_score_just_above_thirty_is_rejected(home, away):
    match = make_match()
    result, errors = record_result(match, home, away, TODAY)
    assert result is None
    assert "30" in errors[0]
    assert match.status == MatchStatus.SCHEDULED


# Ismail-1 AC4 | Boundary value analysis
# Input: match dated yesterday, then today | Expected: recorded
@pytest.mark.parametrize("match_date", [date(2026, 12, 6), date(2026, 12, 7)])
def test_match_up_to_today_is_recorded(match_date):
    result, errors = record_result(
        make_match(match_date=match_date), 2, 1, TODAY)
    assert errors == []
    assert result == Result("M001", 2, 1)


# Ismail-1 AC4 | Boundary value analysis
# Input: match dated tomorrow | Expected: rejected as a future match
def test_match_dated_tomorrow_is_rejected():
    match = make_match(match_date=date(2026, 12, 8))
    result, errors = record_result(match, 2, 1, TODAY)
    assert result is None
    assert "future" in errors[0].lower()


# Ismail-1 AC8 | Boundary value analysis
# Input: override with an empty reason, then a reason of only spaces
# Expected: rejected, reason required
@pytest.mark.parametrize("reason", ["", "   "])
def test_override_with_blank_reason_is_rejected(reason):
    match = make_match(status=MatchStatus.PLAYED, result=Result("M001", 1, 0))
    result, errors = record_result(match, 2, 1, TODAY, True, reason)
    assert result is None
    assert "reason" in errors[0].lower()


# Ismail-1 AC8 | Boundary value analysis
# Input: override with a 1-character reason | Expected: new score recorded
def test_override_with_shortest_reason_is_recorded():
    match = make_match(status=MatchStatus.PLAYED, result=Result("M001", 1, 0))
    result, errors = record_result(match, 2, 1, TODAY, True, "x")
    assert errors == []
    assert match.result == result == Result("M001", 2, 1)
