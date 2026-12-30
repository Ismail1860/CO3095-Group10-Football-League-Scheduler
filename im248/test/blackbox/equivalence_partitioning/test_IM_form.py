# Technique: Equivalence partitioning
# Tool(s): pytest, coverage.py
# Owner: Ismail Mahomed
# Function under test: get_form (Ismail-7)
#
# Partitions:
#   team       E1 known  E2 unknown (invalid)
#   length     E3 1 to 10  E4 below 1 (invalid)  E5 above 10 (invalid)
#   venue      E6 home  E7 away  E8 all  E9 anything else (invalid)
#   played     E10 none  E11 fewer than the length  E12 at least the length
#   result     E13 normal win, draw or loss  E14 forfeit  E15 both forfeit
#   streak     E16 the latest results run on  E17 broken by the latest result
#   points per game  E18 2.0 or more  E19 1.0 to under 2.0  E20 under 1.0

from datetime import date

import pytest

from league.constants import FormFlag, MatchStatus, ResultType
from league.models import Match, Result
from league.results.IM_form import get_form

TEAMS = ["T001", "T002", "T003"]
GOALS = {"W": (2, 0), "D": (1, 1), "L": (0, 1)}


def season(letters, venues=""):
    """T001's matches against T002, oldest first. letters are T001's
    results; venues has "h" (the default) or "a" for each match."""
    matches = []
    for n, letter in enumerate(letters, start=1):
        ours, theirs = GOALS[letter]
        if venues[n - 1:n] == "a":
            home, away, home_goals, away_goals = "T002", "T001", theirs, ours
        else:
            home, away, home_goals, away_goals = "T001", "T002", ours, theirs
        matches.append(Match("M%03d" % n, n, home, away,
                             status=MatchStatus.PLAYED,
                             result=Result("M%03d" % n, home_goals,
                                           away_goals)))
    return matches


def form(matches, length=5, venue="all", win_pts=3, draw_pts=1):
    """T001's form, checking that it was accepted."""
    summary, errors = get_form("T001", TEAMS, matches, win_pts, draw_pts,
                               length, venue)
    assert errors == []
    return summary


# Ismail-7 AC1 | Equivalence partitioning (E2)
# Input: team T009, which is not in the league | Expected: rejected
def test_unknown_team():
    summary, errors = get_form("T009", TEAMS, season("WWW"), 3, 1)
    assert summary is None
    assert len(errors) == 1 and "T009" in errors[0]


# Ismail-7 AC2 | Equivalence partitioning (E4, E5)
# Input: form length -3 and 15 | Expected: rejected
@pytest.mark.parametrize("length", [-3, 15])
def test_length_outside_range(length):
    summary, errors = get_form("T001", TEAMS, season("WWW"), 3, 1, length)
    assert summary is None
    assert len(errors) == 1 and "length" in errors[0]


# Ismail-7 AC10 | Equivalence partitioning (E9)
# Input: venue "neutral" | Expected: rejected
def test_unknown_venue():
    summary, errors = get_form("T001", TEAMS, season("WWW"), 3, 1, 5,
                               "neutral")
    assert summary is None
    assert len(errors) == 1 and "venue" in errors[0]


# Ismail-7 AC1-2, AC10 | Equivalence partitioning (E2, E4, E9)
# Input: unknown team, length 0 and venue "x" together
# Expected: rejected with all three errors
def test_every_error_reported():
    summary, errors = get_form("T009", TEAMS, [], 3, 1, 0, "x")
    assert summary is None and len(errors) == 3


# Ismail-7 AC3 | Equivalence partitioning (E10)
# Input: one scheduled match and one played match between two other teams
# Expected: no form, no results and no streaks
def test_no_matches_played():
    matches = [Match("M001", 1, "T001", "T002"),
               Match("M002", 1, "T002", "T003", status=MatchStatus.PLAYED,
                     result=Result("M002", 1, 0))]
    summary = form(matches)
    assert summary.form_flag == FormFlag.NO_FORM
    assert summary.results == []
    assert (summary.win_streak, summary.unbeaten_streak,
            summary.winless_streak) == (0, 0, 0)


# Ismail-7 AC4 | Equivalence partitioning (E11)
# Input: 3 played matches, length 5 | Expected: all 3 used and flagged
def test_fewer_matches_than_length():
    summary = form(season("WDL"))
    assert summary.results == ["W", "D", "L"]
    assert summary.short_window is True


# Ismail-7 AC4 | Equivalence partitioning (E3, E12)
# Input: 7 played matches, length 5 | Expected: the latest 5, not flagged
def test_more_matches_than_length():
    summary = form(season("LLWDWDW"))
    assert summary.results == ["W", "D", "W", "D", "W"]
    assert summary.short_window is False


# Ismail-7 AC5 | Equivalence partitioning (E13)
# Input: home win, away win, home draw, away draw, home loss, away loss
# Expected: W W D D L L, from T001's point of view
def test_normal_results():
    assert form(season("WWDDLL", "hahaha"), 6).results == [
        "W", "W", "D", "D", "L", "L"]


# Ismail-7 AC6 | Equivalence partitioning (E14, E15)
# Input: forfeit 3-0 to T001 at home, forfeit 0-3 against T001 away,
# then both teams forfeit
# Expected: W, L, L
def test_forfeits():
    matches = [
        Match("M001", 1, "T001", "T002", status=MatchStatus.PLAYED,
              result=Result("M001", 3, 0, ResultType.FORFEIT)),
        Match("M002", 2, "T002", "T001", status=MatchStatus.PLAYED,
              result=Result("M002", 3, 0, ResultType.FORFEIT)),
        Match("M003", 3, "T001", "T002", status=MatchStatus.PLAYED,
              result=Result("M003", 0, 0, ResultType.BOTH_FORFEIT)),
    ]
    assert form(matches).results == ["W", "L", "L"]


# Ismail-7 AC7-9 | Equivalence partitioning (E16, E17)
# Input: L W D W W, then W L D L
# Expected: win 2, unbeaten 4, winless 0; then win 0, unbeaten 0, winless 3
@pytest.mark.parametrize("letters, streaks", [("LWDWW", (2, 4, 0)),
                                              ("WLDL", (0, 0, 3))])
def test_streaks(letters, streaks):
    summary = form(season(letters))
    assert (summary.win_streak, summary.unbeaten_streak,
            summary.winless_streak) == streaks


# Ismail-7 AC10 | Equivalence partitioning (E6, E7, E8)
# Input: W at home, L away, D at home, W away
# Expected: home W D, away L W, all W L D W
@pytest.mark.parametrize("venue, results", [
    ("home", ["W", "D"]), ("away", ["L", "W"]), ("all", ["W", "L", "D", "W"])])
def test_venue_filter(venue, results):
    assert form(season("WLDW", "haha"), venue=venue).results == results


# Ismail-7 AC11 | Equivalence partitioning (E18, E19, E20)
# Input: W W D (7 points in 3), D D W (5 in 3), L L D (1 in 3)
# Expected: IN_FORM, NORMAL, POOR_FORM
@pytest.mark.parametrize("letters, flag", [
    ("WWD", FormFlag.IN_FORM), ("DDW", FormFlag.NORMAL),
    ("LLD", FormFlag.POOR_FORM)])
def test_form_flag(letters, flag):
    assert form(season(letters)).form_flag == flag


# Ismail-7 AC5 | Equivalence partitioning (E1, E12)
# Input: matches given newest first, and a round 3 match moved to the
# earliest date
# Expected: oldest first by date, then by round
def test_results_in_date_order():
    matches = season("WDL")
    matches[2].match_date = date(2026, 8, 1)
    matches[0].match_date = date(2026, 8, 8)
    matches[1].match_date = date(2026, 8, 15)
    assert form(list(reversed(matches))).results == ["L", "W", "D"]
