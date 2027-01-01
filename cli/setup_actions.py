"""Menu options for league setup and save/load (Jose-1 to Jose-9).

These call Jose's functions with the shared models in league/models.py.
Until his functions use the same field names as the models, some of them
fail; the menu then prints the error and carries on.
"""

from cli import prompts
from cli.prompts import (ask_date, ask_int, ask_text, ask_yes_no, choose,
                         needs_league, print_messages)
from cli.result_actions import choose_team
from league.constants import LeagueFormat, Setting, TeamStatus
from league.setup.JA_assign_stadium import assign_stadium
from league.setup.JA_change_team_status import change_team_status
from league.setup.JA_create_league import create_league
from league.setup.JA_edit_league_settings import edit_league_setting
from league.setup.JA_league_storage import load_league, save_league
from league.setup.JA_readiness_check import check_readiness
from league.setup.JA_register_team import register_team
from league.setup.JA_validate_squad import validate_squad
from league.setup.JA_withdraw_team import withdraw_team

NUMBER_SETTINGS = (Setting.TEAM_COUNT, Setting.WIN_POINTS, Setting.DRAW_POINTS,
                   Setting.LOSS_POINTS, Setting.PROMOTION_PLACES,
                   Setting.PLAYOFF_PLACES, Setting.RELEGATION_PLACES)
DATE_SETTINGS = (Setting.SEASON_START, Setting.SEASON_END)


def create_league_action(session):
    """Jose-1: create a new league."""
    name = ask_text("League name: ")
    team_count = ask_int("Number of teams: ")
    start = ask_date("Season start YYYY-MM-DD: ")
    end = ask_date("Season end YYYY-MM-DD: ")
    fmt = choose("Format: ", list(LeagueFormat.ALL), str)
    win = ask_int("Points for a win: ")
    draw = ask_int("Points for a draw: ")
    loss = ask_int("Points for a loss: ")
    if None in (name, team_count, start, end, fmt, win, draw, loss):
        return
    existing = [session.league.name] if session.league else []
    league, errors = create_league(name, team_count, start, end, fmt, win,
                                   draw, loss, existing)
    if league is None:
        print_messages(errors)
        return
    session.league = league
    print("League created.")


def register_team_action(session):
    """Jose-2: add a team."""
    if not needs_league(session):
        return
    name = ask_text("Team name: ")
    code = ask_text("Short code (3 letters): ")
    stadium_name = ask_text("Home ground name: ")
    capacity = ask_int("Ground capacity: ")
    if None in (name, code, stadium_name, capacity):
        return
    team, errors, warnings = register_team(session.league, name, code,
                                           stadium_name, capacity)
    if team is None:
        print_messages(errors)
        return
    print("Team registered.")
    print_messages(warnings)


def assign_stadium_action(session):
    """Jose-3: give a team a home ground."""
    if not needs_league(session):
        return
    league = session.league
    team = choose_team(league)
    if team is None:
        return
    stadium = choose("Choose a ground: ", league.stadiums, lambda s: s.name)
    force = ask_yes_no("Force it even with warnings? (y/n): ")
    if stadium is None or force is None:
        return
    errors = assign_stadium(league, team, stadium, force)
    print_messages(errors) if errors else print("Ground assigned.")


def check_squad_action(session):
    """Jose-4: check a squad against the registration rules."""
    if not needs_league(session):
        return
    league = session.league
    team = choose_team(league)
    if team is None:
        return
    players = [p for p in league.players if p.team_id == team.team_id]
    others = [p.player_id for p in league.players if p.team_id != team.team_id]
    errors = validate_squad(players, team.team_id, others,
                            league.registration_deadline,
                            league.transfer_window_start,
                            league.transfer_window_end, prompts.today())
    print_messages(errors) if errors else print("Squad is eligible.")


def change_status_action(session):
    """Jose-5: move a team between active, suspended and withdrawn."""
    if not needs_league(session):
        return
    league = session.league
    team = choose_team(league)
    if team is None:
        return
    status = choose("New status: ", list(TeamStatus.ALL), str)
    reason = ask_text("Reason: ")
    end = ask_date("Suspension end YYYY-MM-DD (blank for none): ", required=False)
    confirmed = ask_yes_no("Confirm the change? (y/n): ")
    if None in (status, reason, confirmed):
        return
    affected, errors = change_team_status(league, team, status, reason, end,
                                          prompts.today(), confirmed)
    if errors:
        print_messages(errors)
        return
    print("Status changed.")
    if affected:
        print("Fixtures affected:")
        print_messages([str(item) for item in affected])


def readiness_action(session):
    """Jose-6: is the league ready for fixtures?"""
    if not needs_league(session):
        return
    result = check_readiness(session.league, prompts.today())
    print(f"Result: {result.status}")
    print_messages(result.messages)


def withdraw_action(session):
    """Jose-7: a team pulls out during the season."""
    if not needs_league(session):
        return
    league = session.league
    team = choose_team(league)
    reason = ask_text("Reason: ") if team else None
    if team is None or reason is None:
        return
    summary, errors = withdraw_team(league, team, reason, prompts.today())
    if errors:
        print_messages(errors)
        return
    print("Team withdrawn.")
    print(summary)


def edit_settings_action(session):
    """Jose-8: change a league setting."""
    if not needs_league(session):
        return
    league = session.league
    setting = choose("Setting: ", list(Setting.ALL), str)
    if setting is None:
        return
    if setting in NUMBER_SETTINGS:
        value = ask_int("New value: ")
    elif setting in DATE_SETTINGS:
        value = ask_date("New date YYYY-MM-DD: ")
    else:
        value = ask_text("New value: ")
    if value is None:
        return
    errors = edit_league_setting(league, setting, value, prompts.today(), [])
    print_messages(errors) if errors else print("Setting changed.")


def load_action(session):
    """Jose-9: load a league from a JSON file."""
    path = ask_text("File to load (blank for league.json): ", required=False)
    if path is None:
        return
    league, errors = load_league(path or "league.json")
    if league is None:
        print_messages(errors)
        return
    session.league = league
    print("League loaded.")


def save_action(session):
    """Jose-9: save the league to a JSON file."""
    if not needs_league(session):
        return
    path = ask_text("File to save to (blank for league.json): ", required=False)
    if path is None:
        return
    errors = save_league(session.league, path or "league.json")
    print_messages(errors) if errors else print("League saved.")
