"""Football League Scheduler: text menu entry point.

Run with:  python main.py

This file only shows the menus. Reading input is in cli/prompts.py and each
option calls one story function through cli/*_actions.py. All rules live in
league/. Stories that are not merged yet print "Not implemented yet".
"""

from cli import constraint_actions as anay
from cli import fixture_actions as yousef
from cli import result_actions as ismail
from cli import setup_actions as jose
from cli.demo_league import make_demo_league
from cli.prompts import Session, read_line, run_safely

SETUP_MENU = [
    ("Create a league (Jose-1)", jose.create_league_action),
    ("Register a team (Jose-2)", jose.register_team_action),
    ("Assign a stadium (Jose-3)", jose.assign_stadium_action),
    ("Check a squad (Jose-4)", jose.check_squad_action),
    ("Change a team's status (Jose-5)", jose.change_status_action),
    ("Readiness check (Jose-6)", jose.readiness_action),
    ("Withdraw a team (Jose-7)", jose.withdraw_action),
    ("Edit league settings (Jose-8)", jose.edit_settings_action),
]

FIXTURES_MENU = [
    ("Generate fixtures (Yousef-1 to Yousef-7)", yousef.generate_fixtures_action),
    ("Regenerate fixtures (Yousef-8)", yousef.regenerate_fixtures_action),
    ("Search and filter fixtures (Yousef-9)", yousef.filter_fixtures_action),
]

CONSTRAINTS_MENU = [
    ("Check a venue for clashes (Anay-1)", anay.venue_clash_action),
    ("Check rest days (Anay-2)", anay.rest_days_action),
    ("Move a match to a TV slot (Anay-3)", anay.tv_slot_action),
    ("Postpone a match (Anay-4)", anay.postpone_action),
    ("Find the next free date (Anay-5)", anay.next_date_action),
    ("Reschedule a match (Anay-6)", anay.not_implemented),
    ("Check fixture congestion (Anay-7)", anay.not_implemented),
    ("Resolve a cup clash (Anay-8)", anay.not_implemented),
    ("Decide an abandoned match (Anay-9)", anay.not_implemented),
]

RESULTS_MENU = [
    ("Record a result (Ismail-1, Ismail-2)", ismail.record_result_action),
    ("Show the league table (Ismail-3, Ismail-4, Ismail-6)", ismail.show_table_action),
    ("Apply or reverse a points deduction (Ismail-5)", ismail.deduction_action),
    ("Show a team's form (Ismail-7)", ismail.form_action),
    ("Season summary report (Ismail-8)", ismail.season_report_action),
    ("Title or relegation decided? (Ismail-9)", ismail.clinched_action),
]

STORAGE_MENU = [
    ("Load a league from file (Jose-9)", jose.load_action),
    ("Save the league to file (Jose-9)", jose.save_action),
]

MAIN_MENU = [
    ("League & team setup", SETUP_MENU),
    ("Fixtures", FIXTURES_MENU),
    ("Constraints & rescheduling", CONSTRAINTS_MENU),
    ("Results & standings", RESULTS_MENU),
    ("Save / Load", STORAGE_MENU),
]

DEMO_LABEL = "Load demo league"


def show_menu(title, labels, back_label):
    """Print a numbered menu."""
    print()
    print(f"=== {title} ===")
    for number, label in enumerate(labels, start=1):
        print(f"  {number}. {label}")
    print(f"  0. {back_label}")


def read_number(count):
    """Read a menu choice: 0..count, or None at the end of input."""
    while True:
        choice = read_line("Choose an option: ")
        if choice is None:
            return None
        if choice.isascii() and choice.isdigit() and int(choice) <= count:
            return int(choice)
        print("Please enter one of the numbers shown.")


def run_sub_menu(title, options, session):
    """Show a sub-menu until the user goes back."""
    while True:
        show_menu(title, [label for label, _ in options], "Back")
        choice = read_number(len(options))
        if not choice:
            return
        run_safely(options[choice - 1][1], session)


def load_demo(session):
    """Replace the current league with the demo league."""
    session.league = make_demo_league()
    print(f"Demo league loaded: {len(session.league.teams)} teams, "
          f"{len(session.league.matches)} matches.")


def main():
    """Show the main menu until the user quits."""
    print("Football League Scheduler")
    session = Session()
    titles = [title for title, _ in MAIN_MENU] + [DEMO_LABEL]
    while True:
        show_menu("Main menu", titles, "Quit")
        choice = read_number(len(titles))
        if not choice:
            print("Goodbye.")
            return
        if choice == len(titles):
            load_demo(session)
        else:
            title, options = MAIN_MENU[choice - 1]
            run_sub_menu(title, options, session)


if __name__ == "__main__":
    main()
