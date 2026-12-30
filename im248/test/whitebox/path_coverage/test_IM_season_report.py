# Technique: Path coverage
# Tool(s): pytest, coverage.py
# Owner: Ismail Mahomed
# Function under test: build_season_report (Ismail-8)
# Goal: cyclomatic complexity is 14 (mccabe), so at least 14 paths are
# needed. Because of the loops there is no limit to the number of full
# paths. The 15 below take every decision outcome, with the match loop run
# 0, 1 and 2 times and the row loop 0, 1 and 3 times. All were traced, and
# no two run the same lines.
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
BOTH = ResultType.BOTH_FORFEIT


def played(n, home, away, home_goals, away_goals, kind=ResultType.NORMAL,
           status=MatchStatus.PLAYED):
    """Match n with its result."""
    return Match("M%03d" % n, n, home, away, status=status,
                 result=Result("M%03d" % n, home_goals, away_goals, kind))


def run(tmp_path, rows, matches, finished=True, folder=""):
    """(provisional, no biggest win, no unbeaten run, deduction lines), or
    "rejected" / "not written"."""
    path = tmp_path / folder / "report.txt"
    text, errors = build_season_report(rows, matches, NAMES, finished,
                                       str(path))
    if errors:
        assert text is None and len(errors) == 1
        return "not written" if "write" in errors[0] else "rejected"
    lines = text.splitlines()
    deductions = lines[lines.index("Points deducted:") + 1:] if (
        "Points deducted:" in lines) else []
    return (lines[1].startswith("PROVISIONAL"),
            "Biggest win: none, every match was drawn" in lines,
            "Longest unbeaten run: none" in lines, deductions)


WIN = played(1, "T001", "T002", 2, 0)
ASH = TableRow("T001", "Ash")
BIRCH_2 = TableRow("T002", "Birch", points_deducted=2)
CEDAR_OUT = TableRow("T003", "Cedar", points_deducted=4, expunged=True)


# Ismail-8 AC1-11 | Path coverage P1 to P15
# Input: table rows, matches, season finished, folder of the file
# Expected: as run() describes
@pytest.mark.parametrize("rows, matches, finished, folder, expected", [
    # P1  D1 never entered, D4T
    ([], [], True, "", "rejected"),
    # P2  D2T, D4T
    ([], [played(1, "T001", "T002", 0, 0, status=MatchStatus.SCHEDULED)],
     True, "", "rejected"),
    # P3  D2F D3T, D4T
    ([CEDAR_OUT], [played(1, "T003", "T001", 1, 0)], True, "", "rejected"),
    # P4  D4F D5F D6F D7F, D8 never entered, D10F D11F
    ([], [WIN], True, "", (False, False, False, [])),
    # P5  as P4 but D5T
    ([], [WIN], False, "", (True, False, False, [])),
    # P6  draw: D6T D7F
    ([], [played(1, "T001", "T002", 1, 1)], True, "",
     (False, True, False, [])),
    # P7  both forfeit 0-0: D6T D7T
    ([], [played(1, "T001", "T002", 0, 0, BOTH)], True, "",
     (False, True, True, [])),
    # P8  both forfeit with 3-0 recorded: D6F D7T
    ([], [played(1, "T001", "T002", 3, 0, BOTH)], True, "",
     (False, False, True, [])),
    # P9  one row, D9F (no points), D10F
    ([ASH], [WIN], True, "", (False, False, False, [])),
    # P10 one row, D9T, D10T
    ([BIRCH_2], [WIN], True, "", (False, False, False, ["  Birch: 2"])),
    # P11 one row, D9F (expunged), D10F
    ([CEDAR_OUT], [WIN], True, "", (False, False, False, [])),
    # P12 D11T
    ([], [WIN], True, "missing", "not written"),
    # P13 match loop twice: D2T, then counted
    ([], [Match("M000", 1, "T001", "T003"), WIN], True, "",
     (False, False, False, [])),
    # P14 row loop three times: D9F, D9T, D9F
    ([ASH, BIRCH_2, CEDAR_OUT], [WIN], True, "",
     (False, False, False, ["  Birch: 2"])),
    # P15 D5T D6T D7T D9T D11T together
    ([BIRCH_2], [played(1, "T001", "T002", 0, 0, BOTH)], False, "missing",
     "not written"),
])
def test_paths(tmp_path, rows, matches, finished, folder, expected):
    assert run(tmp_path, rows, matches, finished, folder) == expected
