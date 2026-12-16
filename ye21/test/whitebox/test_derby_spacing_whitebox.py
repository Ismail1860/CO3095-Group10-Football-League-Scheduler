
from league.fixtures.YE_derby_spacing import (
    _derby_score,
    _home_away_violations,
    space_derbies,
)


def test_derby_score_detects_first_round_violation():
    rounds = [[("A", "B")], [("C", "D")], [("B", "A")]]
    score, failed = _derby_score(rounds, [("A", "B")], 2)
    assert score > 0
    assert failed == [("A", "B")]


def test_home_away_violation_detects_three_consecutive():
    rounds = [
        [("A", "B")],
        [("A", "C")],
        [("A", "D")],
    ]
    assert _home_away_violations(rounds, [None, None, None]) > 0


def test_invalid_gap_is_rejected():
    _, _, failed, errors = space_derbies(
        [[("A", "B")]] * 8,
        [None] * 8,
        [("A", "B")],
        ["A", "B"],
        min_gap=0,
    )
    assert errors
    assert failed


def test_unplaceable_derby_is_reported():
    rounds = [[("A", "B")], [("C", "D")]]
    _, _, failed, errors = space_derbies(
        rounds, [None, None], [("A", "B")],
        ["A", "B", "C", "D"],
    )
    assert failed
    assert errors
