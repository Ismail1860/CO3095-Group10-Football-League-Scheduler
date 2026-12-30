"""Yousef-2: Balance home and away games (owner: Yousef Rwis).

Assign home and away venues while respecting team history,
ground-sharing restrictions and home/away balance.
"""

from typing import Dict, List, Optional, Tuple


def assign_home_away(
    rounds: List[List[Tuple[str, str]]],
    byes: List[Optional[str]],
    ground_share_pairs: List[Tuple[str, str]],
) -> Tuple[List[List[Tuple[str, str]]], Dict[str, int], List[str]]:
    """Yousef-2: Assign balanced home and away fixtures.

    Acceptance criteria:
    - Alternate home and away wherever possible.
    - Count consecutive identical venues as breaks.
    - Never allow three consecutive home or away games.
    - Respect ground-sharing restrictions.
    - First and last matches must not both be away.
    - First two matches must use different venues.
    - Byes do not reset venue history.
    - Report rounds and teams when assignment is impossible.
    """

    teams = set()

    for matches in rounds:
        for team_a, team_b in matches:
            teams.add(team_a)
            teams.add(team_b)

    history = {team: [] for team in teams}

    total_games = {
        team: sum(
            team in match
            for matches in rounds
            for match in matches
        )
        for team in teams
    }

    assigned_rounds = []
    explored = 0
    search_limit = 200000

    def valid_venue(team, venue, round_index):
        pattern = history[team]

        if len(pattern) == 1 and pattern[0] == venue:
            return False

        if (
            len(pattern) >= 2
            and pattern[-1] == venue
            and pattern[-2] == venue
        ):
            return False

        if (
            len(pattern) == total_games[team] - 1
            and pattern
            and pattern[0] == "A"
            and venue == "A"
        ):
            return False

        return True

    def calculate_breaks():
        return {
            team: sum(
                pattern[i] == pattern[i - 1]
                for i in range(1, len(pattern))
            )
            for team, pattern in history.items()
        }

    def search_round(round_index):
        nonlocal explored

        if explored >= search_limit:
            return False

        if round_index == len(rounds):
            # Final home/away balance check.
            for team, pattern in history.items():
                home = pattern.count("H")
                away = pattern.count("A")

                if abs(home - away) > 1:
                    return False

            return True

        matches = rounds[round_index]
        options = []

        def build_options(match_index, assigned, home_teams):
            if match_index == len(matches):
                options.append(list(assigned))
                return

            team_a, team_b = matches[match_index]

            for home, away in (
                (team_a, team_b),
                (team_b, team_a),
            ):
                if not valid_venue(home, "H", round_index):
                    continue

                if not valid_venue(away, "A", round_index):
                    continue

                conflict = any(
                    (
                        home == partner_a
                        and partner_b in home_teams
                    )
                    or (
                        home == partner_b
                        and partner_a in home_teams
                    )
                    for partner_a, partner_b
                    in ground_share_pairs
                )

                if conflict:
                    continue

                history[home].append("H")
                history[away].append("A")

                assigned.append((home, away))
                home_teams.add(home)

                build_options(
                    match_index + 1,
                    assigned,
                    home_teams,
                )

                home_teams.remove(home)
                assigned.pop()

                history[home].pop()
                history[away].pop()

        build_options(0, [], set())

        # Prefer assignments that introduce fewer breaks.
        def option_score(option):
            score = 0

            for home, away in option:
                if history[home] and history[home][-1] == "H":
                    score += 1

                if history[away] and history[away][-1] == "A":
                    score += 1

            return score

        options.sort(key=option_score)

        for option in options:
            explored += 1

            if explored >= search_limit:
                return False

            for home, away in option:
                history[home].append("H")
                history[away].append("A")

            assigned_rounds.append(option)

            if search_round(round_index + 1):
                return True

            assigned_rounds.pop()

            for home, away in option:
                history[home].pop()
                history[away].pop()

        return False

    success = search_round(0)

    if success:
        return assigned_rounds, calculate_breaks(), []

    errors = [
        "Unable to satisfy home/away rules "
        f"for rounds 1-{len(rounds)} and teams "
        f"{', '.join(sorted(teams))}"
    ]

    if explored >= search_limit:
        errors.append(
            "Search limit reached before finding a valid assignment"
        )

    return [], {}, errors