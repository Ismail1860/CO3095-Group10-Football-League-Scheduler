# Technique: Boundary value analysis
# Tool(s): pytest, coverage.py
# Owner: Ismail Mahomed
# Function under test: get_form (Ismail-7)
#
# Boundaries:
#   form length      0, 1, 2 and 9, 10, 11; the default 5
#   matches played   0, 1, and one below, equal to and one above the length
#   points per game  just under, at and just over 2.0 and 1.0 (10 matches,
#                    so one point is 0.1)
#   streaks          0 and 1, and a streak as long as every match played

import pytest

from league.constants import FormFlag, MatchStatus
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


# Ismail-7 AC2 | Boundary value analysis
# Input: length 0, 1, 2, 9, 10, 11 with 12 matches played
# Expected: 0 and 11 rejected; otherwise that many results
@pytest.mark.parametrize("length, accepted", [
    (0, False), (1, True), (2, True), (9, True), (10, True), (11, False)])
def test_length_edges(length, accepted):
    summary, errors = get_form("T001", TEAMS, season("W" * 12), 3, 1, length)
    assert (errors == []) == accepted
    if accepted:
        assert len(summary.results) == length
    else:
        assert summary is None


# Ismail-7 AC2 | Boundary value analysis
# Input: no length given, 12 matches played | Expected: 5 results
def test_default_length():
    summary, errors = get_form("T001", TEAMS, season("W" * 12), 3, 1)
    assert errors == [] and len(summary.results) == 5


# Ismail-7 AC3-4 | Boundary value analysis
# Input: length 5 with 0, 1, 4, 5 and 6 matches played
# Expected: no form at 0; flagged at 1 and 4; not flagged at 5 and 6
@pytest.mark.parametrize("played, flag, short", [
    (0, FormFlag.NO_FORM, True), (1, FormFlag.IN_FORM, True),
    (4, FormFlag.IN_FORM, True), (5, FormFlag.IN_FORM, False),
    (6, FormFlag.IN_FORM, False)])
def test_matches_around_length(played, flag, short):
    summary = form(season("W" * played))
    assert summary.form_flag == flag
    assert summary.short_window is short
    assert len(summary.results) == min(played, 5)


# Ismail-7 AC11 | Boundary value analysis
# Input: 10 matches worth 21, 20, 19, 11, 10 and 9 points
# Expected: 2.1 and 2.0 in form, 1.9 to 1.0 normal, 0.9 poor form
@pytest.mark.parametrize("letters, flag", [
    ("WWWWWWDDDL", FormFlag.IN_FORM),     # 21 points, 2.1
    ("WWWWWWDDLL", FormFlag.IN_FORM),     # 20 points, 2.0
    ("WWWWWWDLLL", FormFlag.NORMAL),      # 19 points, 1.9
    ("WWWDDLLLLL", FormFlag.NORMAL),      # 11 points, 1.1
    ("WWWDLLLLLL", FormFlag.NORMAL),      # 10 points, 1.0
    ("WWWLLLLLLL", FormFlag.POOR_FORM),   # 9 points, 0.9
])
def test_points_per_game_edges(letters, flag):
    assert form(season(letters), 10).form_flag == flag


# Ismail-7 AC7-9 | Boundary value analysis
# Input: the latest result just ends or just starts each streak
# Expected: (win, unbeaten, winless) as listed
@pytest.mark.parametrize("letters, streaks", [
    ("LW", (1, 1, 0)),      # win streak 1
    ("WL", (0, 0, 1)),      # win streak 0, winless 1
    ("LD", (0, 1, 2)),      # unbeaten 1, winless 2
    ("WWWW", (4, 4, 0)),    # every match played is in the streak
    ("LLLL", (0, 0, 4)),
])
def test_streak_edges(letters, streaks):
    summary = form(season(letters))
    assert (summary.win_streak, summary.unbeaten_streak,
            summary.winless_streak) == streaks


# Ismail-7 AC7-9 | Boundary value analysis
# Input: 12 straight wins, length 5
# Expected: the streak counts all 12, not only the 5 in the window
def test_streak_longer_than_window():
    summary = form(season("W" * 12))
    assert summary.results == ["W"] * 5
    assert summary.win_streak == 12


# Ismail-7 AC10 | Boundary value analysis
# Input: one home and one away match; home only, away only, all
# Expected: 1, 1 and 2 results
@pytest.mark.parametrize("venue, count", [("home", 1), ("away", 1),
                                          ("all", 2)])
def test_one_match_each_venue(venue, count):
    assert len(form(season("WL", "ha"), venue=venue).results) == count
