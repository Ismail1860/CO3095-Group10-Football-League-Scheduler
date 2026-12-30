"""Reading input for the text menu.

Every ask_* function keeps asking until it gets a valid answer and returns
None when the input ends (Ctrl-D), so the menu can go back instead of
crashing.
"""

from datetime import date, datetime, time
from typing import Dict, List, Optional

from league.models import League


class Session:
    """What the menu remembers while the program runs."""

    def __init__(self):
        self.league: Optional[League] = None
        self.postponed_counts: Dict[str, int] = {}


def read_line(prompt):
    """Read one line, stripped. None at the end of input."""
    try:
        return input(prompt).strip()
    except EOFError:
        print()
        return None


def ask_text(prompt, required=True):
    """Ask for text. Blank is allowed only when not required (gives "")."""
    while True:
        answer = read_line(prompt)
        if answer is None or answer or not required:
            return answer
        print("Please type something.")


def ask_int(prompt, minimum=None, maximum=None, required=True):
    """Ask for a whole number, optionally within minimum..maximum."""
    while True:
        answer = read_line(prompt)
        if answer is None:
            return None
        if answer == "" and not required:
            return None
        try:
            number = int(answer)
        except ValueError:
            print("Please enter a whole number.")
            continue
        if (minimum is not None and number < minimum) or \
                (maximum is not None and number > maximum):
            print(f"Please enter a number between {minimum} and {maximum}.")
            continue
        return number


def ask_date(prompt, required=True):
    """Ask for a date written YYYY-MM-DD. Blank gives None if not required."""
    while True:
        answer = read_line(prompt)
        if answer is None or (answer == "" and not required):
            return None
        try:
            return datetime.strptime(answer, "%Y-%m-%d").date()
        except ValueError:
            print("Please enter the date as YYYY-MM-DD.")


def ask_time(prompt, required=True):
    """Ask for a time written HH:MM. Blank gives None if not required."""
    while True:
        answer = read_line(prompt)
        if answer is None or (answer == "" and not required):
            return None
        try:
            return datetime.strptime(answer, "%H:%M").time()
        except ValueError:
            print("Please enter the time as HH:MM.")


def ask_yes_no(prompt):
    """Ask a y/n question. Returns True, False or None at end of input."""
    while True:
        answer = read_line(prompt)
        if answer is None:
            return None
        if answer.lower() in ("y", "yes"):
            return True
        if answer.lower() in ("n", "no"):
            return False
        print("Please answer y or n.")


def choose(prompt, items, label):
    """Print items as a numbered list and return the one picked."""
    if not items:
        print("Nothing to choose from.")
        return None
    for number, item in enumerate(items, start=1):
        print(f"  {number}. {label(item)}")
    while True:
        answer = read_line(prompt)
        if answer is None:
            return None
        if answer.isdigit() and 1 <= int(answer) <= len(items):
            return items[int(answer) - 1]
        print("Please enter one of the numbers shown.")


def print_messages(messages: List[str]):
    """Print each message on its own line."""
    for message in messages:
        print(f"  - {message}")


def needs_league(session):
    """True if a league is loaded; otherwise say so and return False."""
    if session.league is None:
        print("Load or create a league first.")
        return False
    return True


def run_safely(action, session):
    """Run a menu action; print any error instead of crashing."""
    try:
        action(session)
    except Exception as error:  # the menu must never crash
        print(f"This option failed: {error}")


def today() -> date:
    """Today's date (a function so tests can replace it)."""
    return date.today()
