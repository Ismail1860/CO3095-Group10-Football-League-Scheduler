# Technique: Random testing
# Tool(s): pytest, coverage.py, random (seeded so every run is the same)
# Owner: Ismail Mahomed
# Function under test: build_season_report (Ismail-8)

import copy
import random

from league.constants import MatchStatus, ResultType
from league.models import Match, Result, TableRow
from league.results.IM_season_report import build_season_report

NAMES = {"T001": "Ash", "T002": "Birch", "T003": "Cedar", "T004": "Damson",
         "T005": "Elm"}
STATUSES = [MatchStatus.PLAYED] * 5 + [
    MatchStatus.SCHEDULED, MatchStatus.POSTPONED, MatchStatus.ABANDONED,
    MatchStatus.EXPUNGED]
KINDS = [ResultType.NORMAL] * 8 + [ResultType.FORFEIT,
                                   ResultType.BOTH_FORFEIT]


def random_match(rng, n):
    """A random match in round n between two different teams."""
    home, away = rng.sample(sorted(NAMES), 2)
    kind = rng.choice(KINDS)
    if kind == ResultType.NORMAL:
        goals = (rng.randint(0, 6), rng.randint(0, 6))
    elif kind == ResultType.FORFEIT:
        goals = rng.choice([(3, 0), (0, 3)])
    else:
        goals = (0, 0)
    return Match("M%03d" % n, n, home, away, status=rng.choice(STATUSES),
                 result=Result("M%03d" % n, goals[0], goals[1], kind))


def expected_lines(rows, matches, finished):
    """The report worked out a second way, or None when it is rejected."""
    out = {row.team_id for row in rows if row.expunged}
    counted = [m for m in matches if m.status == MatchStatus.PLAYED
               and m.home_team_id not in out and m.away_team_id not in out]
    if not counted:
        return None
    scored, conceded, letters = {}, {}, {}
    for m in counted:
        r = m.result
        for team_id, ours, theirs in ((m.home_team_id, r.home_goals,
                                       r.away_goals),
                                      (m.away_team_id, r.away_goals,
                                       r.home_goals)):
            scored[team_id] = scored.get(team_id, 0) + ours
            conceded[team_id] = conceded.get(team_id, 0) + theirs
            lost = r.result_type == ResultType.BOTH_FORFEIT or ours < theirs
            letters[team_id] = letters.get(team_id, "") + (
                "L" if lost else "W" if ours > theirs else "D")

    def best(values, pick):
        top = pick(values.values())
        return top, ", ".join(NAMES[t] for t in sorted(values)
                              if values[t] == top)

    def show(chosen):
        return "; ".join("%s %d-%d %s" % (
            NAMES[m.home_team_id], m.result.home_goals, m.result.away_goals,
            NAMES[m.away_team_id]) for m in chosen)

    lines = ["Season summary report"]
    if not finished:
        lines.append("PROVISIONAL: the season is not finished.")
    top, teams = best(scored, max)
    lines.append("Best attack: %s (%d scored)" % (teams, top))
    top, teams = best(conceded, min)
    lines.append("Best defence: %s (%d conceded)" % (teams, top))
    size = {m.match_id: (abs(m.result.home_goals - m.result.away_goals),
                         max(m.result.home_goals, m.result.away_goals))
            for m in counted}
    biggest = max(size.values())
    if biggest[0] == 0:
        lines.append("Biggest win: none, every match was drawn")
    else:
        lines.append("Biggest win: " + show(
            m for m in counted if size[m.match_id] == biggest))
    goals = {m.match_id: m.result.home_goals + m.result.away_goals
             for m in counted}
    lines.append("Highest-scoring match: " + show(
        m for m in counted if goals[m.match_id] == max(goals.values())))
    runs = {t: max(len(part) for part in text.split("L"))
            for t, text in letters.items()}
    top, teams = best(runs, max)
    lines.append("Longest unbeaten run: none" if top == 0 else
                 "Longest unbeaten run: %s (%d matches)" % (teams, top))
    for status, label in ((MatchStatus.POSTPONED, "Postponed"),
                          (MatchStatus.ABANDONED, "Abandoned")):
        lines.append("%s matches: %d" % (
            label, sum(m.status == status for m in matches)))
    deducted = ["  %s: %d" % (NAMES[row.team_id], row.points_deducted)
                for row in rows if row.points_deducted and not row.expunged]
    if deducted:
        lines += ["Points deducted:"] + deducted
    return lines


# Ismail-8 AC1-11 | Random testing
# Input: 800 random seasons of 0 to 20 matches (any status and result type,
# in round order) with random expunged teams, deductions and season state
# Expected:
#   - rejected exactly when no match counts, with no file written
#   - otherwise the text agrees line by line with a second, simpler
#     calculation, is written to the file, and the inputs are not changed
def test_random_seasons(tmp_path):
    rng = random.Random(3095)
    accepted = 0
    for number in range(800):
        matches = [random_match(rng, n)
                   for n in range(1, rng.randint(0, 20) + 1)]
        rows = [TableRow(team_id, name,
                         points_deducted=rng.choice([0, 0, 0, 1, 6]),
                         expunged=rng.random() < 0.1)
                for team_id, name in NAMES.items()]
        finished = rng.random() < 0.5
        before = copy.deepcopy((rows, matches))
        path = tmp_path / ("report%d.txt" % number)
        text, errors = build_season_report(rows, matches, NAMES, finished,
                                           str(path))
        assert (rows, matches) == before
        expected = expected_lines(rows, matches, finished)
        if expected is None:
            assert text is None and len(errors) == 1
            assert not path.exists()
            continue
        accepted += 1
        assert errors == []
        assert text.splitlines() == expected
        assert path.read_text(encoding="utf-8") == text
    assert 200 < accepted < 790  # both outcomes were really exercised
