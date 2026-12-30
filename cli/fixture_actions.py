"""Menu options for fixtures (Yousef-1 to Yousef-9)."""

from cli import prompts
from cli.prompts import (ask_date, ask_int, ask_text, ask_yes_no, choose,
                         needs_league, print_messages)
from cli.result_actions import match_label, team_names
from league.constants import VenueFilter
from league.fixtures.YE_filter_fixtures import filter_fixtures
from league.fixtures.YE_fixture_builder import generate_fixture_list
from league.fixtures.YE_regenerate_fixtures import regenerate_fixtures


def generate_fixtures_action(session):
    """Yousef-1 to Yousef-7: build the whole fixture list."""
    if not needs_league(session):
        return
    league = session.league
    ok, messages = generate_fixture_list(league, prompts.today())
    if ok:
        print(f"Fixtures created: {len(league.matches)} matches.")
    else:
        print("Fixtures were not created.")
    print_messages(messages)


def regenerate_fixtures_action(session):
    """Yousef-8: rebuild the fixtures after a pre-season change."""
    if not needs_league(session):
        return
    league = session.league
    reason = ask_text("Reason for regenerating: ")
    if reason is None:
        return
    ok, messages = regenerate_fixtures(league, prompts.today(), reason)
    if ok:
        print(f"Fixtures regenerated: {len(league.matches)} matches.")
    else:
        print("Fixtures were not regenerated.")
    print_messages(messages)


def filter_fixtures_action(session):
    """Yousef-9: search and filter the fixture list."""
    if not needs_league(session):
        return
    league = session.league
    team = ask_text("Team name (blank for any): ", required=False)
    if team is None:
        return
    round_no = ask_int("Round (blank for any): ", required=False)
    date_from = ask_date("From date YYYY-MM-DD (blank for none): ", required=False)
    date_to = ask_date("To date YYYY-MM-DD (blank for none): ", required=False)
    venue = choose("Venue: ", list(VenueFilter.FIXTURE_FILTERS), str)
    if venue is None:
        return
    postponed = ask_yes_no("Include postponed matches? (y/n): ")
    if postponed is None:
        return
    total_rounds = max((m.round_no for m in league.matches), default=0)
    matches, truncated, errors = filter_fixtures(
        league.matches, team_names(league), total_rounds, team or None,
        round_no, date_from, date_to, venue, postponed)
    if errors:
        print_messages(errors)
        return
    if not matches:
        print("No matches found.")
    for match in matches:
        print("  " + match_label(league, match))
    if truncated:
        print("Showing the first 50 only.")
