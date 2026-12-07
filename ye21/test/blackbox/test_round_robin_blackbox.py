from league.fixtures.YE_round_robin import generate_pairings


def test_two_teams():
    rounds, byes, total, errors = generate_pairings(
        ["A", "B"], [], "single"
    )

    assert errors == []
    assert len(rounds) == 1
    assert total == 1


def test_duplicate_teams():
    _, _, _, errors = generate_pairings(
        ["A", "A"], [], "single"
    )

    assert errors


def test_invalid_format():
    _, _, _, errors = generate_pairings(
        ["A", "B"], [], "abc"
    )

    assert errors


def test_withdrawn_team():
    rounds, _, _, errors = generate_pairings(
        ["A", "B", "C"],
        ["C"],
        "single",
    )

    assert errors == []
    assert len(rounds) == 1


def test_odd_team_count():
    rounds, byes, _, errors = generate_pairings(
        ["A", "B", "C"],
        [],
        "single",
    )

    assert errors == []
    assert len(byes) == 3