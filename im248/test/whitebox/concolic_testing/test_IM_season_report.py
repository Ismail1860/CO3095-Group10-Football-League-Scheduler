# Technique: Concolic testing
# Tool(s): pytest, coverage.py (constraints negated and solved by hand)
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
# Seed: S = False, X = False, F = False, g = h = 0, B = False, P = 0,
# E = False, W = False. Each run negates the last constraint whose other
# side is not explored yet. Inputs that the kept constraints do not
# mention go back to their seed value.

import pytest

from league.constants import MatchStatus, ResultType
from league.models import Match, Result, TableRow
from league.results.IM_season_report import build_season_report

NAMES = {"T001": "Ash", "T002": "Birch", "T003": "Cedar"}
NOT_WRITTEN = "not written"


def run(tmp_path, played, ash_out, finished, goals, both, points, fails):
    """The report for the symbols' values (Cedar is never expunged here):
    (provisional, no biggest win, no unbeaten run, Cedar listed), or
    "rejected" / "not written"."""
    status = MatchStatus.PLAYED if played else MatchStatus.SCHEDULED
    kind = ResultType.BOTH_FORFEIT if both else ResultType.NORMAL
    matches = [Match("M001", 1, "T001", "T002", status=status,
                     result=Result("M001", goals[0], goals[1], kind))]
    rows = [TableRow("T001", "Ash", expunged=ash_out),
            TableRow("T002", "Birch"),
            TableRow("T003", "Cedar", points_deducted=points)]
    path = tmp_path / ("missing" if fails else "") / "report.txt"
    text, errors = build_season_report(rows, matches, NAMES, finished,
                                       str(path))
    if errors:
        assert text is None and len(errors) == 1
        return NOT_WRITTEN if "write" in errors[0] else "rejected"
    lines = text.splitlines()
    return (lines[1].startswith("PROVISIONAL"),
            "Biggest win: none, every match was drawn" in lines,
            "Longest unbeaten run: none" in lines, "  Cedar: 1" in lines)


# Ismail-8 AC1-11 | Concolic testing runs 1 to 34
# Input: S, X, F, (g, h), B, P, W solved from the constraint negated after
# the run before
# Expected: as run() describes
@pytest.mark.parametrize("values, expected", [
    # Run 1, seed: PC1. Negate "not S" -> S
    ((False, False, False, (0, 0), False, 0, False), "rejected"),
    # Run 2: PC3, a draw. Negate "not W" -> W
    ((True, False, False, (0, 0), False, 0, False),
     (True, True, False, False)),
    # Run 3: PC4. Negate "Cedar not listed" -> P = 1, W back to the seed
    ((True, False, False, (0, 0), False, 0, True), NOT_WRITTEN),
    # Run 4: PC5. Negate "not W"
    ((True, False, False, (0, 0), False, 1, False),
     (True, True, False, True)),
    # Run 5: PC6. Negate "run > 0" -> B (margin still 0), P and W seed
    ((True, False, False, (0, 0), False, 1, True), NOT_WRITTEN),
    # Runs 6 to 9: PC7 to PC10, the same two negations again
    ((True, False, False, (0, 0), True, 0, False),
     (True, True, True, False)),
    ((True, False, False, (0, 0), True, 0, True), NOT_WRITTEN),
    ((True, False, False, (0, 0), True, 1, False),
     (True, True, True, True)),
    # Run 9. Negate "margin = 0" -> g = 1, B back to the seed
    ((True, False, False, (0, 0), True, 1, True), NOT_WRITTEN),
    # Runs 10 to 13: PC11 to PC14, a win
    ((True, False, False, (1, 0), False, 0, False),
     (True, False, False, False)),
    ((True, False, False, (1, 0), False, 0, True), NOT_WRITTEN),
    ((True, False, False, (1, 0), False, 1, False),
     (True, False, False, True)),
    # Run 13. Negate "run > 0" -> B, keeping g = 1
    ((True, False, False, (1, 0), False, 1, True), NOT_WRITTEN),
    # Runs 14 to 17: PC15 to PC18, both forfeit with 1-0 recorded
    ((True, False, False, (1, 0), True, 0, False),
     (True, False, True, False)),
    ((True, False, False, (1, 0), True, 0, True), NOT_WRITTEN),
    ((True, False, False, (1, 0), True, 1, False),
     (True, False, True, True)),
    # Run 17. Negate "not F" -> F, the rest back to the seed
    ((True, False, False, (1, 0), True, 1, True), NOT_WRITTEN),
    # Runs 18 to 33: PC19 to PC34, runs 2 to 17 again with F
    ((True, False, True, (0, 0), False, 0, False),
     (False, True, False, False)),
    ((True, False, True, (0, 0), False, 0, True), NOT_WRITTEN),
    ((True, False, True, (0, 0), False, 1, False),
     (False, True, False, True)),
    ((True, False, True, (0, 0), False, 1, True), NOT_WRITTEN),
    ((True, False, True, (0, 0), True, 0, False),
     (False, True, True, False)),
    ((True, False, True, (0, 0), True, 0, True), NOT_WRITTEN),
    ((True, False, True, (0, 0), True, 1, False),
     (False, True, True, True)),
    ((True, False, True, (0, 0), True, 1, True), NOT_WRITTEN),
    ((True, False, True, (1, 0), False, 0, False),
     (False, False, False, False)),
    ((True, False, True, (1, 0), False, 0, True), NOT_WRITTEN),
    ((True, False, True, (1, 0), False, 1, False),
     (False, False, False, True)),
    ((True, False, True, (1, 0), False, 1, True), NOT_WRITTEN),
    ((True, False, True, (1, 0), True, 0, False),
     (False, False, True, False)),
    ((True, False, True, (1, 0), True, 0, True), NOT_WRITTEN),
    ((True, False, True, (1, 0), True, 1, False),
     (False, False, True, True)),
    # Run 33. Negate "not X" -> X, the rest back to the seed
    ((True, False, True, (1, 0), True, 1, True), NOT_WRITTEN),
    # Run 34: PC2. Nothing is left to negate
    ((True, True, False, (0, 0), False, 0, False), "rejected"),
])
def test_concolic_runs_1_to_34(tmp_path, values, expected):
    assert run(tmp_path, *values) == expected
