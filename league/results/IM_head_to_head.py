"""Ismail-4: Head-to-head mini-table for tied teams (owner: Ismail Mahomed).

Build a head-to-head mini-table for two or more tied teams and order them,
saying which criterion decided each place.
"""

from typing import Dict, List, Tuple

from league.constants import MatchStatus, ResultType
from league.models import Match

# Criteria that can decide a place (AC10)
POINTS = "head-to-head points"
AWAY_GOALS = "head-to-head away goals"
PLAY_OFF = "play-off"
ALPHABETICAL = "alphabetical"

# Matches that will still be played, so the mini-table can change (AC4)
NOT_PLAYED_YET = (MatchStatus.SCHEDULED, MatchStatus.IN_PROGRESS,
                  MatchStatus.POSTPONED, MatchStatus.ABANDONED)


def build_h2h_table(
    team_ids: List[str],
    matches: List[Match],
    win_pts: int,
    draw_pts: int,
    loss_pts: int,
    team_names: Dict[str, str],
    decides_place: bool,
) -> Tuple[List[Tuple[str, str]], bool, List[str]]:
    """Ismail-4: Head-to-head mini-table for tied teams.

    User story:
        As a supporter, I want a mini-table of the games between teams that are
        still level, so that ties between three or more teams are broken
        fairly.

    Acceptance criteria:
        1) Reject fewer than 2 teams.
        2) Only include matches where both teams are in the tied group.
        3) Ignore unplayed, postponed and abandoned-without-result matches.
        4) If any match in the group is unplayed, mark the mini-table as
           provisional.
        5) Score each match with league points (win/draw/loss).
        6) Count away goals separately.
        7) If one team is separated, remove it and re-apply to the remaining
           tied teams.
        8) If no team separates, fall back to play-off flag or alphabetical (as
           Ismail-3).
        9) A 2-team tie uses the same logic (no special case).
        10) Return the ordered group and the criterion that decided each place.
        11) A forfeited match counts with its awarded score.

    Args:
        team_ids: the tied teams.
        matches: all matches.
        win_pts: points for a win.
        draw_pts: points for a draw.
        loss_pts: points for a loss (AC5).
        team_names: team ID -> name (AC8 alphabetical fallback).
        decides_place: the position decides title, promotion or relegation
            (AC8).

    Returns:
        (ordered (team_id, deciding criterion) pairs, provisional flag,
        errors). The ordering looks only at head-to-head games, so it is
        meant for teams already level on points, goal difference and goals.
    """
    group = list(dict.fromkeys(team_ids))  # each team once, order kept
    if len(group) < 2:  # AC1
        return [], False, ["At least 2 teams are needed for a head-to-head."]

    provisional = False
    counted = []
    for match in matches:
        if match.home_team_id not in group or match.away_team_id not in group:
            continue  # AC2
        if match.status == MatchStatus.PLAYED and match.result is not None:
            counted.append(match)  # AC3, AC11: forfeits hold the awarded score
        elif match.status in NOT_PLAYED_YET:  # AC4
            provisional = True

    # Groups still to be ordered, best first, each with the criterion that
    # split it from the teams around it. AC9: two teams go the same way.
    order = []
    pending = [(group, "")]
    while pending:
        tied, criterion = pending.pop(0)
        if len(tied) == 1:
            order.append((tied[0], criterion))
            continue

        # AC5-7: a mini-table of the games between the teams still tied
        points = dict.fromkeys(tied, 0)
        away_goals = dict.fromkeys(tied, 0)
        for match in counted:
            home, away = match.home_team_id, match.away_team_id
            if home not in tied or away not in tied:
                continue
            result = match.result
            away_goals[away] += result.away_goals  # AC6
            if result.result_type == ResultType.BOTH_FORFEIT:
                continue  # no points for either side, as in Ismail-2
            if result.home_goals > result.away_goals:  # AC5
                points[home] += win_pts
                points[away] += loss_pts
            elif result.home_goals < result.away_goals:
                points[home] += loss_pts
                points[away] += win_pts
            else:
                points[home] += draw_pts
                points[away] += draw_pts

        # Split the tied teams into runs that are level on both criteria
        ranked = sorted(tied, key=lambda t: (-points[t], -away_goals[t]))
        runs = [[ranked[0]]]
        for team in ranked[1:]:
            previous = runs[-1][0]
            if (points[team], away_goals[team]) == (
                    points[previous], away_goals[previous]):
                runs[-1].append(team)
            else:
                runs.append([team])

        if len(runs) == 1:  # AC8: nobody separates
            fallback = ALPHABETICAL
            if decides_place:
                fallback = PLAY_OFF
            for team in sorted(tied,
                               key=lambda t: team_names.get(t, t).lower()):
                order.append((team, fallback))
            continue

        # AC7: place each run; runs of 2 or more are re-applied on their own
        split = []
        for run in runs:
            level_on_points = [t for t in tied if points[t] == points[run[0]]]
            if len(level_on_points) == len(run):
                split.append((run, POINTS))
            else:
                split.append((run, AWAY_GOALS))
        pending[0:0] = split
    return order, provisional, []
