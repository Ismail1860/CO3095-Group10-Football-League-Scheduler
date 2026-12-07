# Technique: Equivalence partitioning
# Tool(s): pytest, coverage.py
# Owner: Ismail Mahomed
# Function under test: compare_teams (Ismail-3)
#
# Output classes: -1 (A ranks above B), 1 (B ranks above A), 0 (play-off needed)
# Input classes, each with everything before it level:
#   E1 points differ           E6 level, position decides a place
#   E2 goal difference differs E7 level, position decides nothing
#   E3 goals scored differ     E8 one team withdrawn
#   E4 head-to-head points     E9 a team has expunged results
#   E5 head-to-head away goals E10 head-to-head not complete

from league.models import TableRow
from league.results.IM_compare_teams import compare_teams


def row(name, **changes):
    values = dict(points=30, goal_difference=10, goals_for=25)
    values.update(changes)
    return TableRow("T-" + name, name, **values)


def compare(row_a, row_b, h2h_points=(3, 3), h2h_away=(1, 1), complete=True,
            decides=False):
    return compare_teams(row_a, row_b, *h2h_points, *h2h_away, complete,
                         decides)


# Ismail-3 AC1 | Equivalence partitioning (E1)
# Input: B has 33 points to 30, but A is better on everything else
# Expected: 1, then -1 with the teams swapped
def test_points_decide_first():
    best = row("Barton", points=33, goal_difference=-5, goals_for=5)
    other = row("Ashford")
    assert compare(other, best, (6, 0), (4, 0)) == 1
    assert compare(best, other, (0, 6), (0, 4)) == -1


# Ismail-3 AC2 | Equivalence partitioning (E2)
# Input: level points, B has the better goal difference but fewer goals
# Expected: 1, then -1 with the teams swapped
def test_goal_difference_decides_second():
    best = row("Barton", goal_difference=15, goals_for=20)
    other = row("Ashford")
    assert compare(other, best, (6, 0), (4, 0)) == 1
    assert compare(best, other, (0, 6), (0, 4)) == -1


# Ismail-3 AC3 | Equivalence partitioning (E3)
# Input: level points and goal difference, B has scored more, A won both games
# Expected: 1, then -1 with the teams swapped
def test_goals_scored_decide_third():
    best, other = row("Barton", goals_for=40), row("Ashford")
    assert compare(other, best, (6, 0), (4, 0)) == 1
    assert compare(best, other, (0, 6), (0, 4)) == -1


# Ismail-3 AC4 | Equivalence partitioning (E4)
# Input: level rows, B has 4 head-to-head points to 1, A has more away goals
# Expected: 1, then -1 with the teams swapped
def test_head_to_head_points_decide_fourth():
    a, b = row("Ashford"), row("Barton")
    assert compare(a, b, (1, 4), (3, 0)) == 1
    assert compare(b, a, (4, 1), (0, 3)) == -1


# Ismail-3 AC5 | Equivalence partitioning (E5)
# Input: level rows and head-to-head points, B has 2 away goals to 0
# Expected: 1 even though A is first alphabetically and a place is at stake
def test_head_to_head_away_goals_decide_fifth():
    a, b = row("Ashford"), row("Barton")
    assert compare(a, b, h2h_away=(0, 2), decides=True) == 1
    assert compare(b, a, h2h_away=(2, 0), decides=True) == -1


# Ismail-3 AC6 | Equivalence partitioning (E6)
# Input: level on everything, position decides a place | Expected: 0, play-off
def test_play_off_when_place_at_stake():
    assert compare(row("Ashford"), row("Barton"), decides=True) == 0


# Ismail-3 AC7 | Equivalence partitioning (E7)
# Input: level on everything, position decides nothing
# Expected: Ashford before Barton, whichever way round they are passed
def test_alphabetical_when_nothing_at_stake():
    assert compare(row("Ashford"), row("Barton")) == -1
    assert compare(row("Barton"), row("Ashford")) == 1


# Ismail-3 AC7 | Equivalence partitioning (E7)
# Input: "ashford" in small letters against "Barton"
# Expected: -1, capital letters do not affect the order
def test_alphabetical_ignores_capitals():
    assert compare(row("ashford"), row("Barton")) == -1
    assert compare(row("Barton"), row("ashford")) == 1


# Ismail-3 AC8 | Equivalence partitioning (E8)
# Input: A is withdrawn but far ahead on points
# Expected: 1, then -1 with the teams swapped
def test_withdrawn_team_ranks_last():
    withdrawn, other = row("Ashford", points=90, withdrawn=True), row("Barton")
    assert compare(withdrawn, other, (6, 0)) == 1
    assert compare(other, withdrawn, (0, 6)) == -1


# Ismail-3 AC9 | Equivalence partitioning (E9)
# Input: A's row is marked expunged, with 31 points left from its other results
# Expected: -1, it is compared on what remains and not penalised again
def test_expunged_results_compare_on_remaining():
    assert compare(row("Barton", points=31, expunged=True),
                   row("Ashford")) == -1


# Ismail-3 AC10 | Equivalence partitioning (E10)
# Input: level rows, B ahead head-to-head but not all those games are played
# Expected: head-to-head skipped, so -1 (alphabetical) or 0 (play-off)
def test_incomplete_head_to_head_is_skipped():
    a, b = row("Ashford"), row("Barton")
    assert compare(a, b, (0, 3), (0, 2), complete=False) == -1
    assert compare(a, b, (0, 3), (0, 2), complete=False, decides=True) == 0
