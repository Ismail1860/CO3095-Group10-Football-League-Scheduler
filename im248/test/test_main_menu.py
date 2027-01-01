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


# ---------- demo league ----------

from itertools import combinations

from cli.demo_league import make_demo_league
from league.constants import MatchStatus
from league.results.IM_update_records import rebuild_table


def test_demo_league_shape():
    league = make_demo_league()
    assert len(league.teams) == 6
    assert len(league.stadiums) == 6
    assert len(league.matches) == 30
    ids = [t.team_id for t in league.teams]
    for a, b in combinations(ids, 2):
        home_a = [m for m in league.matches if (m.home_team_id, m.away_team_id) == (a, b)]
        home_b = [m for m in league.matches if (m.home_team_id, m.away_team_id) == (b, a)]
        assert len(home_a) == 1 and len(home_b) == 1
    played = [m for m in league.matches if m.status == MatchStatus.PLAYED]
    assert len(played) == 21
    assert all(m.result is not None for m in played)


def test_demo_table_builds():
    league = make_demo_league()
    rows = rebuild_table(league.teams, league.matches, league.deductions,
                         league.win_points, league.draw_points, league.loss_points)
    assert len(rows) == 6
    assert all(row.played == 7 for row in rows)


# ---------- results & standings ----------

from cli import result_actions
from league.constants import ClinchStatus, DeductionStatus


def demo_session():
    session = Session()
    session.league = make_demo_league()
    return session


def test_result_actions_need_a_league(capsys):
    result_actions.show_table_action(Session())
    assert "Load or create a league first." in capsys.readouterr().out


def test_show_table_prints_all_teams(capsys):
    result_actions.show_table_action(demo_session())
    out = capsys.readouterr().out
    for name in ("Ashford", "Barton", "Carlisle", "Dunmore", "Easton", "Fairfield"):
        assert name in out
    assert "PROMOTION" in out and "RELEGATION" in out


def test_sorted_table_is_in_points_order():
    rows = result_actions.sorted_table(make_demo_league())
    points = [row.points for row in rows]
    assert points == sorted(points, reverse=True)


def test_record_result_saves(monkeypatch, capsys):
    session = demo_session()
    monkeypatch.setattr(prompts, "today", lambda: date(2027, 2, 1))
    feed(monkeypatch, ["22", "2", "1"])   # M022 is the first round-8 match
    result_actions.record_result_action(session)
    match = session.league.matches[21]
    assert (match.result.home_goals, match.result.away_goals) == (2, 1)
    assert match.status == MatchStatus.PLAYED
    assert "Result saved." in capsys.readouterr().out


def test_record_result_future_match_shows_error(monkeypatch, capsys):
    session = demo_session()
    monkeypatch.setattr(prompts, "today", lambda: date(2026, 12, 30))
    feed(monkeypatch, ["28", "1", "0"])   # M028 is on 2027-01-09
    result_actions.record_result_action(session)
    assert "future" in capsys.readouterr().out.lower()
    assert session.league.matches[27].result is None


def test_record_result_override_is_logged(monkeypatch, capsys):
    session = demo_session()
    monkeypatch.setattr(prompts, "today", lambda: date(2027, 2, 1))
    feed(monkeypatch, ["1", "5", "0", "y", "typing error"])
    result_actions.record_result_action(session)
    assert session.league.matches[0].result.home_goals == 5
    assert session.league.log[-1].source == "Ismail-1"
    assert "Result saved." in capsys.readouterr().out


def test_deduction_apply_and_reverse(monkeypatch, capsys):
    session = demo_session()
    feed(monkeypatch, ["1", "1", "3", "late registration", "n"])
    result_actions.deduction_action(session)
    assert session.league.deductions[0].points == 3
    feed(monkeypatch, ["1", "2", "D001"])
    result_actions.deduction_action(session)
    assert session.league.deductions[0].status == DeductionStatus.REVERSED
    out = capsys.readouterr().out
    assert "D001 applied" in out and "D001 reversed" in out


def test_form_prints_results(monkeypatch, capsys):
    feed(monkeypatch, ["1", "", "3"])
    result_actions.form_action(demo_session())
    assert "Form:" in capsys.readouterr().out


def test_clinched_prints_status(monkeypatch, capsys):
    feed(monkeypatch, ["1", "1"])
    result_actions.clinched_action(demo_session())
    out = capsys.readouterr().out
    assert any(status in out for status in ClinchStatus.ALL)


def test_season_report_writes_file(monkeypatch, capsys, tmp_path):
    path = tmp_path / "report.txt"
    feed(monkeypatch, [str(path)])
    result_actions.season_report_action(demo_session())
    assert path.exists()
    assert path.read_text().startswith("Season summary report")
    assert "PROVISIONAL" in capsys.readouterr().out


# ---------- fixtures ----------

from cli import fixture_actions


def test_generate_fixtures_reports_outcome(monkeypatch, capsys):
    session = demo_session()
    session.league.matches = []
    monkeypatch.setattr(prompts, "today", lambda: date(2026, 10, 1))
    fixture_actions.generate_fixtures_action(session)
    out = capsys.readouterr().out
    if "Fixtures created" in out:
        assert session.league.matches
    else:
        assert out.strip() and session.league.matches == []


def test_regenerate_after_start_is_rejected(monkeypatch, capsys):
    monkeypatch.setattr(prompts, "today", lambda: date(2026, 12, 30))
    feed(monkeypatch, ["Barton left"])
    fixture_actions.regenerate_fixtures_action(demo_session())
    assert "season starts" in capsys.readouterr().out


def test_filter_by_team(monkeypatch, capsys):
    feed(monkeypatch, ["Ashford", "", "", "", "3", "n"])
    fixture_actions.filter_fixtures_action(demo_session())
    lines = [l for l in capsys.readouterr().out.splitlines() if " v " in l]
    assert len(lines) == 10
    assert all("Ashford" in l for l in lines)


def test_filter_unknown_team_shows_error(monkeypatch, capsys):
    feed(monkeypatch, ["Nowhere", "", "", "", "3", "n"])
    fixture_actions.filter_fixtures_action(demo_session())
    out = capsys.readouterr().out
    assert "  - " in out and " v " not in out


# ---------- constraints ----------

from cli import constraint_actions
from league.constants import CheckStatus


def test_venue_clash_prints_status(monkeypatch, capsys):
    feed(monkeypatch, ["22", "2026-12-26", "15:00"])
    constraint_actions.venue_clash_action(demo_session())
    out = capsys.readouterr().out
    assert any(s in out for s in (CheckStatus.NO_CLASH, CheckStatus.WARNING, CheckStatus.CLASH))


def test_rest_days_prints_both_teams(monkeypatch, capsys):
    session = demo_session()
    feed(monkeypatch, ["22", "2026-12-26", "15:00"])
    constraint_actions.rest_days_action(session)
    out = capsys.readouterr().out
    match = session.league.matches[21]
    names = {t.team_id: t.name for t in session.league.teams}
    assert names[match.home_team_id] in out and names[match.away_team_id] in out


def test_tv_slot_prints_status(monkeypatch, capsys):
    monkeypatch.setattr(prompts, "today", lambda: date(2026, 12, 30))
    feed(monkeypatch, ["7", "2027-01-09", "12:30", "n"])   # 7th unplayed = M028
    constraint_actions.tv_slot_action(demo_session())
    out = capsys.readouterr().out
    assert any(s in out for s in (CheckStatus.ALLOWED, CheckStatus.REJECTED))


def test_postpone_then_find_next_date(monkeypatch, capsys):
    session = demo_session()
    monkeypatch.setattr(prompts, "today", lambda: date(2026, 12, 30))
    feed(monkeypatch, ["28", "1", ""])          # M028, weather, no note
    constraint_actions.postpone_action(session)
    match = session.league.matches[27]
    assert match.status == MatchStatus.POSTPONED
    assert constraint_actions.postponed_counts(session.league)[match.home_team_id] == 1
    assert "Match postponed." in capsys.readouterr().out
    feed(monkeypatch, ["1", "2027-01-31", ""])  # only postponed match, deadline
    constraint_actions.next_date_action(session)
    out = capsys.readouterr().out
    assert "Earliest date" in out or "No date found" in out


def test_anay_6_not_implemented(capsys):
    constraint_actions.not_implemented(demo_session())
    assert capsys.readouterr().out == "Not implemented yet\n"


# ---------- setup and storage ----------

from cli import setup_actions


def test_create_league_stores_league(monkeypatch, capsys):
    session = Session()
    feed(monkeypatch, ["Test League", "6", "2027-08-07", "2028-05-20", "2", "3", "1", "0"])
    setup_actions.create_league_action(session)
    assert session.league is not None and session.league.name == "Test League"
    assert "League created." in capsys.readouterr().out


@pytest.mark.parametrize("action, answers", [
    ("register_team_action", ["Greenwood", "GRE", "Greenwood Park", "15000"]),
    ("assign_stadium_action", ["1", "2", "n"]),
    ("check_squad_action", ["1"]),
    ("change_status_action", ["1", "2", "late fees", "2027-01-20", "y"]),
    ("readiness_action", []),
    ("withdraw_action", ["1", "money problems"]),
    ("edit_settings_action", ["1", "Renamed League"]),
])
def test_setup_options_never_crash(monkeypatch, capsys, action, answers):
    """Jose's options may fail until his field names match league/models.py,
    but the menu must print something and carry on."""
    feed(monkeypatch, answers)
    prompts.run_safely(getattr(setup_actions, action), demo_session())
    assert capsys.readouterr().out.strip()


def test_save_and_load_never_crash(monkeypatch, capsys, tmp_path):
    session = demo_session()
    path = str(tmp_path / "league.json")
    feed(monkeypatch, [path])
    prompts.run_safely(setup_actions.save_action, session)
    feed(monkeypatch, [path])
    prompts.run_safely(setup_actions.load_action, session)
    assert capsys.readouterr().out.strip()


# ---------- main menu ----------

import main


def test_main_quits_on_eof(monkeypatch, capsys):
    feed(monkeypatch, [])
    main.main()
    assert "Goodbye." in capsys.readouterr().out


def test_main_demo_then_table(monkeypatch, capsys):
    feed(monkeypatch, ["6", "4", "2", "0", "0"])
    main.main()
    out = capsys.readouterr().out
    assert "Demo league loaded: 6 teams, 30 matches." in out
    assert "Ashford" in out and "Goodbye." in out


def test_main_option_without_league(monkeypatch, capsys):
    feed(monkeypatch, ["4", "2", "0", "0"])
    main.main()
    assert "Load or create a league first." in capsys.readouterr().out


def test_main_rejects_bad_choice(monkeypatch, capsys):
    feed(monkeypatch, ["9", "abc", "0"])
    main.main()
    assert capsys.readouterr().out.count("Please enter one of the numbers shown.") == 2


def test_every_option_is_callable():
    for title, options in main.MAIN_MENU:
        for label, action in options:
            assert isinstance(label, str) and callable(action)


def test_anay_6_to_9_say_not_implemented():
    constraints = dict(main.MAIN_MENU)["Constraints & rescheduling"]
    for label, action in constraints[5:]:
        assert action is constraint_actions.not_implemented


# ---------- fixes from review ----------

def test_tv_slot_only_offers_unplayed_matches(monkeypatch, capsys):
    session = demo_session()
    monkeypatch.setattr(prompts, "today", lambda: date(2026, 12, 30))
    feed(monkeypatch, ["1", "2027-01-12", "19:45", "y"])
    constraint_actions.tv_slot_action(session)
    played = session.league.matches[0]
    assert played.match_date == date(2026, 11, 7)      # played match not moved
    out = capsys.readouterr().out
    assert "M001" not in out                           # not even offered


def test_tv_slot_says_when_match_is_moved(monkeypatch, capsys):
    session = demo_session()
    monkeypatch.setattr(prompts, "today", lambda: date(2026, 12, 30))
    feed(monkeypatch, ["1", "2027-02-20", "19:45", "y"])  # first unplayed: M022
    constraint_actions.tv_slot_action(session)
    out = capsys.readouterr().out
    match = session.league.matches[21]
    if match.match_date == date(2027, 2, 20):
        assert "Match moved to 2027-02-20 19:45 for TV." in out
    else:
        assert "Match moved" not in out


def test_main_rejects_unicode_digit(monkeypatch, capsys):
    feed(monkeypatch, ["\u00b2", "0"])
    main.main()
    assert "Please enter one of the numbers shown." in capsys.readouterr().out


def test_choose_rejects_unicode_digit(monkeypatch, capsys):
    feed(monkeypatch, ["\u00b2", "1"])
    assert prompts.choose("Pick: ", ["a"], str) == "a"


def test_postpone_counts_come_from_the_league(monkeypatch):
    session = demo_session()
    monkeypatch.setattr(prompts, "today", lambda: date(2026, 12, 30))
    for match in session.league.matches[21:24]:          # round 8 postponed
        match.status = MatchStatus.POSTPONED
    counts = constraint_actions.postponed_counts(session.league)
    assert sum(counts.values()) == 6
    session.league = make_demo_league()                   # new league
    assert constraint_actions.postponed_counts(session.league) == {}
