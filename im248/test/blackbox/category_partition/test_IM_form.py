# Technique: Category partition
# Tool(s): pytest, coverage.py
# Owner: Ismail Mahomed
# Function under test: get_form (Ismail-7)
#
# Categories and choices:
#   Inputs        valid | unknown team [error] | bad length [error]
#                 | bad venue [error]
#   Venue         home | away | all
#   Played        none | fewer than the length | at least the length
#   Latest result normal W | normal D | normal L | forfeit W | forfeit L
#                 | both forfeit
#
# Venue and played are combined in full (9 frames). The latest result is
# tested on its own (6 frames), with the other categories at valid, all and
# at least the length. Each error is tested once.

import itertools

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


# For each "played" choice: T001's results, alternating home and away
PLAYED = {"none": "", "fewer": "WDL", "enough": "LWWDWDL"}
VENUES = "hahahah"


# Ismail-7 AC3-4, AC10 | Category partition (venue x played, 9 frames)
# Input: length 3, results from PLAYED, filtered by venue
# Expected: the latest matches at that venue, flagged when fewer than 3, no
# form when there are none
@pytest.mark.parametrize("venue, played",
                         itertools.product(["home", "away", "all"], PLAYED))
def test_venue_and_played_frames(venue, played):
    letters = PLAYED[played]
    kept = [letter for letter, where in zip(letters, VENUES)
            if venue == "all" or where == venue[0]]
    summary = form(season(letters, VENUES), 3, venue)
    assert summary.results == kept[-3:]
    assert summary.short_window is (len(kept) < 3)
    assert (summary.form_flag == FormFlag.NO_FORM) is (kept == [])


# Ismail-7 AC5-9, AC11 | Category partition (latest result, 6 frames)
# Input: W W D, then a latest match of each kind
# Expected: its letter last, and the streaks and flag that follow
@pytest.mark.parametrize("home_goals, away_goals, kind, letter, streaks, flag", [
    (2, 1, ResultType.NORMAL, "W", (1, 4, 0), FormFlag.IN_FORM),
    (1, 1, ResultType.NORMAL, "D", (0, 4, 2), FormFlag.IN_FORM),
    (0, 2, ResultType.NORMAL, "L", (0, 0, 2), FormFlag.NORMAL),
    (3, 0, ResultType.FORFEIT, "W", (1, 4, 0), FormFlag.IN_FORM),
    (0, 3, ResultType.FORFEIT, "L", (0, 0, 2), FormFlag.NORMAL),
    (0, 0, ResultType.BOTH_FORFEIT, "L", (0, 0, 2), FormFlag.NORMAL),
])
def test_latest_result_frames(home_goals, away_goals, kind, letter, streaks,
                              flag):
    matches = season("WWD") + [
        Match("M004", 4, "T001", "T003", status=MatchStatus.PLAYED,
              result=Result("M004", home_goals, away_goals, kind))]
    summary = form(matches, 4)
    assert summary.results == ["W", "W", "D", letter]
    assert (summary.win_streak, summary.unbeaten_streak,
            summary.winless_streak) == streaks
    assert summary.form_flag == flag


# Ismail-7 AC1-2, AC10 | Category partition (error frames)
# Input: one bad input at a time | Expected: rejected with that cause
@pytest.mark.parametrize("team_id, length, venue, word", [
    ("T999", 5, "all", "unknown"), ("T001", 0, "all", "length"),
    ("T001", 5, "both", "venue")])
def test_error_frames(team_id, length, venue, word):
    summary, errors = get_form(team_id, TEAMS, season("WWW"), 3, 1, length,
                               venue)
    assert summary is None
    assert len(errors) == 1 and word in errors[0].lower()
