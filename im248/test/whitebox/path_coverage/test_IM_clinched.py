# Technique: Path coverage
# Tool(s): pytest, coverage.py
# Owner: Ismail Mahomed
# Function under test: check_clinched (Ismail-9)
# Goal: cyclomatic complexity is 13 (mccabe), so at least 13 paths are
# needed. Because of the loop there is no limit to the number of full
# paths. The 15 below take every decision outcome, with the loop run 0, 1
# and 3 times. All were traced, and no two run the same lines.
#
#   D1 team unknown                 D7 maximum level with that team
#   D2 target not title/relegation     and it cannot be overtaken
#   D3 team withdrawn                D8 for each rival
#   D4 target is the title           D9 rival can reach more points, or
#   D5 relegation places negative       level and can overtake
#      or no team above the zone     D10 no points needed
#   D6 maximum below the team just   D11 target is the title
#      above the zone
#   locked: neither team has a game left and the one ahead has the
#   better goal difference

import pytest

from league.constants import ClinchStatus, ClinchTarget
from league.models import TableRow
from league.results.IM_clinched import check_clinched

CHAMPION, NOT_DECIDED = ClinchStatus.CHAMPION, ClinchStatus.NOT_DECIDED
RELEGATED, SAFE = ClinchStatus.RELEGATED, ClinchStatus.SAFE
TITLE, RELEGATION = ClinchTarget.TITLE, ClinchTarget.RELEGATION


def table(*rows):
    """Rows from (team ID, points, goal difference[, withdrawn])."""
    return [TableRow(row[0], "Team " + row[0], points=row[1],
                     goal_difference=row[2],
                     withdrawn=len(row) > 3 and row[3])
            for row in rows]


def run(team_id, rows, games_left, target, relegation=1):
    """(status, points needed), or the error text in lower case."""
    status, needed, errors = check_clinched(team_id, rows, games_left, 3,
                                            relegation, target)
    if errors:
        assert (status, needed) == (None, 0) and len(errors) == 1
        return errors[0].lower()
    return status, needed


LEAGUE = table(("A", 40, 20), ("B", 30, 5), ("C", 25, 0), ("D", 20, -9))

TITLE_ROWS = table(("A", 30, 9), ("B", 27, 4))


# Ismail-9 AC1-12 | Path coverage P1 to P15
# Input: team, table, games left, target, relegation places
# Expected: (status, points needed), or a word from the error
@pytest.mark.parametrize("team_id, rows, games_left, target, places, expected", [
    # P1  D1T
    ("X", LEAGUE, {}, TITLE, 1, "unknown"),
    # P2  D2T
    ("A", LEAGUE, {}, "cup", 1, "target"),
    # P3  D3T
    ("W", LEAGUE + table(("W", 0, 0, True)), {}, TITLE, 1, "withdrawn"),
    # P4  title, D8 never entered, D10T D11T
    ("A", table(("A", 0, 0)), {}, TITLE, 1, (CHAMPION, 0)),
    # P5  title, one rival below, D9F
    ("A", TITLE_ROWS, {}, TITLE, 1, (CHAMPION, 0)),
    # P6  title, one rival above, D9T, D10F
    ("A", TITLE_ROWS, {"B": 2}, TITLE, 1, (NOT_DECIDED, 4)),
    # P7  title, one rival level and locked, D9F
    ("A", table(("A", 30, 9), ("B", 30, 4)), {}, TITLE, 1, (CHAMPION, 0)),
    # P8  title, one rival level and not locked, D9T
    ("A", TITLE_ROWS, {"B": 1}, TITLE, 1, (NOT_DECIDED, 1)),
    # P9  relegation, D5T
    ("D", LEAGUE, {}, RELEGATION, -1, "relegation"),
    # P10 D6T
    ("D", LEAGUE, {}, RELEGATION, 1, (RELEGATED, 0)),
    # P11 D6F D7T
    ("D", table(("C", 25, 0), ("D", 25, -9)), {}, RELEGATION, 1,
     (RELEGATED, 0)),
    # P12 no relegation places: D8 never entered, D11F
    ("D", LEAGUE, {}, RELEGATION, 0, (SAFE, 0)),
    # P13 D7F (level, not locked), rival above, D10F
    ("D", table(("C", 25, 0), ("D", 22, -9)), {"D": 1}, RELEGATION, 1,
     (NOT_DECIDED, 4)),
    # P14 rival in the zone below, D11F
    ("C", LEAGUE, {}, RELEGATION, 1, (SAFE, 0)),
    # P15 title, loop three times: above, above, below
    ("B", LEAGUE, {"C": 3}, TITLE, 1, (NOT_DECIDED, 11)),
])
def test_paths(team_id, rows, games_left, target, places, expected):
    result = run(team_id, rows, games_left, target, places)
    if isinstance(expected, str):
        assert expected in result
    else:
        assert result == expected
