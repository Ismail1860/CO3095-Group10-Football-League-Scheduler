from league.fixtures.YE_home_away import assign_home_away


def test_valid_schedule():
    rounds = [
        [("A", "B"), ("C", "D")],
        [("A", "C"), ("B", "D")]
    ]

    assigned, breaks, errors = assign_home_away(
        rounds,
        [None, None],
        []
    )

    assert assigned
    assert isinstance(breaks, dict)


def test_ground_share():
    rounds = [
        [("A", "C"), ("B", "D")]
    ]

    assigned, _, _ = assign_home_away(
        rounds,
        [None],
        [("A", "B")]
    )

    homes = {m[0] for m in assigned[0]}

    assert not ("A" in homes and "B" in homes)