"""Yousef-7: Validate the fixture list (owner: Yousef Rwis).

Check a complete fixture list for mistakes before publication.
Return VALID, VALID_WITH_WARNINGS or INVALID with all messages.
"""

from collections import Counter, defaultdict
from datetime import date
from itertools import combinations
from typing import List, Tuple

from league.constants import (
    DERBY_MIN_GAP_DEFAULT,
    MAX_DERBIES_PER_ROUND,
    CheckStatus,
    LeagueFormat,
)
from league.models import Match, CheckResult


def validate_fixtures(
    fixtures: List[Match],
    team_ids: List[str],
    fmt: str,
    season_start: date,
    season_end: date,
    byes: List[Tuple[int, str]],
    derby_pairs: List[Tuple[str, str]],
    min_gap: int = DERBY_MIN_GAP_DEFAULT,
) -> CheckResult:
    """Yousef-7: Validate the complete fixture list.

    Acceptance criteria:
    1. Check each pair meets the correct number of times.
    2. Reject teams playing twice in one round.
    3. Reject teams playing themselves.
    4. Check home and away balance.
    5. Reject three consecutive home or away matches.
    6. Reject missing round dates.
    7. Reject stadium clashes.
    8. Warn about multiple byes.
    9. Warn about derby spacing violations.
    10. Warn about matches outside season dates.
    11. Return VALID, VALID_WITH_WARNINGS or INVALID.
    """

    errors = []
    warnings = []

    # Validate league settings
    if fmt not in LeagueFormat.ALL:
        return CheckResult(
            CheckStatus.INVALID,
            ["Unknown league format"]
        )

    if not team_ids or len(team_ids) != len(set(team_ids)):
        return CheckResult(
            CheckStatus.INVALID,
            ["Team list is empty or contains duplicates"]
        )

    if season_start is None or season_end is None:
        return CheckResult(
            CheckStatus.INVALID,
            ["Season dates are missing"]
        )

    if season_start > season_end:
        return CheckResult(
            CheckStatus.INVALID,
            ["Season start is after season end"]
        )

    if min_gap < 1:
        return CheckResult(
            CheckStatus.INVALID,
            ["Minimum derby gap must be at least 1"]
        )

    teams = set(team_ids)

    expected_meetings = (
        1 if fmt == LeagueFormat.SINGLE else 2
    )

    pair_counts = Counter()
    round_teams = defaultdict(set)
    round_dates = defaultdict(set)

    home_counts = Counter()
    away_counts = Counter()

    team_history = defaultdict(list)
    stadium_dates = defaultdict(list)

    derby_rounds = defaultdict(list)
    team_derby_rounds = defaultdict(list)

    bye_counts = Counter()

    # Count byes
    for round_no, team_id in byes:
        if team_id not in teams:
            warnings.append(
                f"Unknown bye team {team_id} in round {round_no}"
            )
        else:
            bye_counts[team_id] += 1

    for team_id, count in bye_counts.items():
        if count > 1:
            warnings.append(
                f"Team {team_id} has {count} byes"
            )

    derby_keys = {
        tuple(sorted(derby))
        for derby in derby_pairs
    }

    # Validate each match
    for match in fixtures:

        home = match.home_team_id
        away = match.away_team_id
        round_no = match.round_no

        # Unknown teams
        if home not in teams or away not in teams:
            errors.append(
                f"Round {round_no}: unknown team in {home} vs {away}"
            )
            continue

        # Self-match
        if home == away:
            errors.append(
                f"Round {round_no}: team {home} plays itself"
            )
            continue

        pair = tuple(sorted((home, away)))
        pair_counts[pair] += 1

        # Team appears twice in round
        for team in (home, away):

            if team in round_teams[round_no]:
                errors.append(
                    f"Round {round_no}: team {team} plays twice"
                )

            round_teams[round_no].add(team)

        # Home and away counts
        home_counts[home] += 1
        away_counts[away] += 1

        team_history[home].append((round_no, "H"))
        team_history[away].append((round_no, "A"))

        # Match dates
        if match.match_date is None:
            errors.append(
                f"Round {round_no}: match has no date"
            )
        else:
            round_dates[round_no].add(match.match_date)

            # Outside season dates
            if (
                    match.match_date < season_start
                    or match.match_date > season_end
            ):
                warnings.append(
                    f"Round {round_no}: match outside season dates"
                )

            # Stadium clashes
            if match.stadium_id is not None:

                key = (
                    match.stadium_id,
                    match.match_date
                )

                if stadium_dates[key]:
                    errors.append(
                        f"Stadium {match.stadium_id} hosts "
                        f"multiple matches on {match.match_date}"
                    )

                stadium_dates[key].append(match)

        # Derby information
        if pair in derby_keys:

            derby_rounds[pair].append(round_no)

            team_derby_rounds[home].append(round_no)
            team_derby_rounds[away].append(round_no)

    # Correct number of meetings
    for team_a, team_b in combinations(team_ids, 2):

        pair = tuple(sorted((team_a, team_b)))
        actual = pair_counts[pair]

        if actual != expected_meetings:
            errors.append(
                f"Pair {team_a} and {team_b} meets "
                f"{actual} times; expected {expected_meetings}"
            )

    # Home and away balance
    for team in team_ids:

        home = home_counts[team]
        away = away_counts[team]

        if abs(home - away) > 1:
            errors.append(
                f"Team {team} has unbalanced home/away matches"
            )

    # Three consecutive home or away games
    for team, history in team_history.items():

        history.sort(key=lambda item: item[0])

        previous = None
        streak = 0

        for round_no, venue in history:

            if venue == previous:
                streak += 1
            else:
                previous = venue
                streak = 1

            if streak >= 3:
                errors.append(
                    f"Team {team} has 3 consecutive "
                    f"{venue} games by round {round_no}"
                )

    # Check missing round dates
    all_rounds = {
        match.round_no for match in fixtures
    }

    for round_no in all_rounds:

        if not round_dates[round_no]:
            errors.append(
                f"Round {round_no} has no date"
            )

    # Derby spacing rules
    if derby_pairs and all_rounds:

        first_round = min(all_rounds)
        last_round = max(all_rounds)

        derby_counts_by_round = Counter()

        for pair, positions in derby_rounds.items():

            positions.sort()

            for position in positions:

                derby_counts_by_round[position] += 1

                if position in (first_round, last_round):
                    warnings.append(
                        f"Derby {pair} is in the first or last round"
                    )

            for first, second in zip(
                    positions,
                    positions[1:]
            ):
                if second - first < min_gap:
                    warnings.append(
                        f"Derby {pair} has insufficient spacing"
                    )

        # Maximum derbies in one round
        for round_no, count in derby_counts_by_round.items():

            if count > MAX_DERBIES_PER_ROUND:
                warnings.append(
                    f"Round {round_no} has more than "
                    f"{MAX_DERBIES_PER_ROUND} derbies"
                )

        # Consecutive derbies for one team
        for team, positions in team_derby_rounds.items():

            positions = sorted(set(positions))

            for first, second in zip(
                    positions,
                    positions[1:]
            ):
                if second - first == 1:
                    warnings.append(
                        f"Team {team} plays consecutive derbies"
                    )

    # Final validation result
    messages = errors + warnings

    if errors:
        return CheckResult(
            CheckStatus.INVALID,
            messages
        )

    if warnings:
        return CheckResult(
            CheckStatus.VALID_WITH_WARNINGS,
            messages
        )

    return CheckResult(
        CheckStatus.VALID,
        []
    )