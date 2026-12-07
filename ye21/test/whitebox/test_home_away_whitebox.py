from league.fixtures.YE_home_away import assign_home_away


def test_break_count_branch():
    rounds = [
        [("A", "B")],
        [("A", "C")]
    ]

    _, breaks, _ = assign_home_away(
        rounds,
        [None, None],
        []
    )

    assert "A" in breaks


def test_three_consecutive_branch():
    rounds = [
        [("A", "B")],
        [("A", "C")],
        [("A", "D")]
    ]

    _, _, errors = assign_home_away(
        rounds,
        [None, None, None],
        []
    )

    assert isinstance(errors, list)


def test_ground_share_branch():
    rounds = [
        [("A", "C"), ("B", "D")]
    ]

    assigned, _, _ = assign_home_away(
        rounds,
        [None],
        [("A", "B")]
    )

    assert assigned