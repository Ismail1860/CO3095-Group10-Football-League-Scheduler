
from league.fixtures.YE_derby_spacing import space_derbies


def test_no_derbies_returns_unchanged_rounds():
    rounds = [[("A", "B")], [("B", "A")]]
    result, byes, failed, errors = space_derbies(
        rounds, [None, None], [], ["A", "B"]
    )
    assert result == rounds
    assert byes == [None, None]
    assert failed == []
    assert errors == []


def test_unknown_team_is_rejected():
    _, _, failed, errors = space_derbies(
        [[("A", "B")]] * 8,
        [None] * 8,
        [("A", "Z")],
        ["A", "B"],
    )
    assert errors
    assert failed


def test_derby_is_moved_from_first_round():
    rounds = [
        [("A", "B")],
        [("C", "D")],
        [("E", "F")],
        [("B", "A")],
        [("C", "D")],
        [("E", "F")],
        [("C", "D")],
        [("E", "F")],
    ]
    result, _, _, _ = space_derbies(
        rounds, [None] * 8, [("A", "B")],
        ["A", "B", "C", "D", "E", "F"],
    )
    assert all(
        tuple(sorted(match)) != ("A", "B")
        for match in result[0]
    )


def test_byes_move_with_whole_rounds():
    rounds = [
        [("A", "B")],
        [("C", "D")],
        [("E", "F")],
        [("B", "A")],
        [("G", "H")],
        [("I", "J")],
        [("K", "L")],
        [("M", "N")],
    ]
    byes = ["A", "B", "C", "D", "E", "F", "G", "H"]

    result, result_byes, _, _ = space_derbies(
        rounds, byes, [("A", "B")],
        ["A", "B", "C", "D", "E", "F", "G", "H",
         "I", "J", "K", "L", "M", "N"],
    )

    assert sorted(result_byes) == sorted(byes)

    # Each round must keep the bye that originally belonged to it.
    original_byes = {
        tuple(round_matches): bye
        for round_matches, bye in zip(rounds, byes)
    }

    for round_matches, bye in zip(result, result_byes):
        assert bye == original_byes[tuple(round_matches)]
