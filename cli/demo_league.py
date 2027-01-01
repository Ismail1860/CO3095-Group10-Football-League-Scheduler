"""A small ready-made league so the menu can be tried straight away.

This is sample data only: six teams, their grounds and a fixed double
round-robin. Rounds 1 to 7 already have scores; rounds 8 to 10 are still to
be played.
"""

from datetime import date, time, timedelta

from league.constants import LeagueFormat, MatchStatus
from league.models import League, Match, Result, Stadium, Team

TEAMS = [
    ("T001", "Ashford", "ASH"),
    ("T002", "Barton", "BAR"),
    ("T003", "Carlisle", "CAR"),
    ("T004", "Dunmore", "DUN"),
    ("T005", "Easton", "EAS"),
    ("T006", "Fairfield", "FAI"),
]

# First half of the season: (home, away) by team number. The second half
# (rounds 6 to 10) repeats these rounds with home and away swapped.
FIRST_HALF = [
    [(1, 6), (2, 5), (3, 4)],
    [(6, 4), (5, 3), (1, 2)],
    [(2, 6), (3, 1), (4, 5)],
    [(6, 5), (1, 4), (2, 3)],
    [(3, 6), (4, 2), (5, 1)],
]

# Scores for rounds 1 to 7, in the same order as the matches in each round.
SCORES = [
    [(2, 1), (0, 0), (3, 2)],
    [(1, 1), (2, 0), (1, 3)],
    [(0, 2), (1, 1), (2, 2)],
    [(4, 0), (2, 1), (1, 0)],
    [(0, 1), (3, 1), (2, 2)],
    [(1, 0), (1, 1), (0, 2)],
    [(2, 3), (3, 0), (1, 1)],
]

FIRST_ROUND = date(2026, 11, 7)
KICKOFF = time(15, 0)


def make_demo_league() -> League:
    """Build the demo league from the data above."""
    league = League(
        name="Demo League",
        team_count=len(TEAMS),
        fmt=LeagueFormat.DOUBLE,
        season_start=FIRST_ROUND,
        season_end=date(2027, 1, 31),
        win_points=3,
        draw_points=1,
        loss_points=0,
        promotion_places=1,
        relegation_places=1,
    )
    for number, (team_id, name, code) in enumerate(TEAMS, start=1):
        stadium_id = f"S{number:03d}"
        league.stadiums.append(Stadium(stadium_id, f"{name} Park", 20000, [team_id]))
        league.teams.append(Team(team_id, name, code, stadium_id))

    second_half = [[(away, home) for home, away in rnd] for rnd in FIRST_HALF]
    match_number = 0
    for round_no, pairs in enumerate(FIRST_HALF + second_half, start=1):
        for slot, (home, away) in enumerate(pairs):
            match_number += 1
            match = Match(
                match_id=f"M{match_number:03d}",
                round_no=round_no,
                home_team_id=TEAMS[home - 1][0],
                away_team_id=TEAMS[away - 1][0],
                stadium_id=f"S{home:03d}",
                match_date=FIRST_ROUND + timedelta(weeks=round_no - 1),
                kickoff=KICKOFF,
            )
            if round_no <= len(SCORES):
                home_goals, away_goals = SCORES[round_no - 1][slot]
                match.result = Result(match.match_id, home_goals, away_goals)
                match.status = MatchStatus.PLAYED
            league.matches.append(match)
    return league
