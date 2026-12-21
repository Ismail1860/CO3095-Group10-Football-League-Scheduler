# Technique: Equivalence partitioning
# Tool(s): pytest, coverage.py
# Owner: Ismail Mahomed
# Function under test: build_season_report (Ismail-8)
#
# Partitions:
#   played matches   E1 none (invalid)  E2 at least one
#   season           E3 finished  E4 not finished
#   best attack      E5 one team  E6 a tie
#   best defence     E7 one team  E8 a tie
#   biggest win      E9 one match  E10 same margin, more goals
#                    E11 every match drawn
#   highest scoring  E12 one match  E13 a tie
#   unbeaten run     E14 longer than 0  E15 none
#   expunged         E16 an expunged team's matches  E17 an expunged match
#   other matches    E18 none postponed or abandoned  E19 some
#   deductions       E20 none  E21 some  E22 of an expunged team
#   output file      E23 written  E24 cannot be written (invalid)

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


SEASON = [played(1, "T001", "T002", 3, 0), played(2, "T003", "T004", 1, 1),
          played(3, "T002", "T003", 2, 2), played(4, "T004", "T001", 0, 1)]


# Ismail-8 AC1 | Equivalence partitioning (E1)
# Input: one scheduled and one postponed match | Expected: rejected, no file
def test_no_matches_played(tmp_path):
    matches = [Match("M001", 1, "T001", "T002"),
               Match("M002", 1, "T003", "T004",
                     status=MatchStatus.POSTPONED)]
    path = tmp_path / "report.txt"
    text, errors = build_season_report(table(), matches, NAMES, True,
                                       str(path))
    assert text is None and len(errors) == 1
    assert not path.exists()


# Ismail-8 AC3-7, AC9, AC11 | Equivalence partitioning (E2, E3, E5, E7,
# E9, E12, E14, E18, E20, E23)
# Input: 4 played matches, season finished, no deductions
# Expected: the whole report, line by line
def test_full_report(tmp_path):
    assert report(tmp_path, SEASON) == [
        "Season summary report",
        "Best attack: Ash (4 scored)",
        "Best defence: Ash (0 conceded)",
        "Biggest win: Ash 3-0 Birch",
        "Highest-scoring match: Birch 2-2 Cedar",
        "Longest unbeaten run: Ash, Cedar (2 matches)",
        "Postponed matches: 0",
        "Abandoned matches: 0",
    ]


# Ismail-8 AC2 | Equivalence partitioning (E4)
# Input: the same matches, season not finished
# Expected: marked provisional straight after the title
def test_provisional(tmp_path):
    lines = report(tmp_path, SEASON, finished=False)
    assert lines[1] == "PROVISIONAL: the season is not finished."
    assert len(lines) == 9


# Ismail-8 AC3-4 | Equivalence partitioning (E6, E8)
# Input: Ash 2-1 Birch and Cedar 2-1 Damson
# Expected: Ash and Cedar share best attack and best defence
def test_ties_listed_together(tmp_path):
    lines = report(tmp_path, [played(1, "T001", "T002", 2, 1),
                              played(2, "T003", "T004", 2, 1)])
    assert line(lines, "Best attack") == "Best attack: Ash, Cedar (2 scored)"
    assert line(lines, "Best defence") == (
        "Best defence: Ash, Cedar (1 conceded)")


# Ismail-8 AC5 | Equivalence partitioning (E10)
# Input: Ash 2-0 Birch, Cedar 4-2 Damson, Birch 1-0 Damson
# Expected: both 2-goal wins have the same margin, so the one with more
# goals scored is the biggest
def test_biggest_win_margin_then_goals(tmp_path):
    lines = report(tmp_path, [played(1, "T001", "T002", 2, 0),
                              played(2, "T003", "T004", 4, 2),
                              played(3, "T002", "T004", 1, 0)])
    assert line(lines, "Biggest win") == "Biggest win: Cedar 4-2 Damson"


# Ismail-8 AC5 | Equivalence partitioning (E11)
# Input: two draws | Expected: no biggest win
def test_every_match_drawn(tmp_path):
    lines = report(tmp_path, [played(1, "T001", "T002", 1, 1),
                              played(2, "T003", "T004", 0, 0)])
    assert line(lines, "Biggest win") == (
        "Biggest win: none, every match was drawn")


# Ismail-8 AC6 | Equivalence partitioning (E13)
# Input: Ash 3-1 Birch and Cedar 2-2 Damson, 4 goals each
# Expected: both listed, oldest first
def test_highest_scoring_tie(tmp_path):
    lines = report(tmp_path, [played(1, "T001", "T002", 3, 1),
                              played(2, "T003", "T004", 2, 2)])
    assert line(lines, "Highest-scoring") == (
        "Highest-scoring match: Ash 3-1 Birch; Cedar 2-2 Damson")


# Ismail-8 AC7 | Equivalence partitioning (E15)
# Input: one match that both teams forfeited | Expected: no unbeaten run
def test_no_unbeaten_run(tmp_path):
    lines = report(tmp_path, [played(1, "T001", "T002", 0, 0,
                                     ResultType.BOTH_FORFEIT)])
    assert line(lines, "Longest unbeaten") == "Longest unbeaten run: none"


# Ismail-8 AC8 | Equivalence partitioning (E16)
# Input: Damson is expunged and won 9-0 against Ash
# Expected: that match counts nowhere in the report
def test_expunged_team_left_out(tmp_path):
    lines = report(tmp_path, SEASON + [played(5, "T004", "T001", 9, 0)],
                   table(expunged=["T004"]))
    assert line(lines, "Best attack") == "Best attack: Ash (3 scored)"
    assert line(lines, "Biggest win") == "Biggest win: Ash 3-0 Birch"
    assert "Damson" not in line(lines, "Longest unbeaten")


# Ismail-8 AC8 | Equivalence partitioning (E17)
# Input: a match with status EXPUNGED that ended 9-0 | Expected: left out
def test_expunged_match_left_out(tmp_path):
    lines = report(tmp_path, SEASON + [
        played(5, "T004", "T001", 9, 0, status=MatchStatus.EXPUNGED)])
    assert line(lines, "Biggest win") == "Biggest win: Ash 3-0 Birch"


# Ismail-8 AC9 | Equivalence partitioning (E19)
# Input: 2 postponed and 1 abandoned match as well
# Expected: postponed 2, abandoned 1
def test_postponed_and_abandoned(tmp_path):
    others = [Match("M%03d" % n, 5, "T001", "T003", status=status)
              for n, status in [(5, MatchStatus.POSTPONED),
                                (6, MatchStatus.POSTPONED),
                                (7, MatchStatus.ABANDONED)]]
    lines = report(tmp_path, SEASON + others)
    assert line(lines, "Postponed") == "Postponed matches: 2"
    assert line(lines, "Abandoned") == "Abandoned matches: 1"


# Ismail-8 AC10 | Equivalence partitioning (E21, E22)
# Input: Birch has 3 points deducted; Damson, expunged, has 5
# Expected: only Birch listed, at the end
def test_points_deducted(tmp_path):
    lines = report(tmp_path, SEASON,
                   table({"T002": 3, "T004": 5}, expunged=["T004"]))
    assert lines[-2:] == ["Points deducted:", "  Birch: 3"]


# Ismail-8 AC11 | Equivalence partitioning (E24)
# Input: a file in a folder that does not exist
# Expected: rejected with an error that names the file
def test_cannot_write(tmp_path):
    path = str(tmp_path / "missing" / "report.txt")
    text, errors = build_season_report(table(), SEASON, NAMES, True, path)
    assert text is None
    assert len(errors) == 1 and path in errors[0]
