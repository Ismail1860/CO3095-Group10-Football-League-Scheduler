# Technique: Branch coverage
# Tool(s): pytest, coverage.py (run with --branch)
# Owner: Ismail Mahomed
# Function under test: build_season_report (Ismail-8), with its helpers
# Goal: take both sides of every decision. D2, D3 and D9 join two
# conditions, so each condition is made to decide on its own.
#
#   D1 for each match                   D7 longest unbeaten run is 0
#   D2 no result or not played          D8 for each table row
#   D3 a team in the match is expunged  D9 points deducted and not expunged
#   D4 nothing played                   D10 any deductions
#   D5 season not finished              D11 the file cannot be written
#   D6 biggest margin is 0

import pytest

from league.constants import MatchStatus, ResultType
from league.models import Match, Result, TableRow
from league.results.IM_season_report import build_season_report

NAMES = {"T001": "Ash", "T002": "Birch", "T003": "Cedar"}


def played(n, home, away, home_goals, away_goals, kind=ResultType.NORMAL,
           status=MatchStatus.PLAYED):
    """Match n with its result."""
    return Match("M%03d" % n, n, home, away, status=status,
                 result=Result("M%03d" % n, home_goals, away_goals, kind))


def run(tmp_path, rows, matches, finished=True, folder=""):
    """The report's lines, or the error."""
    path = tmp_path / folder / "report.txt"
    text, errors = build_season_report(rows, matches, NAMES, finished,
                                       str(path))
    if errors:
        assert text is None and len(errors) == 1
        return errors[0]
    assert path.read_text(encoding="utf-8") == text
    return text.splitlines()


# Ismail-8 AC1, AC8 | Branch coverage
# Input: no matches (D1 never entered); no result; postponed; expunged team
# at home; expunged team away
# Expected: D2 true through each condition, D3 true through each team, D4
# true every time
@pytest.mark.parametrize("matches", [
    [],
    [Match("M001", 1, "T001", "T002", status=MatchStatus.PLAYED)],
    [played(1, "T001", "T002", 1, 0, status=MatchStatus.POSTPONED)],
    [played(1, "T003", "T001", 1, 0)],
    [played(1, "T001", "T003", 1, 0)],
])
def test_branch_d1_to_d4_true(tmp_path, matches):
    rows = [TableRow("T001", "Ash"), TableRow("T003", "Cedar", expunged=True)]
    assert "no matches" in run(tmp_path, rows, matches).lower()


# Ismail-8 AC2, AC5, AC7, AC10 | Branch coverage
# Input: finished or not; a 2-1 win, a 1-1 draw, a both-forfeit 0-0 and a
# both-forfeit with 3-0 recorded; no table rows (D8 never entered)
# Expected: D5, D6 and D7 both ways, D10 false
@pytest.mark.parametrize("finished, goals, kind, no_win, no_run", [
    (True, (2, 1), ResultType.NORMAL, False, False),
    (False, (1, 1), ResultType.NORMAL, True, False),
    (True, (0, 0), ResultType.BOTH_FORFEIT, True, True),
    (True, (3, 0), ResultType.BOTH_FORFEIT, False, True),
])
def test_branch_d5_to_d7(tmp_path, finished, goals, kind, no_win, no_run):
    lines = run(tmp_path, [], [played(1, "T001", "T002", *goals, kind)],
                finished)
    assert (lines[1].startswith("PROVISIONAL")) is (not finished)
    assert ("Biggest win: none, every match was drawn" in lines) is no_win
    assert ("Longest unbeaten run: none" in lines) is no_run
    assert "Points deducted:" not in lines


# Ismail-8 AC10 | Branch coverage
# Input: Ash with no deduction, Birch with 2, Cedar (expunged) with 4
# Expected: D9 false through each condition and true once; D10 true
def test_branch_d8_to_d10(tmp_path):
    rows = [TableRow("T001", "Ash"), TableRow("T002", "Birch",
                                              points_deducted=2),
            TableRow("T003", "Cedar", points_deducted=4, expunged=True)]
    lines = run(tmp_path, rows, [played(1, "T001", "T002", 1, 0)])
    assert lines[-2:] == ["Points deducted:", "  Birch: 2"]


# Ismail-8 AC11 | Branch coverage
# Input: a folder that does not exist | Expected: D11 true
def test_branch_d11(tmp_path):
    error = run(tmp_path, [], [played(1, "T001", "T002", 1, 0)],
                folder="missing")
    assert "could not write" in error.lower()
