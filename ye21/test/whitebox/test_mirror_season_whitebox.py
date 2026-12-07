from league.fixtures.YE_mirror_season import mirror_second_half


def test_empty_first_half():
    _, _, errors = mirror_second_half(
        [],
        [],
        "double",
        []
    )

    assert errors


def test_home_away_reversed():
    rounds, _, errors = mirror_second_half(
        [[("A", "B")]],
        [None],
        "double",
        []
    )

    assert rounds[0][0] == ("B", "A")
    assert errors == []


def test_pair_count_branch():
    rounds, _, errors = mirror_second_half(
        [
            [("A", "B")],
            [("C", "D")]
        ],
        [None, None],
        "double",
        []
    )

    assert isinstance(errors, list)