# Technique: Random testing
# Tool(s): pytest, coverage.py, random (seeded so every run is the same)
# Owner: Ismail Mahomed
# Function under test: build_h2h_table (Ismail-4)

import random

from league.constants import MatchStatus, ResultType
from league.models import Match, Result
from league.results.IM_head_to_head import (
    ALPHABETICAL,
    AWAY_GOALS,
    PLAY_OFF,
    POINTS,
    build_h2h_table,
)

NAMES = {"T001": "Ashford", "T002": "Barton", "T003": "Corby",
         "T004": "Dover", "T009": "Outside"}


def game(home, away, home_goals, away_goals, status=MatchStatus.PLAYED,
         result_type=ResultType.NORMAL):
    """A match between two teams. A match that is not played has no result."""
    result = None
    if status == MatchStatus.PLAYED:
        result = Result("M-" + home + away, home_goals, away_goals, result_type)
    return Match("M-" + home + away, 1, home, away, status=status, result=result)


def h2h(team_ids, matches, decides=False, points=(3, 1, 0)):
    return build_h2h_table(team_ids, matches, *points, NAMES, decides)


STATUSES = [MatchStatus.PLAYED] * 6 + [
    MatchStatus.SCHEDULED, MatchStatus.POSTPONED, MatchStatus.ABANDONED,
    MatchStatus.CANCELLED, MatchStatus.EXPUNGED]
NOT_YET = (MatchStatus.SCHEDULED, MatchStatus.IN_PROGRESS,
           MatchStatus.POSTPONED, MatchStatus.ABANDONED)


def random_league(rng):
    """Random games between T001 to T004 and the outside team T009."""
    teams = ["T001", "T002", "T003", "T004", "T009"]
    matches = []
    for _ in range(rng.randint(0, 12)):
        home, away = rng.sample(teams, 2)
        result_type = rng.choice([ResultType.NORMAL] * 4 + [
            ResultType.FORFEIT, ResultType.BOTH_FORFEIT])
        goals = (rng.randint(0, 2), rng.randint(0, 2))
        if result_type == ResultType.BOTH_FORFEIT:
            goals = (0, 0)
        matches.append(game(home, away, *goals, rng.choice(STATUSES),
                            result_type))
    return matches


def scores(team_ids, matches):
    """Head-to-head points (3/1/0) and away goals, worked out separately."""
    points = dict.fromkeys(team_ids, 0)
    away = dict.fromkeys(team_ids, 0)
    for match in matches:
        if (match.home_team_id in team_ids and match.away_team_id in team_ids
                and match.status == MatchStatus.PLAYED):
            home_goals, away_goals = match.result.home_goals, match.result.away_goals
            away[match.away_team_id] += away_goals
            if match.result.result_type == ResultType.BOTH_FORFEIT:
                continue
            if home_goals == away_goals:
                points[match.home_team_id] += 1
                points[match.away_team_id] += 1
            elif home_goals > away_goals:
                points[match.home_team_id] += 3
            else:
                points[match.away_team_id] += 3
    return points, away


# Ismail-4 AC1-11 | Random testing
# Input: 1000 random groups of 2 to 4 teams with random games
# Expected:
#   - every team in the group appears once, with a known criterion
#   - provisional exactly when a group game is not played yet
#   - the order does not depend on the order of the teams or the games
#   - games with an outside team make no difference
#   - the team placed first has the most head-to-head points in the group
def test_random_groups():
    rng = random.Random(3095)
    seen = set()
    for _ in range(1000):
        team_ids = rng.sample(["T001", "T002", "T003", "T004"],
                              rng.randint(2, 4))
        matches = random_league(rng)
        decides = rng.random() < 0.5
        order, provisional, errors = h2h(team_ids, matches, decides)
        assert errors == []
        assert sorted(team for team, _ in order) == sorted(team_ids)
        assert {criterion for _, criterion in order} <= {
            POINTS, AWAY_GOALS, PLAY_OFF, ALPHABETICAL}
        assert provisional == any(
            m.home_team_id in team_ids and m.away_team_id in team_ids
            and m.status in NOT_YET for m in matches)
        shuffled_ids, shuffled = team_ids[:], matches[:]
        rng.shuffle(shuffled_ids)
        rng.shuffle(shuffled)
        inside = [m for m in matches if m.home_team_id in team_ids
                  and m.away_team_id in team_ids]
        assert h2h(shuffled_ids, shuffled, decides) == (order, provisional, [])
        assert h2h(team_ids, inside, decides) == (order, provisional, [])
        points, _ = scores(team_ids, matches)
        assert points[order[0][0]] == max(points.values())
        seen.update(criterion for _, criterion in order)
    assert seen == {POINTS, AWAY_GOALS, PLAY_OFF, ALPHABETICAL}


# Ismail-4 AC6, AC10 | Random testing
# Input: 1000 random pairs of teams with random games
# Expected: with two teams the order matches a direct comparison of points,
# then away goals, then the fallback
def test_random_pairs_match_direct_comparison():
    rng = random.Random(3096)
    for _ in range(1000):
        pair = rng.sample(["T001", "T002", "T003", "T004"], 2)
        matches = random_league(rng)
        decides = rng.random() < 0.5
        points, away = scores(pair, matches)
        first, second = sorted(pair, key=lambda t: (-points[t], -away[t],
                                                    NAMES[t]))
        if points[first] != points[second]:
            criterion = POINTS
        elif away[first] != away[second]:
            criterion = AWAY_GOALS
        else:
            criterion = PLAY_OFF if decides else ALPHABETICAL
        order, _, _ = h2h(pair, matches, decides)
        assert order == [(first, criterion), (second, criterion)]
