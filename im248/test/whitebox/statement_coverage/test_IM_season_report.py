# Technique: Statement coverage
# Tool(s): pytest, coverage.py
# Owner: Ismail Mahomed
# Function under test: build_season_report (Ismail-8), with its helpers
# Goal: run every statement at least once with as few tests as possible (3).

from league.constants import MatchStatus, ResultType
from league.models import Match, Result, TableRow
from league.results.IM_season_report import build_season_report

NAMES = {"T001": "Ash", "T002": "Birch", "T003": "Cedar"}


def played(n, home, away, home_goals, away_goals, kind=ResultType.NORMAL,
           status=MatchStatus.PLAYED):
    """Match n with its result."""
    return Match("M%03d" % n, n, home, away, status=status,
                 result=Result("M%03d" % n, home_goals, away_goals, kind))


# Ismail-8 AC1, AC8 | Statement coverage
# Input: a scheduled match and a match of expunged Cedar
# Expected: both left out, so rejected
def test_statement_rejected(tmp_path):
    rows = [TableRow("T001", "Ash"), TableRow("T003", "Cedar", expunged=True)]
    matches = [played(1, "T001", "T002", 0, 0,
                      status=MatchStatus.SCHEDULED),
               played(2, "T003", "T001", 1, 0)]
    text, errors = build_season_report(rows, matches, NAMES, True,
                                       str(tmp_path / "report.txt"))
    assert text is None and len(errors) == 1


# Ismail-8 AC2-7, AC9-11 | Statement coverage
# Input: season not finished; one match both teams forfeited; Birch has 2
# points deducted
# Expected: provisional, no biggest win, no unbeaten run, Birch listed
def test_statement_provisional_report(tmp_path):
    rows = [TableRow("T001", "Ash"), TableRow("T002", "Birch",
                                              points_deducted=2)]
    path = tmp_path / "report.txt"
    text, errors = build_season_report(
        rows, [played(1, "T001", "T002", 0, 0, ResultType.BOTH_FORFEIT)],
        NAMES, False, str(path))
    assert errors == [] and path.read_text(encoding="utf-8") == text
    assert text.splitlines() == [
        "Season summary report",
        "PROVISIONAL: the season is not finished.",
        "Best attack: Ash, Birch (0 scored)",
        "Best defence: Ash, Birch (0 conceded)",
        "Biggest win: none, every match was drawn",
        "Highest-scoring match: Ash 0-0 Birch",
        "Longest unbeaten run: none",
        "Postponed matches: 0",
        "Abandoned matches: 0",
        "Points deducted:",
        "  Birch: 2",
    ]


# Ismail-8 AC5, AC7, AC11 | Statement coverage
# Input: one win; the file is in a folder that does not exist
# Expected: the biggest win and run lines are built, then writing fails
def test_statement_write_fails(tmp_path):
    path = str(tmp_path / "missing" / "report.txt")
    text, errors = build_season_report(
        [TableRow("T001", "Ash")], [played(1, "T001", "T002", 2, 1)], NAMES,
        True, path)
    assert text is None
    assert len(errors) == 1 and path in errors[0]
