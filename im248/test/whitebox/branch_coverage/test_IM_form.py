# Technique: Branch coverage
# Tool(s): pytest, coverage.py (run with --branch)
# Owner: Ismail Mahomed
# Function under test: get_form (Ismail-7), with its helpers
# Goal: take both sides of every decision. D2, D6 and D7 join two
# conditions, so each condition is made true on its own.
#
#   D1 team unknown                   D7 T001 does not play in the match
#   D2 length below 1 or above 10     D8 match at the venue filtered out
#   D3 venue not home, away or all    D9 no letters
#   D4 any errors                     D10 2.0 or more points per game
#   D5 for each match                 D11 under 1.0 points per game
#   D6 not played or no result
#
#   result_letter: R1 both forfeit, R2 away team, R3 more goals, R4 fewer
#   current_run:   C1 for each letter, C2 letter ends the run

import pytest

from league.constants import FormFlag, MatchStatus, ResultType
from league.models import Match, Result
from league.results.IM_form import get_form

TEAMS = ["T001", "T002", "T003"]
NO_FORM, IN_FORM, NORMAL, POOR = (FormFlag.NO_FORM, FormFlag.IN_FORM,
                                  FormFlag.NORMAL, FormFlag.POOR_FORM)


def match(n, home, away, home_goals=0, away_goals=0,
          kind=ResultType.NORMAL, status=MatchStatus.PLAYED):
    """Match n between two teams, with its result."""
    return Match("M%03d" % n, n, home, away, status=status,
                 result=Result("M%03d" % n, home_goals, away_goals, kind))


def run(matches, team_id="T001", length=5, venue="all"):
    """T001's (results, (win, unbeaten, winless), flag), or the errors."""
    summary, errors = get_form(team_id, TEAMS, matches, 3, 1, length, venue)
    if errors:
        assert summary is None
        return errors
    return (summary.results, (summary.win_streak, summary.unbeaten_streak,
                              summary.winless_streak), summary.form_flag)


# Ismail-7 AC1-2, AC10 | Branch coverage
# Input: one bad input at a time, length 0 and 11 for D2
# Expected: D1, D2 (each condition), D3 and D4 true, one error
@pytest.mark.parametrize("team_id, length, venue, word", [
    ("T009", 5, "all", "unknown"), ("T001", 0, "all", "length"),
    ("T001", 11, "all", "length"), ("T001", 5, "x", "venue")])
def test_branch_d1_to_d4(team_id, length, venue, word):
    errors = run([], team_id, length, venue)
    assert len(errors) == 1 and word in errors[0].lower()


# Ismail-7 AC3, AC5 | Branch coverage
# Input: no matches (D5 never entered); a postponed match; a played match
# with no result; a match of two other teams
# Expected: D6 true through each condition, D7 true, D9 true each time
@pytest.mark.parametrize("matches", [
    [],
    [match(1, "T001", "T002", status=MatchStatus.POSTPONED)],
    [Match("M001", 1, "T001", "T002", status=MatchStatus.PLAYED)],
    [match(1, "T002", "T003", 1, 0)],
])
def test_branch_d5_to_d7_d9(matches):
    assert run(matches) == ([], (0, 0, 0), NO_FORM)


# Ismail-7 AC10 | Branch coverage
# Input: a home win with venue away, then an away win with venue home
# Expected: D8 true both ways, so no form
@pytest.mark.parametrize("home, away, venue", [("T001", "T002", "away"),
                                               ("T002", "T001", "home")])
def test_branch_d8_true(home, away, venue):
    goals = (1, 0) if home == "T001" else (0, 1)
    assert run([match(1, home, away, *goals)], venue=venue)[2] == NO_FORM


# Ismail-7 AC5-6, AC10-11 | Branch coverage
# Input: one match, T001 at home (R2 false) or away (R2 true), every kind
# of result
# Expected: R1, R3 and R4 both ways; D10 true; D11 both ways
@pytest.mark.parametrize("home, away, goals, kind, letter, flag", [
    ("T001", "T002", (2, 0), ResultType.NORMAL, "W", IN_FORM),
    ("T001", "T002", (0, 2), ResultType.NORMAL, "L", POOR),
    ("T001", "T002", (1, 1), ResultType.NORMAL, "D", NORMAL),
    ("T002", "T001", (0, 3), ResultType.FORFEIT, "W", IN_FORM),
    ("T002", "T001", (0, 0), ResultType.BOTH_FORFEIT, "L", POOR),
])
def test_branch_letters_and_flags(home, away, goals, kind, letter, flag):
    results, _, form_flag = run([match(1, home, away, *goals, kind)],
                                venue="all")
    assert (results, form_flag) == ([letter], flag)


# Ismail-7 AC7-9 | Branch coverage
# Input: L then W, so each run is cut short by an earlier letter
# Expected: C1 runs more than once; C2 true for "W" and "DL", false for "WD"
def test_branch_c1_c2():
    matches = [match(1, "T001", "T002", 0, 1), match(2, "T001", "T002", 1, 0)]
    assert run(matches)[1] == (1, 1, 0)
