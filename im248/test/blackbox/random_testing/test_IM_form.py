# Technique: Random testing
# Tool(s): pytest, coverage.py, random (seeded so every run is the same)
# Owner: Ismail Mahomed
# Function under test: get_form (Ismail-7)

import copy
import random

from league.constants import FormFlag, MatchStatus, ResultType
from league.models import Match, Result
from league.results.IM_form import get_form

TEAMS = ["T001", "T002", "T003", "T004"]
STATUSES = [MatchStatus.PLAYED] * 4 + [MatchStatus.SCHEDULED,
                                       MatchStatus.POSTPONED]
KINDS = [ResultType.NORMAL] * 6 + [ResultType.FORFEIT,
                                   ResultType.BOTH_FORFEIT]


def random_match(rng, n):
    """A random match between two different teams in round n."""
    home, away = rng.sample(TEAMS, 2)
    kind = rng.choice(KINDS)
    if kind == ResultType.BOTH_FORFEIT:
        goals = (0, 0)
    elif kind == ResultType.FORFEIT:
        goals = rng.choice([(3, 0), (0, 3)])
    else:
        goals = (rng.randint(0, 5), rng.randint(0, 5))
    return Match("M%03d" % n, n, home, away, status=rng.choice(STATUSES),
                 result=Result("M%03d" % n, goals[0], goals[1], kind))


def expected_letters(team_id, matches, venue):
    """T001's letters worked out a second way, oldest first."""
    letters = []
    for match in matches:
        at_home = match.home_team_id == team_id
        if match.status != MatchStatus.PLAYED or team_id not in (
                match.home_team_id, match.away_team_id):
            continue
        if venue != "all" and at_home != (venue == "home"):
            continue
        score = match.result
        goals = [score.home_goals, score.away_goals]
        ours, theirs = goals if at_home else goals[::-1]
        if score.result_type == ResultType.BOTH_FORFEIT or ours < theirs:
            letters.append("L")
        else:
            letters.append("W" if ours > theirs else "D")
    return letters


def run_length(letters, allowed):
    """Latest letters in a row that are in allowed, counted from the end."""
    text = "".join(letters)
    return len(text) - len(text.rstrip(allowed))


# Ismail-7 AC1-11 | Random testing
# Input: 1500 random seasons of 0 to 25 matches (any status and result
# type), with a random team, length (-1 to 12), venue and points
# Expected:
#   - rejected exactly when the team, length or venue is invalid
#   - otherwise the results, streaks, window flag and form flag agree with a
#     second, simpler calculation, and the matches are not changed
def test_random_seasons():
    rng = random.Random(3095)
    accepted = 0
    for _ in range(1500):
        matches = [random_match(rng, n) for n in range(1, rng.randint(0, 25))]
        team_id = rng.choice(TEAMS + ["T099"])
        length = rng.randint(-1, 12)
        venue = rng.choice(["home", "away", "all", "all", "elsewhere"])
        win_pts, draw_pts = rng.choice([(3, 1), (2, 1), (3, 0)])
        before = copy.deepcopy(matches)
        summary, errors = get_form(team_id, TEAMS, matches, win_pts, draw_pts,
                                   length, venue)
        assert matches == before
        if team_id == "T099" or not 1 <= length <= 10 or venue == "elsewhere":
            assert summary is None and errors
            continue
        accepted += 1
        assert errors == []
        letters = expected_letters(team_id, matches, venue)
        window = letters[-length:] if letters else []
        assert summary.results == window
        assert summary.short_window is (len(letters) < length)
        assert summary.win_streak == run_length(letters, "W")
        assert summary.unbeaten_streak == run_length(letters, "WD")
        assert summary.winless_streak == run_length(letters, "DL")
        assert summary.unbeaten_streak >= summary.win_streak
        if not letters:
            assert summary.form_flag == FormFlag.NO_FORM
            continue
        per_game = (window.count("W") * win_pts
                    + window.count("D") * draw_pts) / len(window)
        flag = (FormFlag.IN_FORM if per_game >= 2 else
                FormFlag.POOR_FORM if per_game < 1 else FormFlag.NORMAL)
        assert summary.form_flag == flag
    assert 300 < accepted < 1300  # both outcomes were really exercised
