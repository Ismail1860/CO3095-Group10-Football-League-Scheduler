# Technique: Equivalence partitioning
# Tool(s): pytest, coverage.py
# Owner: Anay Makan
# Each test must have a comment stating: user story key, technique, input, expected result.
# Copy this file to test_AM_<module>.py when you start.
#function being tested Anay_5 find the next date


from datetime import date, time

import pytest

from league.constants import MatchStatus
from league.models import Match, Stadium
from league.constraints.AM_find_next_date import find_next_date


TEAMS = ["T001", "T002", "T003", "T004"]

TODAY = date(2027, 1, 4)
DEADLINE = date(2027, 2, 28)

STADIUM = Stadium("S001", "City Ground", 20000, tenant_ids=["T001"])


def make_match(match_id, round_no, home, away, match_date, stadium_id="S002", **changes):
    return Match(match_id, round_no, home, away, stadium_id=stadium_id,
                 match_date=match_date, kickoff=time(15, 0), **changes)


def postponed_match(**changes):
    values = dict(status=MatchStatus.POSTPONED)
    values.update(changes)

    return make_match("P001", 5, "T001", "T002",
                      date(2027, 1, 2), "S001", **values)


def search(match, others=None, stadium=STADIUM, today=TODAY,
           deadline=DEADLINE, blackout_dates=None,
           preferred_date=None, final_rounds=None):


    if final_rounds is None:
        final_rounds = [date(2027, 5, 1), date(2027, 5, 8)]

    fixtures = [
        make_match("R37", 37, "T003", "T004", final_rounds[0]),
        make_match("R38", 38, "T003", "T004", final_rounds[1])
    ]

    if others:
        fixtures.extend(others)

    if match is not None:
        fixtures.append(match)

    return find_next_date(match, fixtures, stadium, TEAMS, [],
                          today, deadline, blackout_dates or [],
                          preferred_date)


#ac2,6,11,12 to find a free date
#5th jan 1 days notice

def test_free_calendar_gives_tomorrow():
    chosen, rejected, notice, errors = search(postponed_match())

    assert chosen == date(2027, 1, 5)
    assert rejected == {}
    assert notice == 1
    assert errors == []


#ac1 invalid input will give an error
@pytest.mark.parametrize("match, stadium, expected_error", [
    #e2 no match provided
    pytest.param(None, STADIUM, "match does not exist",
                 id="no-match"),

    #e3 match isn't postponed
    pytest.param(postponed_match(status=MatchStatus.SCHEDULED),
                 STADIUM, "not postponed",
                 id="match-not-postponed"),

    #e3no stadium
    pytest.param(postponed_match(), None, "stadium does not exist",
                 id="no-stadium"),
])
def test_invalid_input_gives_error(match, stadium, expected_error):
    chosen, rejected, notice, errors = search(match, stadium=stadium)

    assert chosen is None
    assert notice is None
    assert expected_error in errors[0]


# AC3, AC4, AC5, AC7, AC11 - Check that unavailable dates are skipped
#ac3,4,5,7,11
#unavailable dates are skipped
@pytest.mark.parametrize("others, blackouts, expected_date, reason", [
    #e7 5th jan is blackouted
    pytest.param(
        [],
        [date(2027, 1, 5)],
        date(2027, 1, 6),
        "blackout date",
        id="blackout-date"
    ),

    #e9  Team 2 has another match on the 6th January
    pytest.param(
        [make_match("X001", 6, "T002", "T003", date(2027, 1, 6))],
        [],
        date(2027, 1, 8),
        "the team isn't available",
        id="team-unavailable"
    ),

    #e11 stadium venue is in use on the 5th january
    pytest.param(
        [make_match("V001", 6, "T004", "T003",
                    date(2027, 1, 5), "S001")],
        [],
        date(2027, 1, 6),
        "the venue isn't available due to a clash",
        id="venue-unavailable"
    ),

    #e14 three home games in a row
    pytest.param(
        [
            make_match("H001", 3, "T001", "T003",
                       date(2026, 12, 20), "S001"),
            make_match("H002", 4, "T001", "T004",
                       date(2026, 12, 27), "S001"),
            make_match("A001", 6, "T003", "T001",
                       date(2027, 1, 9))
        ],
        [],
        date(2027, 1, 11),
        "three home or away in a row",
        id="three-home-games"
    ),
])
def test_unavailable_dates_are_skipped(others, blackouts,
                                       expected_date, reason):
    chosen, rejected, notice, errors = search(
        postponed_match(),
        others=others,
        blackout_dates=blackouts
    )

    assert chosen == expected_date
    assert reason in rejected
    assert errors == []


#ac6 midweek dates preferred over weekends
def test_midweek_preferred_over_weekend():
    chosen, rejected, notice, errors = search(
        postponed_match(),
        today=date(2027, 1, 8)
    )

    assert chosen == date(2027, 1, 11)
    assert notice == 3



#weekend date can be used if weekday isn't free
def test_weekend_used_when_no_weekday_available():
    blackouts = [
        date(2027, 1, 5),
        date(2027, 1, 6),
        date(2027, 1, 7),
        date(2027, 1, 8)
    ]

    chosen, rejected, notice, errors = search(
        postponed_match(),
        deadline=date(2027, 1, 10),
        blackout_dates=blackouts
    )

    assert chosen == date(2027, 1, 9)
    assert rejected == {"blackout date": 4}


#ac8,9 after second last round, dates aren't to be used
def test_dates_after_second_last_round_are_skipped():
    chosen, rejected, notice, errors = search(
        postponed_match(),
        final_rounds=[date(2027, 1, 4), date(2027, 1, 11)]
    )

    assert chosen is None
    assert "after the second last round" in rejected
    assert "No date is available" in errors[0]


#ac9,11 no dates found
def test_no_date_before_deadline():
    chosen, rejected, notice, errors = search(
        postponed_match(),
        deadline=date(2027, 1, 6),
        blackout_dates=[
            date(2027, 1, 5),
            date(2027, 1, 6)
        ]
    )

    assert chosen is None
    assert rejected == {"blackout date": 2}
    assert "No date is available" in errors[0]


#ac10,12, preferred date selected first
def test_valid_preferred_date_is_returned_first():
    chosen, rejected, notice, errors = search(
        postponed_match(),
        preferred_date=date(2027, 1, 9)
    )

    assert chosen == date(2027, 1, 9)
    assert notice == 5


#ac10 unavailable dates preferred to be ignored
def test_invalid_preferred_date_is_ignored():
    chosen, rejected, notice, errors = search(
        postponed_match(),
        preferred_date=date(2027, 1, 9),
        blackout_dates=[date(2027, 1, 9)]
    )

    assert chosen == date(2027, 1, 5)
    assert rejected == {}
