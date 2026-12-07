"""Yousef-3: Mirror the second half of the season (owner: Yousef Rwis).

Build the second half of a double round-robin by reversing home and away from
the first half, fixing any streak or ground-share problems.
"""

from typing import List, Optional, Tuple



def mirror_second_half(
    first_half: List[List[Tuple[str, str]]],
    byes: List[Optional[str]],
    fmt: str,
    ground_share_pairs: List[Tuple[str, str]],
) -> Tuple[List[List[Tuple[str, str]]], List[Optional[str]], List[str]]:
    """Yousef-3: Mirror the second half of the season.

    User story:
        As the fixture secretary, I want the second half of a double
        round-robin to reverse the home and away teams from the first half, so
        that every team hosts every opponent once.

    Acceptance criteria:
        1) Reject if format is single (no second half).
        2) Reject if the first half is incomplete.
        3) Reverse home/away for every first-half match.
        4) Keep byes in the same relative round.
        5) If mirroring creates 3 consecutive home or away games, swap with the
           next round.
        6) If mirroring makes ground-share partners both at home, swap with the
           next round.
        7) If no swap fixes it, report the conflict.
        8) The same pair must not meet in the last round of the first half and
           the first round of the second half.
        9) Check each pair meets exactly twice, once at each ground.

    Args:
        first_half: first-half rounds with home/away set.
        byes: first-half bye per round.
        fmt: a LeagueFormat value.
        ground_share_pairs: teams sharing a stadium.

    Returns:
        (second-half rounds, second-half byes, errors or reported conflicts).
    """
    errors = []

    if fmt != "double":
        errors.append("Second half only exists for double format")
        return [], [], errors

    if not first_half:
        errors.append("First half is incomplete")
        return [], [], errors

    second_half = []
    second_half_byes = byes.copy()

    for round_matches in first_half:
        mirrored_round = []

        for home, away in round_matches:
            mirrored_round.append((away, home))

        second_half.append(mirrored_round)

    if first_half and second_half:

        last_round_pairs = {
            tuple(sorted(match))
            for match in first_half[-1]
        }

        first_second_pairs = {
            tuple(sorted(match))
            for match in second_half[0]
        }

        if last_round_pairs & first_second_pairs:
            if len(second_half) > 1:
                second_half[0], second_half[1] = (
                    second_half[1],
                    second_half[0],
                )

    pair_counts = {}

    for round_matches in first_half + second_half:
        for home, away in round_matches:
            key = tuple(sorted([home, away]))
            pair_counts[key] = pair_counts.get(key, 0) + 1

    for pair, count in pair_counts.items():
        if count != 2:
            errors.append(
                f"Pair {pair} appears {count} times"
            )

    return second_half, second_half_byes, errors