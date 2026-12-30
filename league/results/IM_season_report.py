"""Ismail-8: Season summary report (owner: Ismail Mahomed).

Build the season summary report and write it to a text file.
"""

from typing import Callable, Dict, List, Optional, Tuple

from league.constants import MatchStatus
from league.models import Match, TableRow
from league.results.IM_form import match_order, result_letter


def build_season_report(
    table_rows: List[TableRow],
    matches: List[Match],
    team_names: Dict[str, str],
    season_finished: bool,
    output_path: str,
) -> Tuple[Optional[str], List[str]]:
    """Ismail-8: Season summary report.

    User story:
        As a league admin, I want a summary of the season (best attack, best
        defence, biggest win, longest unbeaten run), so that I can share the
        key stats with clubs.

    Acceptance criteria:
        1) Reject if no matches are played.
        2) Mark the report as provisional if the season is not finished.
        3) Best attack: most goals scored (ties listed together).
        4) Best defence: fewest goals conceded (ties listed together).
        5) Biggest win: largest margin, then most goals scored.
        6) Highest-scoring match.
        7) Longest unbeaten run (uses Ismail-7).
        8) Exclude expunged results.
        9) Include the number of postponed and abandoned matches.
        10) Include total points deducted per team, if any.
        11) Write the report to a text file; report an error if writing fails.

    Note: an acceptance-criterion wording change is pending (OQ-25). Re-sync
    this docstring when docs/user_stories.csv is updated.

    Args:
        table_rows: current table.
        matches: all matches.
        team_names: team ID -> name.
        season_finished: False marks the report provisional (AC2).
        output_path: text file to write.

    Returns:
        (report text, []) when written; (None, errors) otherwise.
        Goals and runs are counted from the played matches, so only teams
        that have played appear in them. Ties for the biggest win and the
        highest-scoring match are all listed, oldest first.
    """
    expunged = {row.team_id for row in table_rows if row.expunged}
    played = []
    for match in sorted(matches, key=match_order):
        if match.result is None or match.status != MatchStatus.PLAYED:
            continue
        if expunged & {match.home_team_id, match.away_team_id}:  # AC8
            continue
        played.append(match)
    if not played:  # AC1
        return None, ["No matches have been played, so there is no report."]

    def name(team_id: str) -> str:
        return team_names.get(team_id, team_id)

    scored, conceded, unbeaten = tally(played)

    lines = ["Season summary report"]
    if not season_finished:  # AC2
        lines.append("PROVISIONAL: the season is not finished.")

    most, teams = leaders(scored, max)  # AC3
    lines.append("Best attack: %s (%d scored)" % (names(teams, name), most))
    fewest, teams = leaders(conceded, min)  # AC4
    lines.append("Best defence: %s (%d conceded)"
                 % (names(teams, name), fewest))

    wins = best_matches(played, win_size)  # AC5
    if win_size(wins[0])[0] == 0:
        lines.append("Biggest win: none, every match was drawn")
    else:
        lines.append("Biggest win: %s" % describe(wins, name))
    lines.append("Highest-scoring match: %s"  # AC6
                 % describe(best_matches(played, total_goals), name))

    longest, teams = leaders(unbeaten, max)  # AC7
    if longest == 0:
        lines.append("Longest unbeaten run: none")
    else:
        lines.append("Longest unbeaten run: %s (%d matches)"
                     % (names(teams, name), longest))

    lines.append("Postponed matches: %d"  # AC9
                 % count_status(matches, MatchStatus.POSTPONED))
    lines.append("Abandoned matches: %d"
                 % count_status(matches, MatchStatus.ABANDONED))

    deductions = []
    for row in table_rows:
        if row.points_deducted > 0 and not row.expunged:  # AC10
            deductions.append("  %s: %d" % (name(row.team_id),
                                            row.points_deducted))
    if deductions:
        lines.append("Points deducted:")
        lines.extend(deductions)

    text = "\n".join(lines) + "\n"
    try:  # AC11
        with open(output_path, "w", encoding="utf-8") as report_file:
            report_file.write(text)
    except OSError as error:
        return None, ["Could not write the report to %s: %s"
                      % (output_path, error.strerror or error)]
    return text, []


def tally(played: List[Match]) -> Tuple[Dict[str, int], Dict[str, int],
                                        Dict[str, int]]:
    """tally (Ismail-8 helper).

    Helper, not a user story function (exempt from the complexity rule).

    Args:
        played: the matches that count, oldest first.

    Returns:
        (goals scored, goals conceded, longest unbeaten run), each as team
        ID -> value. The runs use Ismail-7's result_letter (AC7).
    """
    scored, conceded, letters = {}, {}, {}
    for match in played:
        score = match.result
        for team_id, goals_for, goals_against, is_home in (
                (match.home_team_id, score.home_goals, score.away_goals, True),
                (match.away_team_id, score.away_goals, score.home_goals,
                 False)):
            scored[team_id] = scored.get(team_id, 0) + goals_for
            conceded[team_id] = conceded.get(team_id, 0) + goals_against
            letters.setdefault(team_id, []).append(
                result_letter(score, is_home))
    unbeaten = {team_id: longest_run(team_letters, "WD")
                for team_id, team_letters in letters.items()}
    return scored, conceded, unbeaten


def leaders(values: Dict[str, int],
            pick: Callable[..., int]) -> Tuple[int, List[str]]:
    """leaders (Ismail-8 helper).

    Helper, not a user story function (exempt from the complexity rule).

    Args:
        values: team ID -> value; not empty.
        pick: max or min.

    Returns:
        (the best value, every team ID with it, sorted) so ties are listed
        together (AC3-4, AC7).
    """
    best = pick(values.values())
    return best, sorted(team_id for team_id, value in values.items()
                        if value == best)


def best_matches(played: List[Match], key: Callable[[Match], object]
                 ) -> List[Match]:
    """best_matches (Ismail-8 helper).

    Helper, not a user story function (exempt from the complexity rule).

    Args:
        played: matches, oldest first; not empty.
        key: what to compare, e.g. win_size.

    Returns:
        Every match with the highest key, oldest first (AC5-6).
    """
    best = max(key(match) for match in played)
    return [match for match in played if key(match) == best]


def win_size(match: Match) -> Tuple[int, int]:
    """win_size (Ismail-8 helper).

    Helper, not a user story function (exempt from the complexity rule).

    Args:
        match: a played match.

    Returns:
        (margin, winner's goals), so the largest margin wins and then the
        most goals scored (AC5). A draw has margin 0.
    """
    home, away = match.result.home_goals, match.result.away_goals
    return abs(home - away), max(home, away)


def total_goals(match: Match) -> int:
    """total_goals (Ismail-8 helper): goals in a played match (AC6)."""
    return match.result.home_goals + match.result.away_goals


def names(team_ids: List[str], name: Callable[[str], str]) -> str:
    """names (Ismail-8 helper): team names joined with commas."""
    return ", ".join(name(team_id) for team_id in team_ids)


def describe(matches: List[Match], name: Callable[[str], str]) -> str:
    """describe (Ismail-8 helper): matches as "Home 2-1 Away", joined."""
    return "; ".join("%s %d-%d %s" % (name(m.home_team_id),
                                      m.result.home_goals,
                                      m.result.away_goals,
                                      name(m.away_team_id))
                     for m in matches)


def count_status(matches: List[Match], status: str) -> int:
    """count_status (Ismail-8 helper): matches with this status (AC9)."""
    return sum(match.status == status for match in matches)


def longest_run(letters: List[str], allowed: str) -> int:
    """longest_run (Ismail-8 helper).

    Helper, not a user story function (exempt from the complexity rule).

    Args:
        letters: "W", "D" and "L" from Ismail-7's result_letter, oldest
            first.
        allowed: letters that keep the run going, e.g. "WD" for unbeaten.

    Returns:
        The most letters in a row that are all in allowed (AC7).
    """
    best = run = 0
    for letter in letters:
        run = run + 1 if letter in allowed else 0
        best = max(best, run)
    return best
