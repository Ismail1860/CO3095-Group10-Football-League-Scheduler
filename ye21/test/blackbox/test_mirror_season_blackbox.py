from league.fixtures.YE_mirror_season import mirror_second_half


def test_double_format():
    first_half = [
        [("A", "B"), ("C", "D")]
    ]

    rounds, byes, errors = mirror_second_half(
        first_half,
        [None],
        "double",
        []
    )

    assert len(rounds) == 1
    assert errors == []


def test_single_format_rejected():
    _, _, errors = mirror_second_half(
        [[("A", "B")]],
        [None],
        "single",
        []
    )

    assert errors