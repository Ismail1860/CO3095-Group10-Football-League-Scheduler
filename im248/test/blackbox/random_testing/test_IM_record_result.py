# Technique: Random testing
# Tool(s): pytest, coverage.py, random (seeded so every run is the same)
# Owner: Ismail Mahomed
# Function under test: record_result (Ismail-1)

import copy
import random
from datetime import date, timedelta

from league.constants import MatchStatus
from league.models import Match, Result
from league.results.IM_record_result import record_result

TODAY = date(2026, 12, 7)
RUNS = 500


def random_match(rng, statuses, earliest, latest, has_result):
    return Match(
        "M%03d" % rng.randint(1, 999), rng.randint(1, 38), "T001", "T002",
        match_date=TODAY + timedelta(days=rng.randint(earliest, latest)),
        status=rng.choice(statuses),
        result=Result("M000", 1, 0) if has_result else None)


# Ismail-1 AC9 | Random testing
# Input: 500 random valid scores (0 to 30) for scheduled matches up to today
# Expected: every one is recorded exactly and the match becomes PLAYED
def test_random_valid_results_are_recorded():
    rng = random.Random(3095)
    for _ in range(RUNS):
        match = random_match(rng, [MatchStatus.SCHEDULED], -200, 0, False)
        home, away = rng.randint(0, 30), rng.randint(0, 30)
        result, errors = record_result(match, home, away, TODAY)
        assert errors == []
        assert result == Result(match.match_id, home, away)
        assert match.result == result
        assert match.status == MatchStatus.PLAYED


# Ismail-1 AC2-3 | Random testing
# Input: 500 random scores with at least one outside 0 to 30
# Expected: every one is rejected and the match is unchanged
def test_random_out_of_range_scores_are_rejected():
    rng = random.Random(3096)
    for _ in range(RUNS):
        match = random_match(rng, [MatchStatus.SCHEDULED], -200, 0, False)
        before = copy.deepcopy(match)
        bad = rng.choice([rng.randint(-1000, -1), rng.randint(31, 1000)])
        scores = [bad, rng.randint(-40, 40)]
        rng.shuffle(scores)
        result, errors = record_result(match, *scores, TODAY)
        assert result is None
        assert errors != []
        assert match == before


# Ismail-1 AC1-9 | Random testing
# Input: 500 fully random calls (any status, date, score, override, reason)
# Expected: either recorded (PLAYED, no errors) or rejected (errors, match
# unchanged), never a mixture; blocked statuses are never recorded
def test_random_calls_record_fully_or_not_at_all():
    rng = random.Random(3097)
    accepted = 0
    for _ in range(RUNS):
        match = random_match(rng, MatchStatus.ALL, -30, 5,
                             rng.random() < 0.5)
        before = copy.deepcopy(match)
        result, errors = record_result(
            match, rng.randint(-2, 32), rng.randint(-2, 32), TODAY,
            rng.random() < 0.5, rng.choice([None, "", "Typing error"]))
        if result is None:
            assert errors != []
            assert match == before
        else:
            accepted += 1
            assert errors == []
            assert match.status == MatchStatus.PLAYED
            assert match.result == result
            assert before.match_date <= TODAY
            assert before.status not in (
                MatchStatus.POSTPONED, MatchStatus.CANCELLED,
                MatchStatus.ABANDONED)
    assert 0 < accepted < RUNS  # both outcomes were really exercised
