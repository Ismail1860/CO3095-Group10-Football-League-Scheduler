# Technique: Symbolic execution
# Tool(s): pytest, coverage.py (path conditions solved by hand)
# Owner: Ismail Mahomed
# Function under test: build_season_report (Ismail-8)
#
# Bounded model: one match, Ash (home) against Birch, and three table rows:
# Ash, Birch and Cedar. Only Cedar can have points deducted.
# Symbols: S the match is played with a result, X Ash is expunged, F the
# season is finished, g and h the home and away goals, B both teams
# forfeited, P Cedar's points deducted, E Cedar is expunged, W the file
# cannot be written.
#
# After D4 the decisions are D5 (F), D6 and D7 (the result), D9 (Cedar's
# deduction) and D11 (W). They share no symbols, so every combination is
# feasible: 2 x 4 x 2 x 2 = 32 paths, PC3 to PC34, plus PC1 and PC2.

import itertools

import pytest

from league.constants import MatchStatus, ResultType
from league.models import Match, Result, TableRow
from league.results.IM_season_report import build_season_report

NAMES = {"T001": "Ash", "T002": "Birch", "T003": "Cedar"}


def run(tmp_path, played, ash_out, finished, goals, both, points, cedar_out,
        fails):
    """The report for the symbols' values: (provisional, no biggest win,
    no unbeaten run, Cedar listed), or "rejected" / "not written"."""
    status = MatchStatus.PLAYED if played else MatchStatus.SCHEDULED
    kind = ResultType.BOTH_FORFEIT if both else ResultType.NORMAL
    matches = [Match("M001", 1, "T001", "T002", status=status,
                     result=Result("M001", goals[0], goals[1], kind))]
    rows = [TableRow("T001", "Ash", expunged=ash_out),
            TableRow("T002", "Birch"),
            TableRow("T003", "Cedar", points_deducted=points,
                     expunged=cedar_out)]
    path = tmp_path / ("missing" if fails else "") / "report.txt"
    text, errors = build_season_report(rows, matches, NAMES, finished,
                                       str(path))
    if errors:
        assert text is None and len(errors) == 1
        return "not written" if "write" in errors[0] else "rejected"
    lines = text.splitlines()
    return (lines[1].startswith("PROVISIONAL"),
            "Biggest win: none, every match was drawn" in lines,
            "Longest unbeaten run: none" in lines, "  Cedar: 2" in lines)


# Ismail-8 AC1, AC8 | Symbolic execution PC1 and PC2
# Input: not S; then S and X | Expected: rejected
@pytest.mark.parametrize("played, ash_out", [(False, False),   # PC1
                                             (True, True)])    # PC2
def test_symbolic_pc1_pc2(tmp_path, played, ash_out):
    assert run(tmp_path, played, ash_out, True, (1, 0), False, 0, False,
               False) == "rejected"


# The solution chosen for each part of a path condition, with what it shows
SEASON = [(False, True),    # not F: provisional
          (True, False)]    # F
RESULT = [  # (g, h), B, (no biggest win, no unbeaten run)
    ((1, 1), False, (True, False)),   # not B and g = h: a draw
    ((0, 0), True, (True, True)),     # B and g = h
    ((2, 0), False, (False, False)),  # not B and g != h: a win
    ((3, 0), True, (False, True)),    # B and g != h
]
DEDUCTION = [(4, True, False),   # P <= 0 or E: Cedar not listed (P = 4, E)
             (2, False, True)]   # P > 0 and not E: Cedar listed
WRITE = [False, True]            # W


# Ismail-8 AC2-11 | Symbolic execution PC3 to PC34
# Input: S, not X, and one solution of each part of the path condition, in
# the order F, result, deduction, W (PC3 is the first combination)
# Expected: the report shows each part, or "not written" when W
@pytest.mark.parametrize("season, result, deduction, fails",
                         itertools.product(SEASON, RESULT, DEDUCTION, WRITE))
def test_symbolic_pc3_to_pc34(tmp_path, season, result, deduction, fails):
    finished, provisional = season
    goals, both, (no_win, no_run) = result
    points, cedar_out, listed = deduction
    expected = "not written" if fails else (provisional, no_win, no_run,
                                            listed)
    assert run(tmp_path, True, False, finished, goals, both, points,
               cedar_out, fails) == expected
