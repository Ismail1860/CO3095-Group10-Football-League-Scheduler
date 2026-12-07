from league.fixtures.YE_round_robin import generate_pairings


def test_less_than_two_teams():
    _, _, _, errors = generate_pairings(
        ["A"],
        [],
        "single",
    )

    assert errors


def test_even_teams_branch():
    rounds, _, _, errors = generate_pairings(
        ["A", "B", "C", "D"],
        [],
        "single",
    )

    assert errors == []
    assert len(rounds) == 3


def test_odd_teams_branch():
    rounds, byes, _, errors = generate_pairings(
        ["A", "B", "C"],
        [],
        "single",
    )

    assert errors == []
    assert any(b is not None for b in byes)


def test_double_format_branch():
    _, _, total, errors = generate_pairings(
        ["A", "B", "C", "D"],
        [],
        "double",
    )

    assert errors == []
    assert total == 6