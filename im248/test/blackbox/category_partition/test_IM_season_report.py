# Technique: Category partition
# Tool(s): pytest, coverage.py
# Owner: Ismail Mahomed
# Function under test: build_season_report (Ismail-8)
#
# Categories and choices:
#   Played matches  none [error] | some
#   Season          finished | not finished
#   Left out        nothing | an expunged team's match | an EXPUNGED match
#   Deductions      none | one team | only an expunged team
#   Last result     win | draw | both teams forfeit
#   Output file     writable | not writable [error]
#
# Season, left out and deductions are combined in full (18 frames). The
# last result is tested on its own (3 frames). Each error is tested once.

import itertools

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


BASE = [played(1, "T001", "T002", 2, 0), played(2, "T003", "T001", 1, 1)]
BIG = played(3, "T004", "T002", 7, 0)  # Damson's 7-0 win


# Ismail-8 AC2, AC8, AC10 | Category partition (18 frames)
# Input: season x left out x deductions; Damson's 7-0 win is the match that
# may be left out
# Expected: provisional only when not finished; the 7-0 win counts only when
# nothing is left out; deductions listed only for a team still in
@pytest.mark.parametrize("finished, left_out, deductions", itertools.product(
    [True, False], ["nothing", "team", "match"], ["none", "one", "expunged"]))
def test_frames(tmp_path, finished, left_out, deductions):
    expunged = []
    big = BIG
    if left_out == "team":
        expunged.append("T004")
    elif left_out == "match":
        big = played(3, "T004", "T002", 7, 0, status=MatchStatus.EXPUNGED)
    deducted = {"none": {}, "one": {"T002": 2},
                "expunged": {"T003": 4}}[deductions]
    if deductions == "expunged":
        expunged.append("T003")
    lines = report(tmp_path, BASE + [big], table(deducted, expunged),
                   finished)

    assert (lines[1] == "PROVISIONAL: the season is not finished.") is (
        not finished)
    expected = "Damson 7-0 Birch" if left_out == "nothing" else "Ash 2-0 Birch"
    assert line(lines, "Biggest win") == "Biggest win: " + expected
    if deductions == "one":
        assert lines[-2:] == ["Points deducted:", "  Birch: 2"]
    else:
        assert "Points deducted:" not in lines


# Ismail-8 AC5, AC7 | Category partition (last result, 3 frames)
# Input: Ash 2-0 Birch, then a last match between Ash and Birch
# Expected: the biggest win and Ash's longest unbeaten run as listed
@pytest.mark.parametrize("goals, kind, win, run", [
    ((1, 0), ResultType.NORMAL, "Ash 2-0 Birch", "Ash (2 matches)"),
    ((1, 1), ResultType.NORMAL, "Ash 2-0 Birch", "Ash (2 matches)"),
    ((0, 0), ResultType.BOTH_FORFEIT, "Ash 2-0 Birch", "Ash (1 matches)"),
])
def test_last_result_frames(tmp_path, goals, kind, win, run):
    lines = report(tmp_path, [played(1, "T001", "T002", 2, 0),
                              played(2, "T001", "T002", *goals, kind)])
    assert line(lines, "Biggest win") == "Biggest win: " + win
    assert line(lines, "Longest unbeaten") == "Longest unbeaten run: " + run


# Ismail-8 AC1, AC11 | Category partition (error frames)
# Input: only an expunged team's match; then a file that cannot be written
# Expected: rejected with that cause
def test_error_frames(tmp_path):
    text, errors = build_season_report(
        table(expunged=["T004"]), [BIG], NAMES, True,
        str(tmp_path / "report.txt"))
    assert text is None and "no matches" in errors[0].lower()
    text, errors = build_season_report(
        table(), BASE, NAMES, True, str(tmp_path / "no" / "report.txt"))
    assert text is None and "could not write" in errors[0].lower()
