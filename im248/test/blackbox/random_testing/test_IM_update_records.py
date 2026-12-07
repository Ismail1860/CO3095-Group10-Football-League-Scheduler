# Technique: Random testing
# Tool(s): pytest, coverage.py, random (seeded so every run is the same)
# Owner: Ismail Mahomed
# Functions under test: update_team_records and its helper rebuild_table (Ismail-2)

import copy
import random

from league.constants import MatchStatus, ResultType
from league.models import Match, PointsDeduction, Result, TableRow, Team
from league.results.IM_update_records import rebuild_table, update_team_records


def random_result(rng, match_id="M001"):
    kind = rng.choice(["normal", "normal", "normal", "forfeit", "both"])
    if kind == "forfeit":
        goals = rng.choice([(3, 0), (0, 3)])
        return Result(match_id, *goals, ResultType.FORFEIT)
    if kind == "both":
        return Result(match_id, 0, 0, ResultType.BOTH_FORFEIT)
    return Result(match_id, rng.randint(0, 6), rng.randint(0, 6))


def check_row(row):
    """Facts that must hold for any row built only from results."""
    assert row.played == row.won + row.drawn + row.lost
    assert row.won == row.home_won + row.away_won
    assert row.drawn == row.home_drawn + row.away_drawn
    assert row.lost == row.home_lost + row.away_lost
    assert row.goal_difference == row.goals_for - row.goals_against


# Ismail-2 AC2-6, AC9-10 | Random testing
# Input: 50 random seasons of 40 results between 6 teams, points 3/1/0
# Expected: every row adds up, wins are worth 3 points and draws 1, goals
# scored in the league equal goals conceded
def test_random_seasons_add_up():
    rng = random.Random(3095)
    for _ in range(50):
        rows = [TableRow("T%03d" % n, "Team %d" % n) for n in range(6)]
        for _ in range(40):
            home, away = rng.sample(rows, 2)
            assert update_team_records(home, away, random_result(rng),
                                       3, 1, 0) == []
        for row in rows:
            check_row(row)
            assert row.points == 3 * row.won + row.drawn
        assert sum(row.played for row in rows) == 80
        assert sum(row.goals_for for row in rows) == sum(
            row.goals_against for row in rows)


# Ismail-2 AC8 | Random testing
# Input: 500 random wrong results, each overridden by a random right result
# Expected: the same rows as if only the right result had been entered
def test_random_override_equals_entering_once():
    rng = random.Random(3096)
    for _ in range(500):
        home = TableRow("T001", "Ashford", played=4, won=2, drawn=1, lost=1,
                        points=9)
        away = TableRow("T002", "Barton", played=4, won=1, lost=3, points=6)
        home_once, away_once = copy.deepcopy(home), copy.deepcopy(away)
        wrong, right = random_result(rng), random_result(rng)
        update_team_records(home, away, wrong, 4, 2, 1)
        update_team_records(home, away, right, 4, 2, 1, wrong)
        update_team_records(home_once, away_once, right, 4, 2, 1)
        assert home == home_once
        assert away == away_once


# Ismail-2 rebuild_table | Random testing
# Input: 50 random leagues of 8 teams, 30 matches and 3 active deductions
# Expected: rows add up, deductions are taken off, the order of the matches
# does not matter and the inputs are not changed
def test_random_rebuilds():
    rng = random.Random(3097)
    for _ in range(50):
        teams = [Team("T%03d" % n, "Team %d" % n, "AAA") for n in range(8)]
        matches = []
        for number in range(30):
            home, away = rng.sample(teams, 2)
            match_id = "M%03d" % number
            matches.append(Match(
                match_id, 1, home.team_id, away.team_id,
                status=rng.choice([MatchStatus.PLAYED, MatchStatus.EXPUNGED]),
                result=random_result(rng, match_id)))
        deductions = [PointsDeduction("D%03d" % n, rng.choice(teams).team_id,
                                      rng.randint(1, 30), "Late accounts")
                      for n in range(3)]
        before = copy.deepcopy((teams, matches, deductions))
        table = rebuild_table(teams, matches, deductions, 3, 1, 0)
        for row in table:
            check_row(row)
            assert row.points == 3 * row.won + row.drawn - row.points_deducted
        assert sum(row.points_deducted for row in table) == sum(
            deduction.points for deduction in deductions)
        assert sum(row.played for row in table) == 2 * sum(
            match.status == MatchStatus.PLAYED for match in matches)
        assert (teams, matches, deductions) == before
        rng.shuffle(matches)
        assert rebuild_table(teams, matches, deductions, 3, 1, 0) == table
