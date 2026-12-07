"""Yousef-1: Generate round-robin pairings (owner: Yousef Rwis).

Pair every active team against every other team for the first half of the
season using the circle method, recording byes.
"""

from typing import List, Optional, Tuple



def generate_pairings(
    team_ids: List[str],
    withdrawn_ids: List[str],
    fmt: str,
) -> Tuple[List[List[Tuple[str, str]]], List[Optional[str]], int, List[str]]:
    """Yousef-1: Generate round-robin pairings.

    User story:
        As the fixture secretary, I want the system to pair every team against
        every other team (with a bye if the number is odd), so that the season
        has a complete set of matches.

    Acceptance criteria:
        1) Reject fewer than 2 teams.
        2) Reject duplicate teams in the input.
        3) Ignore withdrawn teams.
        4) If the team count is odd, add a BYE placeholder.
        5) Use the circle method: fix one team, rotate the others each round.
        6) Skip any pairing involving BYE when building matches (record the bye
           instead).
        7) Single format → n-1 rounds.
        8) Double format → 2(n-1) rounds (second half produced by Yousef-3).
        9) Reject an unknown format value.

    Args:
        team_ids: team IDs; the first one is the fixed team of the circle
            method.
        withdrawn_ids: IDs of withdrawn teams to ignore (AC3).
        fmt: a LeagueFormat value.

    Returns:
        (first-half rounds of (team, team) pairs, the bye team per round or
        None, total rounds for the format, errors).
    """
    errors = []

    # Validate format
    if fmt not in ["single", "double"]:
        errors.append("Unknown format")
        return [], [], 0, errors

    # Ignore withdrawn teams
    teams = [t for t in team_ids if t not in withdrawn_ids]

    # Check duplicates
    if len(teams) != len(set(teams)):
        errors.append("Duplicate team IDs")
        return [], [], 0, errors

    # Minimum teams
    if len(teams) < 2:
        errors.append("At least two active teams required")
        return [], [], 0, errors

    working = teams.copy()

    # Add BYE if odd
    if len(working) % 2 == 1:
        working.append("BYE")

    n = len(working)
    rounds = []
    byes = []

    current = working.copy()

    for _ in range(n - 1):
        round_matches = []
        bye_team = None

        for i in range(n // 2):
            home = current[i]
            away = current[n - 1 - i]

            if home == "BYE":
                bye_team = away
            elif away == "BYE":
                bye_team = home
            else:
                round_matches.append((home, away))

        rounds.append(round_matches)
        byes.append(bye_team)

        # Circle method rotation
        current = (
            [current[0]]
            + [current[-1]]
            + current[1:-1]
        )

    total_rounds = (n - 1)

    if fmt == "double":
        total_rounds = 2 * (n - 1)

    return rounds, byes, total_rounds, errors
