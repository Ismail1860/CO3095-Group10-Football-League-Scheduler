# Technique: Boundary value analysis
# Tool(s): pytest, coverage.py
# Owner: Ismail Mahomed
# Function under test: build_season_report (Ismail-8)
#
# Boundaries:
#   played matches     0 and 1
#   goals              a leader one goal ahead, and level (a tie)
#   win margin         0 and 1; margins one apart; equal margins with the
#                      winner's goals one apart, and level
#   total goals        totals one apart, and level
#   unbeaten run       0 and 1, and a run broken one match before the end
#   postponed          0 and 1
#   points deducted    0 and 1

import pytest

from league.constants import MatchStatus, ResultType
from league.models import Match, Result, TableRow
from league.results.IM_season_report import build_season_report

NAMES = {"T001": "Ash", "T002": "Birch", "T003": "Cedar", "T004": "Damson"}


def played(n, home, away, home_goals, away_goals, kind=ResultType.NORMAL,
           status=MatchStatus.PLAYED):
    """Match n with its result."""
    return Match("M%03d" % n, n, home, away, status=status,
                 result=Result("M%03d" % n, home_goals, away_goals, kind))


def table(deducted=None, expunged=()):
    """A row for each team, with points deducted ({team: points}) and the
    teams in expunged marked as expunged."""
    deducted = deducted or {}
    return [TableRow(team_id, name, points_deducted=deducted.get(team_id, 0),
                     expunged=team_id in expunged)
            for team_id, name in NAMES.items()]


def report(tmp_path, matches, rows=None, finished=True):
    """The report's lines, checking that it was written to the file."""
    path = tmp_path / "report.txt"
    text, errors = build_season_report(
        table() if rows is None else rows, matches, NAMES, finished,
        str(path))
    assert errors == []
    assert path.read_text(encoding="utf-8") == text
    return text.splitlines()


def line(lines, start):
    """The report line that starts with start."""
    return next(text for text in lines if text.startswith(start))


# Ismail-8 AC1 | Boundary value analysis
# Input: 0 played matches, then 1 | Expected: rejected, then a report
def test_zero_and_one_match(tmp_path):
    text, errors = build_season_report(table(), [], NAMES, True,
                                       str(tmp_path / "report.txt"))
    assert text is None and len(errors) == 1
    lines = report(tmp_path, [played(1, "T001", "T002", 1, 0)])
    assert line(lines, "Biggest win") == "Biggest win: Ash 1-0 Birch"


# Ismail-8 AC3-4 | Boundary value analysis
# Input: Ash 3-2 Birch (one goal apart), then Ash 2-2 Birch (level)
# Expected: one leader, then a tie
@pytest.mark.parametrize("goals, attack, defence", [
    ((3, 2), "Ash (3 scored)", "Ash (2 conceded)"),
    ((2, 2), "Ash, Birch (2 scored)", "Ash, Birch (2 conceded)"),
])
def test_one_goal_apart_and_level(tmp_path, goals, attack, defence):
    lines = report(tmp_path, [played(1, "T001", "T002", *goals)])
    assert line(lines, "Best attack") == "Best attack: " + attack
    assert line(lines, "Best defence") == "Best defence: " + defence


# Ismail-8 AC5 | Boundary value analysis
# Input: a 1-1 draw, then a 1-0 win (margin 0 and 1)
# Expected: no biggest win, then the 1-0 win
@pytest.mark.parametrize("goals, expected", [
    ((1, 1), "none, every match was drawn"), ((1, 0), "Ash 1-0 Birch")])
def test_margin_zero_and_one(tmp_path, goals, expected):
    lines = report(tmp_path, [played(1, "T001", "T002", *goals)])
    assert line(lines, "Biggest win") == "Biggest win: " + expected


# Ismail-8 AC5 | Boundary value analysis
# Input: a 2-0 win against a 3-0 win, a 3-1, a 2-0 and a 4-3 win
# Expected: 3-0 (margin one more); 3-1 (same margin, one more goal); both
# (level); 2-0 (margin one more, though fewer goals)
@pytest.mark.parametrize("other, expected", [
    ((3, 0), "Cedar 3-0 Damson"),
    ((3, 1), "Cedar 3-1 Damson"),
    ((2, 0), "Ash 2-0 Birch; Cedar 2-0 Damson"),
    ((4, 3), "Ash 2-0 Birch"),
])
def test_biggest_win_edges(tmp_path, other, expected):
    lines = report(tmp_path, [played(1, "T001", "T002", 2, 0),
                              played(2, "T003", "T004", *other)])
    assert line(lines, "Biggest win") == "Biggest win: " + expected


# Ismail-8 AC6 | Boundary value analysis
# Input: a 2-1 match (3 goals) against 2-2 (4 goals), then against 1-1
# Expected: the 4-goal match; then the 3-goal match alone
@pytest.mark.parametrize("other, expected", [
    ((2, 2), "Cedar 2-2 Damson"), ((1, 1), "Ash 2-1 Birch")])
def test_total_goals_one_apart(tmp_path, other, expected):
    lines = report(tmp_path, [played(1, "T001", "T002", 2, 1),
                              played(2, "T003", "T004", *other)])
    assert line(lines, "Highest-scoring") == (
        "Highest-scoring match: " + expected)


# Ismail-8 AC7 | Boundary value analysis
# Input: both teams forfeit (run 0); one draw (run 1)
# Expected: none; both teams with 1 match
@pytest.mark.parametrize("kind, goals, expected", [
    (ResultType.BOTH_FORFEIT, (0, 0), "none"),
    (ResultType.NORMAL, (0, 0), "Ash, Birch (1 matches)"),
])
def test_unbeaten_zero_and_one(tmp_path, kind, goals, expected):
    lines = report(tmp_path, [played(1, "T001", "T002", *goals, kind)])
    assert line(lines, "Longest unbeaten") == (
        "Longest unbeaten run: " + expected)


# Ismail-8 AC7 | Boundary value analysis
# Input: Ash W W L W against Birch (Birch L L W L)
# Expected: Ash's longest run is the 2 before the loss, not the 1 after
def test_run_broken_by_one_loss(tmp_path):
    matches = [played(1, "T001", "T002", 1, 0), played(2, "T002", "T001", 0, 1),
               played(3, "T001", "T002", 0, 1), played(4, "T002", "T001", 0, 1)]
    lines = report(tmp_path, matches)
    assert line(lines, "Longest unbeaten") == (
        "Longest unbeaten run: Ash (2 matches)")


# Ismail-8 AC9-10 | Boundary value analysis
# Input: 0 then 1 postponed match; 0 then 1 point deducted from Birch
# Expected: the count follows; the deductions appear only at 1 point
@pytest.mark.parametrize("count", [0, 1])
def test_postponed_and_deducted_zero_and_one(tmp_path, count):
    matches = [played(1, "T001", "T002", 1, 0)] + [
        Match("M002", 2, "T003", "T004", status=MatchStatus.POSTPONED)
    ] * count
    lines = report(tmp_path, matches, table({"T002": count}))
    assert line(lines, "Postponed") == "Postponed matches: %d" % count
    assert ("Points deducted:" in lines) is (count == 1)
    if count:
        assert lines[-1] == "  Birch: 1"
