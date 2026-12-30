# Technique: Path coverage
# Tool(s): pytest, coverage.py
# Owner: Ismail Mahomed
# Function under test: get_form (Ismail-7)
# Goal: cyclomatic complexity is 11 + 1 = 12, so at least 12 paths are
# needed. Because of the loop there is no limit to the number of full paths.
# The 15 below take every decision outcome, with the loop run 0, 1 and 2
# times. All were traced, and no two run the same lines.
#
#   D1 team unknown                   D7 T001 does not play in the match
#   D2 length below 1 or above 10     D8 match at the venue filtered out
#   D3 venue not home, away or all    D9 no letters
#   D4 any errors                     D10 2.0 or more points per game
#   D5 for each match                 D11 under 1.0 points per game
#   D6 not played or no result

import pytest

from league.constants import FormFlag, MatchStatus, ResultType
from league.models import Match, Result
from league.results.IM_form import get_form

TEAMS = ["T001", "T002", "T003"]
NO_FORM, IN_FORM, NORMAL, POOR = (FormFlag.NO_FORM, FormFlag.IN_FORM,
                                  FormFlag.NORMAL, FormFlag.POOR_FORM)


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


HOME_WIN = match(1, "T001", "T002", 2, 0)
AWAY_WIN = match(1, "T002", "T001", 0, 2)
LATER_WIN = match(2, "T001", "T003", 1, 0)


# Ismail-7 AC1-2, AC10 | Path coverage P1 to P4
# Input: bad inputs alone and all together
# Expected: that many errors
@pytest.mark.parametrize("team_id, length, venue, count", [
    ("T009", 5, "all", 1),   # P1  D1T D2F D3F D4T
    ("T001", 12, "all", 1),  # P2  D1F D2T D3F D4T
    ("T001", 5, "x", 1),     # P3  D1F D2F D3T D4T
    ("T009", 0, "x", 3),     # P4  D1T D2T D3T D4T
])
def test_error_paths(team_id, length, venue, count):
    assert len(run([HOME_WIN], team_id, length, venue)) == count


# Ismail-7 AC1-11 | Path coverage P5 to P15
# Input: the matches and venue listed
# Expected: (results, (win, unbeaten, winless), flag)
@pytest.mark.parametrize("matches, venue, expected", [
    # P5  D5 never entered, D9T
    ([], "all", ([], (0, 0, 0), NO_FORM)),
    # P6  D6T, D9T
    ([match(1, "T001", "T002", status=MatchStatus.SCHEDULED)], "all",
     ([], (0, 0, 0), NO_FORM)),
    # P7  D6F D7T, D9T
    ([match(1, "T002", "T003", 1, 0)], "all", ([], (0, 0, 0), NO_FORM)),
    # P8  home match, D8T (venue away), D9T
    ([HOME_WIN], "away", ([], (0, 0, 0), NO_FORM)),
    # P9  away match, D8T (venue home), D9T
    ([AWAY_WIN], "home", ([], (0, 0, 0), NO_FORM)),
    # P10 home win, D8F, D9F D10T
    ([HOME_WIN], "home", (["W"], (1, 1, 0), IN_FORM)),
    # P11 home draw, D10F D11F
    ([match(1, "T001", "T002", 1, 1)], "all", (["D"], (0, 1, 1), NORMAL)),
    # P12 home loss, D10F D11T
    ([match(1, "T001", "T002", 0, 1)], "all", (["L"], (0, 0, 1), POOR)),
    # P13 away win, venue away, D10T
    ([AWAY_WIN], "away", (["W"], (1, 1, 0), IN_FORM)),
    # P14 both forfeit at home, D11T
    ([match(1, "T001", "T002", 0, 0, ResultType.BOTH_FORFEIT)], "all",
     (["L"], (0, 0, 1), POOR)),
    # P15 loop twice: D6T then a home win
    ([match(1, "T001", "T002", status=MatchStatus.POSTPONED), LATER_WIN],
     "all", (["W"], (1, 1, 0), IN_FORM)),
])
def test_paths(matches, venue, expected):
    assert run(matches, venue=venue) == expected
