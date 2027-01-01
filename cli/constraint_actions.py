"""Menu options for constraints and rescheduling (Anay-1 to Anay-9)."""

from cli import prompts
from cli.prompts import (ask_date, ask_text, ask_time, ask_yes_no, choose,
                         needs_league, print_messages)
from cli.result_actions import FINISHED, match_label, team_names
from league.constants import ADMIN, MatchStatus, PostponementReason
from league.constraints.AM_find_next_date import find_next_date
from league.constraints.AM_postpone_match import postpone_match
from league.constraints.AM_rest_days import check_rest_days
from league.constraints.AM_tv_slots import check_tv_slot
from league.constraints.AM_venue_clash import check_venue_clash


def not_implemented(session):
    """Stories that are not merged yet (Anay-6 to Anay-9)."""
    print("Not implemented yet")


def choose_match(league, matches=None):
    """Pick a match by number (all matches unless a list is given)."""
    matches = league.matches if matches is None else matches
    return choose("Choose a match: ", matches, lambda m: match_label(league, m))


def stadium_of(league, match):
    """The stadium a match is played at, or None."""
    for stadium in league.stadiums:
        if stadium.stadium_id == match.stadium_id:
            return stadium
    return None


def team_ids(league):
    """All team IDs in the league."""
    return [team.team_id for team in league.teams]


def print_check(result):
    """Print a CheckResult."""
    print(f"Result: {result.status}")
    print_messages(result.messages)


def venue_clash_action(session):
    """Anay-1: is the ground free on that date?"""
    if not needs_league(session):
        return
    league = session.league
    match = choose_match(league)
    if match is None:
        return
    when = ask_date("Date YYYY-MM-DD: ")
    kickoff = ask_time("Kick-off HH:MM (blank for none): ", required=False)
    if when is None:
        return
    print_check(check_venue_clash(match, when, kickoff, stadium_of(league, match),
                                  league.matches))


def rest_days_action(session):
    """Anay-2: do both teams get enough rest?"""
    if not needs_league(session):
        return
    league = session.league
    match = choose_match(league)
    if match is None:
        return
    when = ask_date("Date YYYY-MM-DD: ")
    kickoff = ask_time("Kick-off HH:MM: ")
    if when is None or kickoff is None:
        return
    results = check_rest_days(match.home_team_id, match.away_team_id,
                              team_ids(league), when, kickoff, league.matches,
                              league.cup_rounds, match.match_id)
    names = team_names(league)
    for team_id, result in results.items():
        print(f"{names.get(team_id, team_id)}: {result.status}")
        print_messages(result.messages)


def postponed_counts(league):
    """Team ID -> matches of that team currently postponed (for Anay-4)."""
    counts = {}
    for match in league.matches:
        if match.status == MatchStatus.POSTPONED:
            for team_id in (match.home_team_id, match.away_team_id):
                counts[team_id] = counts.get(team_id, 0) + 1
    return counts


def tv_slot_action(session):
    """Anay-3: move a match to a TV slot if the broadcast rules allow it."""
    if not needs_league(session):
        return
    league = session.league
    unplayed = [m for m in league.matches if m.status == MatchStatus.SCHEDULED]
    match = choose_match(league, unplayed)
    if match is None:
        return
    before = (match.match_date, match.kickoff)
    when = ask_date("TV date YYYY-MM-DD: ")
    kickoff = ask_time("TV kick-off HH:MM: ")
    agree = ask_yes_no("Do both clubs agree to short notice? (y/n): ")
    if when is None or kickoff is None or agree is None:
        return
    rounds_left = len({m.round_no for m in league.matches
                       if m.status not in FINISHED})
    print_check(check_tv_slot(match, when, kickoff, prompts.today(), agree,
                              league.max_tv_picks, league.min_tv_picks,
                              rounds_left, league.matches, team_ids(league),
                              league.cup_rounds))
    if (match.match_date, match.kickoff) != before:
        print(f"Match moved to {match.match_date.isoformat()} "
              f"{match.kickoff.strftime('%H:%M')} for TV.")


def postpone_action(session):
    """Anay-4: postpone a match."""
    if not needs_league(session):
        return
    league = session.league
    match = choose_match(league)
    if match is None:
        return
    reason = choose("Reason: ", list(PostponementReason.ALL), str)
    if reason is None:
        return
    note = ask_text("Note (blank for none): ", required=False)
    if note is None:
        return
    errors, flagged = postpone_match(match, reason, note or None, ADMIN,
                                     prompts.today(), postponed_counts(league))
    if errors:
        print_messages(errors)
        return
    print("Match postponed.")
    if flagged:
        print("A team has had several postponements, so this is flagged for review.")


def next_date_action(session):
    """Anay-5: earliest date that suits both teams and the ground."""
    if not needs_league(session):
        return
    league = session.league
    postponed = [m for m in league.matches if m.status == MatchStatus.POSTPONED]
    if not postponed:
        print("There are no postponed matches.")
        return
    match = choose_match(league, postponed)
    if match is None:
        return
    deadline = ask_date("Latest date allowed YYYY-MM-DD: ")
    preferred = ask_date("Date both clubs want YYYY-MM-DD (blank for none): ",
                         required=False)
    if deadline is None:
        return
    chosen, rejected, notice, errors = find_next_date(
        match, league.matches, stadium_of(league, match), team_ids(league),
        league.cup_rounds, prompts.today(), deadline, league.blackout_dates,
        preferred)
    if errors:
        print_messages(errors)
    if chosen is None:
        print("No date found before the deadline.")
    else:
        print(f"Earliest date: {chosen.isoformat()} ({notice} days notice)")
    for reason, count in rejected.items():
        print(f"  Dates ruled out by {reason}: {count}")
