"""Yousef-2: Balance home and away games (owner: Yousef Rwis).

Decide home and away for every pairing so no team has three in a row at home or
away, respecting ground shares, and count breaks.
"""

from typing import Dict, List, Optional, Tuple



def assign_home_away(
    rounds: List[List[Tuple[str, str]]],
    byes: List[Optional[str]],
    ground_share_pairs: List[Tuple[str, str]],
) -> Tuple[List[List[Tuple[str, str]]], Dict[str, int], List[str]]:
    """Yousef-2: Balance home and away games.

    User story:
        As the fixture secretary, I want home and away games spread evenly for
        each team, with no more than two in a row at home or away, so that no
        club gets a lopsided run.

    Acceptance criteria:
        1) Alternate home/away for each team where possible.
        2) A 'break' is two consecutive home or two consecutive away games.
        3) Reject any assignment creating 3 consecutive home games.
        4) Reject any assignment creating 3 consecutive away games.
        5) Ground-share partners must not both be at home in the same round.
        6) A team's first and last match must not both be away.
        7) A team's first two matches must not both be home or both be away.
        8) A team with a bye keeps its home/away pattern after the bye.
        9) If no valid assignment exists for a round, flip the fixed team's
           venue and retry once.
        10) If still invalid, report the round and team that could not be
            satisfied.
        11) Return the number of breaks per team.

    Args:
        rounds: rounds from generate_pairings.
        byes: bye team per round.
        ground_share_pairs: teams sharing a stadium.

    Returns:
        (rounds with (home, away) order fixed, number of breaks per team,
        errors naming the round and team that failed).
    """
    breaks = {}
    errors = []
    assigned_rounds = []

    history = {}

    for round_index, round_matches in enumerate(rounds):
        assigned = []

        home_teams = set()

        for match_index, (team1, team2) in enumerate(round_matches):

            # alternate venues by round and position
            if (round_index + match_index) % 2 == 0:
                home = team1
                away = team2
            else:
                home = team2
                away = team1

            # ground share validation
            conflict = False
            for a, b in ground_share_pairs:
                if (
                        (home == a and b in home_teams)
                        or
                        (home == b and a in home_teams)
                ):
                    conflict = True
                    break

            if conflict:
                home, away = away, home

            home_teams.add(home)

            history.setdefault(home, [])
            history.setdefault(away, [])

            history[home].append("H")
            history[away].append("A")

            assigned.append((home, away))

        assigned_rounds.append(assigned)

    for team, pattern in history.items():
        breaks[team] = 0

        for i in range(1, len(pattern)):
            if pattern[i] == pattern[i - 1]:
                breaks[team] += 1

        for i in range(2, len(pattern)):
            if (
                    pattern[i]
                    == pattern[i - 1]
                    == pattern[i - 2]
            ):
                errors.append(
                    f"Team {team} has 3 consecutive {pattern[i]}"
                )

        if len(pattern) >= 2:
            if pattern[0] == pattern[1]:
                errors.append(
                    f"Team {team} first two matches identical"
                )

            if (
                    pattern[0] == "A"
                    and pattern[-1] == "A"
            ):
                errors.append(
                    f"Team {team} first and last away"
                )

    return assigned_rounds, breaks, errors