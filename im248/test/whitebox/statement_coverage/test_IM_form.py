# Technique: Statement coverage
# Tool(s): pytest, coverage.py
# Owner: Ismail Mahomed
# Function under test: get_form (Ismail-7), with its helpers match_order,
# result_letter and current_run
# Goal: run every statement at least once with as few tests as possible (5).

from league.constants import FormFlag, MatchStatus, ResultType
from league.models import Match, Result
from league.results.IM_form import get_form

TEAMS = ["T001", "T002", "T003"]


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


# Ismail-7 AC1-2, AC10 | Statement coverage
# Input: unknown team, length 0 and venue "x" | Expected: all three errors
def test_statement_errors():
    assert len(run([], "T009", 0, "x")) == 3


# Ismail-7 AC3 | Statement coverage
# Input: a scheduled match of T001 and a played match of two other teams
# Expected: no form
def test_statement_no_form():
    matches = [match(1, "T001", "T002", status=MatchStatus.SCHEDULED),
               match(2, "T002", "T003", 1, 0)]
    assert run(matches) == ([], (0, 0, 0), FormFlag.NO_FORM)


# Ismail-7 AC5-6, AC8-11 | Statement coverage
# Input: venue away; a home match (skipped), then away matches won 0-2,
# both forfeited, drawn 1-1 and lost 2-0
# Expected: W L D L, unbeaten 0, winless 3, 4 points in 4 games is NORMAL
def test_statement_away_letters():
    matches = [match(1, "T001", "T002", 1, 0),
               match(2, "T002", "T001", 0, 2),
               match(3, "T002", "T001", 0, 0, ResultType.BOTH_FORFEIT),
               match(4, "T003", "T001", 1, 1),
               match(5, "T003", "T001", 2, 0)]
    assert run(matches, venue="away") == (
        ["W", "L", "D", "L"], (0, 0, 3), FormFlag.NORMAL)


# Ismail-7 AC7, AC11 | Statement coverage
# Input: one home win | Expected: IN_FORM, win streak 1
def test_statement_in_form():
    assert run([match(1, "T001", "T002", 2, 0)]) == (
        ["W"], (1, 1, 0), FormFlag.IN_FORM)


# Ismail-7 AC11 | Statement coverage
# Input: one home loss | Expected: POOR_FORM
def test_statement_poor_form():
    assert run([match(1, "T001", "T002", 0, 2)]) == (
        ["L"], (0, 0, 1), FormFlag.POOR_FORM)
