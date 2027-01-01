"""Menu options for results and standings (Ismail-1 to Ismail-9)."""

from functools import cmp_to_key

from cli import prompts
from cli.prompts import (ask_int, ask_text, ask_yes_no, choose, needs_league,
                         print_messages)
from league.constants import (ClinchTarget, DeductionAction, MatchStatus,
                              VenueFilter)
from league.models import LogEntry
from league.results.IM_clinched import check_clinched
from league.results.IM_compare_teams import compare_teams
from league.results.IM_form import get_form
from league.results.IM_head_to_head import build_h2h_table
from league.results.IM_points_deduction import process_deduction
from league.results.IM_record_result import record_result
from league.results.IM_season_report import build_season_report
from league.results.IM_update_records import rebuild_table
from league.results.IM_zones import assign_zones

FINISHED = (MatchStatus.PLAYED, MatchStatus.EXPUNGED, MatchStatus.CANCELLED)


def team_names(league):
    """Team ID -> name."""
    return {team.team_id: team.name for team in league.teams}


def match_label(league, match):
    """One line describing a match for the numbered lists."""
    names = team_names(league)
    score = ""
    if match.result is not None:
        score = f" {match.result.home_goals}-{match.result.away_goals}"
    when = match.match_date.isoformat() if match.match_date else "no date"
    return (f"{match.match_id} R{match.round_no} {when} "
            f"{names.get(match.home_team_id, match.home_team_id)} v "
            f"{names.get(match.away_team_id, match.away_team_id)}{score} "
            f"({match.status})")


def choose_team(league, prompt="Choose a team: "):
    """Pick a team from the league by number."""
    return choose(prompt, league.teams, lambda team: team.name)


def sorted_table(league):
    """The table rows in order, using Ismail-2 and Ismail-3."""
    rows = rebuild_table(league.teams, league.matches, league.deductions,
                         league.win_points, league.draw_points,
                         league.loss_points)
    order = cmp_to_key(lambda a, b: compare_teams(a, b, 0, 0, 0, 0, False, False))
    return sorted(rows, key=order)


def record_result_action(session):
    """Ismail-1 and Ismail-2: enter a score."""
    if not needs_league(session):
        return
    league = session.league
    match = choose("Choose a match: ", league.matches,
                   lambda m: match_label(league, m))
    if match is None:
        return
    home_goals = ask_int("Home goals: ")
    away_goals = ask_int("Away goals: ")
    if home_goals is None or away_goals is None:
        return
    old = match.result
    result, errors = record_result(match, home_goals, away_goals, prompts.today())
    if errors == ["The match already has a result."]:
        print_messages(errors)
        if not ask_yes_no("Replace it? (y/n): "):
            return
        reason = ask_text("Reason for the change: ")
        if reason is None:
            return
        result, errors = record_result(match, home_goals, away_goals,
                                       prompts.today(), True, reason)
        if result is not None:
            league.log.append(LogEntry(
                prompts.today(), "Ismail-1", match.match_id,
                f"Result changed from {old.home_goals}-{old.away_goals} to "
                f"{home_goals}-{away_goals}: {reason}"))
    if result is None:
        print_messages(errors)
        return
    print("Result saved.")


def show_table_action(session):
    """Ismail-3, Ismail-4 and Ismail-6: the table with its zones."""
    if not needs_league(session):
        return
    league = session.league
    rows = sorted_table(league)
    places, errors = assign_zones(rows, league.promotion_places,
                                  league.playoff_places,
                                  league.relegation_places, league.top_division)
    zone_of = {team_id: zone for _, team_id, zone in places}
    print(f"{'Pos':>3}  {'Team':<16}{'P':>3}{'W':>3}{'D':>3}{'L':>3}"
          f"{'GF':>4}{'GA':>4}{'GD':>5}{'Pts':>5}  Zone")
    for position, row in enumerate(rows, start=1):
        print(f"{position:>3}  {row.team_name:<16}{row.played:>3}{row.won:>3}"
              f"{row.drawn:>3}{row.lost:>3}{row.goals_for:>4}"
              f"{row.goals_against:>4}{row.goal_difference:>5}{row.points:>5}"
              f"  {zone_of.get(row.team_id, '')}")
    print_messages(errors)
    show_level_groups(league, rows)


def show_level_groups(league, rows):
    """Ismail-4: head-to-head order for teams level on points, GD and goals."""
    groups = {}
    for row in rows:
        if not row.withdrawn:
            key = (row.points, row.goal_difference, row.goals_for)
            groups.setdefault(key, []).append(row.team_id)
    names = team_names(league)
    for team_ids in groups.values():
        if len(team_ids) < 2:
            continue
        order, provisional, errors = build_h2h_table(
            team_ids, league.matches, league.win_points, league.draw_points,
            league.loss_points, names, False)
        label = " (provisional)" if provisional else ""
        print(f"Head-to-head order{label}: " + ", ".join(
            f"{names[team_id]} ({criterion})" for team_id, criterion in order))
        print_messages(errors)


def deduction_action(session):
    """Ismail-5: apply or reverse a points deduction."""
    if not needs_league(session):
        return
    league = session.league
    team = choose_team(league)
    if team is None:
        return
    action = choose("Apply or reverse: ", list(DeductionAction.ALL), str)
    if action is None:
        return
    row = next(r for r in sorted_table(league) if r.team_id == team.team_id)
    if action == DeductionAction.APPLY:
        points = ask_int("Points to deduct: ")
        reason = ask_text("Reason: ", required=False)
        suspended = ask_yes_no("Suspended for now? (y/n): ")
        if points is None or reason is None or suspended is None:
            return
        done, errors = process_deduction(action, row, league.deductions,
                                         points, reason, suspended)
        verb = "applied"
    else:
        deduction_id = ask_text("Deduction ID to reverse (e.g. D001): ")
        if deduction_id is None:
            return
        done, errors = process_deduction(action, row, league.deductions,
                                         deduction_id=deduction_id.upper())
        verb = "reversed"
    if done is None:
        print_messages(errors)
        return
    print(f"Deduction {done} {verb}.")


def form_action(session):
    """Ismail-7: a team's recent form and streaks."""
    if not needs_league(session):
        return
    league = session.league
    team = choose_team(league)
    if team is None:
        return
    length = ask_int("How many matches (blank for 5): ", required=False)
    venue = choose("Which games: ", list(VenueFilter.FORM_FILTERS), str)
    if venue is None:
        return
    kwargs = {"venue": venue}
    if length is not None:
        kwargs["length"] = length
    summary, errors = get_form(team.team_id, [t.team_id for t in league.teams],
                               league.matches, league.win_points,
                               league.draw_points, **kwargs)
    if summary is None:
        print_messages(errors)
        return
    print("Form: " + (" ".join(summary.results) or "no matches"))
    if summary.short_window:
        print("Fewer matches played than asked for.")
    print(f"Winning run: {summary.win_streak}, unbeaten run: "
          f"{summary.unbeaten_streak}, without a win: {summary.winless_streak}")
    print(f"Flag: {summary.form_flag}")


def season_report_action(session):
    """Ismail-8: season summary written to a text file."""
    if not needs_league(session):
        return
    league = session.league
    path = ask_text("File to write (blank for season_report.txt): ",
                    required=False)
    if path is None:
        return
    path = path or "season_report.txt"
    finished = all(m.status in FINISHED for m in league.matches)
    text, errors = build_season_report(sorted_table(league), league.matches,
                                       team_names(league), finished, path)
    if text is None:
        print_messages(errors)
        return
    print(text)
    print(f"Saved to {path}")


def clinched_action(session):
    """Ismail-9: has the title or relegation been decided?"""
    if not needs_league(session):
        return
    league = session.league
    team = choose_team(league)
    if team is None:
        return
    target = choose("Check: ", list(ClinchTarget.ALL), str)
    if target is None:
        return
    games_left = {t.team_id: 0 for t in league.teams}
    for match in league.matches:
        if match.status not in FINISHED:
            for team_id in (match.home_team_id, match.away_team_id):
                if team_id in games_left:
                    games_left[team_id] += 1
    status, needed, errors = check_clinched(
        team.team_id, sorted_table(league), games_left, league.win_points,
        league.relegation_places, target)
    if status is None:
        print_messages(errors)
        return
    print(f"{team.name}: {status}")
    if needed:
        print(f"Points still needed: {needed}")
