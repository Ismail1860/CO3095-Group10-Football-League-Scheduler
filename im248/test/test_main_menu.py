"""Tests for the text menu (main.py and the cli package)."""

from datetime import date, time

import pytest

from cli import prompts
from cli.prompts import Session


def feed(monkeypatch, answers):
    """Make input() return the given answers, then raise EOFError."""
    queue = list(answers)

    def fake_input(prompt=""):
        if not queue:
            raise EOFError
        return queue.pop(0)

    monkeypatch.setattr("builtins.input", fake_input)


# ---------- input helpers ----------

def test_ask_int_reprompts_on_blank(monkeypatch):
    feed(monkeypatch, ["", "x", "7"])
    assert prompts.ask_int("Number: ") == 7


def test_ask_int_checks_range(monkeypatch, capsys):
    feed(monkeypatch, ["0", "11", "5"])
    assert prompts.ask_int("Number: ", 1, 10) == 5
    assert "between 1 and 10" in capsys.readouterr().out


def test_ask_date_parses(monkeypatch):
    feed(monkeypatch, ["2027-01-09"])
    assert prompts.ask_date("Date: ") == date(2027, 1, 9)


def test_ask_date_rejects_bad_format(monkeypatch, capsys):
    feed(monkeypatch, ["9/1/27", "2027-01-09"])
    assert prompts.ask_date("Date: ") == date(2027, 1, 9)
    assert "YYYY-MM-DD" in capsys.readouterr().out


def test_ask_date_optional_blank(monkeypatch):
    feed(monkeypatch, [""])
    assert prompts.ask_date("Date: ", required=False) is None


def test_ask_time_parses(monkeypatch):
    feed(monkeypatch, ["19:45"])
    assert prompts.ask_time("Time: ") == time(19, 45)


def test_ask_yes_no(monkeypatch):
    feed(monkeypatch, ["maybe", "Y"])
    assert prompts.ask_yes_no("Sure? ") is True


def test_choose_rejects_out_of_range(monkeypatch, capsys):
    feed(monkeypatch, ["9", "2"])
    assert prompts.choose("Pick: ", ["a", "b", "c"], str) == "b"
    assert "Please enter one of the numbers shown." in capsys.readouterr().out


def test_choose_empty_list(capsys):
    assert prompts.choose("Pick: ", [], str) is None
    assert "Nothing to choose from." in capsys.readouterr().out


def test_eof_returns_none(monkeypatch):
    feed(monkeypatch, [])
    assert prompts.ask_text("Name: ") is None
    assert prompts.ask_int("Number: ") is None


def test_run_safely_catches(capsys):
    def broken(session):
        raise AttributeError("x")

    prompts.run_safely(broken, Session())
    assert "This option failed: x" in capsys.readouterr().out


def test_needs_league_message(capsys):
    assert prompts.needs_league(Session()) is False
    assert "Load or create a league first." in capsys.readouterr().out


def test_print_messages(capsys):
    prompts.print_messages(["one", "two"])
    assert capsys.readouterr().out == "  - one\n  - two\n"
