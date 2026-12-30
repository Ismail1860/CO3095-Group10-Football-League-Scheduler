
"""Yousef-5: Spread out the derbies (owner: Yousef Rwis).

Keep derbies off the first and last rounds and spaced apart by swapping whole
rounds, reporting derbies that cannot be placed.
"""

from typing import List, Optional, Tuple

from league.constants import DERBY_MIN_GAP_DEFAULT, MAX_DERBIES_PER_ROUND


def _pair_key(pair: Tuple[str, str]) -> Tuple[str, str]:
    """Return a consistent key regardless of home/away order."""
    return tuple(sorted(pair))


def _home_away_violations(
    rounds: List[List[Tuple[str, str]]],
    byes: List[Optional[str]],
) -> int:
    """Count occurrences of three consecutive home or away matches."""
    teams = set()

    for round_matches in rounds:
        for home, away in round_matches:
            teams.add(home)
            teams.add(away)

    violations = 0

    for team in teams:
        previous = None
        streak = 0

        for index, round_matches in enumerate(rounds):
            bye = byes[index] if index < len(byes) else None

            if bye == team:
                continue

            venue = None
            for home, away in round_matches:
                if home == team:
                    venue = "H"
                    break
                if away == team:
                    venue = "A"
                    break

            if venue is None:
                continue

            if venue == previous:
                streak += 1
            else:
                previous = venue
                streak = 1

            if streak >= 3:
                violations += 1

    return violations


def _derby_score(
    rounds: List[List[Tuple[str, str]]],
    derby_pairs: List[Tuple[str, str]],
    min_gap: int,
) -> Tuple[int, List[Tuple[str, str]]]:
    """Score derby-rule violations and return pairs still in violation."""
    if not rounds:
        return len(derby_pairs), list(derby_pairs)

    last_round = len(rounds) - 1
    derby_rounds = {}
    round_counts = [0] * len(rounds)
    team_derby_rounds = {}

    for index, round_matches in enumerate(rounds):
        for match in round_matches:
            key = _pair_key(match)

            for derby in derby_pairs:
                if key == _pair_key(derby):
                    derby_rounds.setdefault(_pair_key(derby), []).append(index)
                    round_counts[index] += 1

                    for team in derby:
                        team_derby_rounds.setdefault(team, []).append(index)
                    break

    score = 0
    failed = []

    for derby in derby_pairs:
        key = _pair_key(derby)
        positions = sorted(derby_rounds.get(key, []))
        pair_failed = False

        for position in positions:
            if position == 0 or position == last_round:
                score += 1
                pair_failed = True

        if len(positions) < 2:
            score += 1
            pair_failed = True
        else:
            for first, second in zip(positions, positions[1:]):
                if second - first < min_gap:
                    score += min_gap - (second - first)
                    pair_failed = True

        if pair_failed:
            failed.append(derby)

    for count in round_counts:
        if count > MAX_DERBIES_PER_ROUND:
            score += count - MAX_DERBIES_PER_ROUND

    for positions in team_derby_rounds.values():
        unique_positions = sorted(set(positions))
        for first, second in zip(unique_positions, unique_positions[1:]):
            if second - first == 1:
                score += 1

    return score, failed


def space_derbies(
    rounds: List[List[Tuple[str, str]]],
    byes: List[Optional[str]],
    derby_pairs: List[Tuple[str, str]],
    team_ids: List[str],
    min_gap: int = DERBY_MIN_GAP_DEFAULT,
) -> Tuple[
    List[List[Tuple[str, str]]],
    List[Optional[str]],
    List[Tuple[str, str]],
    List[str],
]:
    """Spread derby fixtures across the season by swapping whole rounds."""
    result = [list(round_matches) for round_matches in rounds]
    result_byes = list(byes)
    errors = []

    if not derby_pairs:
        return result, result_byes, [], errors

    known_teams = set(team_ids)

    for derby in derby_pairs:
        if (
            len(derby) != 2
            or derby[0] == derby[1]
            or derby[0] not in known_teams
            or derby[1] not in known_teams
        ):
            errors.append(f"Unknown or invalid derby pair: {derby}")

    if errors:
        return result, result_byes, list(derby_pairs), errors

    if min_gap < 1:
        return result, result_byes, list(derby_pairs), [
            "Minimum derby gap must be at least 1"
        ]

    if len(result) < 3:
        return result, result_byes, list(derby_pairs), [
            "Not enough rounds to keep derbies out of the first and last rounds"
        ]

    if len(result_byes) < len(result):
        result_byes.extend([None] * (len(result) - len(result_byes)))

    original_home_away_violations = _home_away_violations(
        result, result_byes
    )

    score, _ = _derby_score(result, derby_pairs, min_gap)

    def ordering_key(current_rounds):
        """Represent the current ordering so it cannot be revisited."""
        return tuple(
            tuple(sorted(round_matches))
            for round_matches in current_rounds
        )

    visited = set()

    # Try whole-round swaps. Equal-score swaps are allowed to escape local
    # optima, but previously visited orderings are never repeated.
    while score > 0:
        current_key = ordering_key(result)

        if current_key in visited:
            break

        visited.add(current_key)

        best_score = score
        best_swap = None
        equal_score_swap = None

        for first in range(len(result)):
            for second in range(first + 1, len(result)):
                candidate = [list(r) for r in result]
                candidate[first], candidate[second] = (
                    candidate[second],
                    candidate[first],
                )

                candidate_byes = list(result_byes)
                candidate_byes[first], candidate_byes[second] = (
                    candidate_byes[second],
                    candidate_byes[first],
                )

                if ordering_key(candidate) in visited:
                    continue

                if _home_away_violations(
                    candidate, candidate_byes
                ) > original_home_away_violations:
                    continue

                candidate_score, _ = _derby_score(
                    candidate, derby_pairs, min_gap
                )

                if candidate_score < best_score:
                    best_score = candidate_score
                    best_swap = (first, second)
                elif (
                    candidate_score == score
                    and equal_score_swap is None
                ):
                    equal_score_swap = (first, second)

        chosen_swap = best_swap or equal_score_swap

        if chosen_swap is None:
            break

        first, second = chosen_swap

        result[first], result[second] = result[second], result[first]
        result_byes[first], result_byes[second] = (
            result_byes[second],
            result_byes[first],
        )

        score, _ = _derby_score(result, derby_pairs, min_gap)

    _, failed = _derby_score(result, derby_pairs, min_gap)

    if failed:
        errors.append(
            "Some derbies could not be placed while satisfying all spacing rules"
        )

    return result, result_byes, failed, errors
