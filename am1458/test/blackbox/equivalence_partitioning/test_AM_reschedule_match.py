# Technique: Equivalence partitioning
# Tool(s): pytest, coverage.py
# Owner: Anay Makan
# Function under test: reschedule_match (Anay-6)

#normal setup with Match One Team 1 vs Team 2 at Stadium 1
#saturday 20th february 2027 at 3pm, today is 4th January 2027,
#season ends on 31st may 2027 and the final round which is 38 starts on 22nd May 2027
#default match moved to tuesday 23rd Feb

#partition
"""
#e1 schedules e2 none error
e3 played error e4 cancelled error
new date e5 different from current valid, e6 same as current so error
e7 on or before the season ends so valid e8 after the season ends error
e9 stadium free valid e10 venue clash error
e11 both teams are rested e12 a team plays too close error
e13 tuesday under 28 days moved to wednesday
e14 tuesday under 28 days moved elsewhere error
e15 tuesday 28 days notice moved anywhere valid
e16 14 days less valid
e17 over 14 days with clubs disagree is error
e18 over 14 days clubs agree valid
e19 not into the final round valid
e20 into the final round, no admin (error(
e21 into final round admin override valid
e22 7 or more days away, not short notice,
e23 under 7 days away short notice
e24 postponed becomes scheduled
e25 old date saved in date_history
e26 rejected move, the match stays unchanged
"""

from datetime import date, time
import pytest
from league.constants import MatchStatus
from league.models import Match, Stadium
from league.constraints.AM_reschedule_match import reschedule_match

TEAMS = ["T001", "T002", "T003", "T004"]
TODAY = date(2027, 1, 4)          # a Monday
SEASON_END = date(2027, 5, 31)
MATCH_DAY = date(2027, 2, 20)     # a Saturday
STADIUM = Stadium("S001", "City Ground", 20000, tenant_ids=["T001"])


def make_match(match_id, round_no, home, away, match_date, stadium_id="S002", **changes):
    return Match(match_id, round_no, home, away, stadium_id=stadium_id,
                 match_date=match_date, kickoff=time(15, 0), **changes)


def our_match(match_date=MATCH_DAY, **changes):
    return make_match("M001", 5, "T001", "T002", match_date, "S001", **changes)


def move(match, new_date=date(2027, 2, 23), today=TODAY, clubs_agree=False,
         admin_override=False, others=None):
    #run reschedule with final round match 38 22nd may always in fixture
    fixtures = [make_match("M038", 38, "T003", "T004", date(2027, 5, 22))] + (others or [])
    if match is not None:
        fixtures.append(match)
    return reschedule_match(match, new_date, today, SEASON_END, clubs_agree, admin_override,
                            fixtures, STADIUM, TEAMS, [])


#e1,5,7,9,11,16,19,22,25
#match 1 moved from saturdy 20th feb to tuesday 23rd feb with no clashes
#expected no errors, not short notice, message to each club that match has been moved
#date saved in date_history
def test_valid_move_is_made_and_both_clubs_told():
    match = our_match()
    errors, short_notice, messages = move(match)
    assert errors == []
    assert short_notice is False
    assert len(messages) == 2
    assert "T001" in messages[0] and "T002" in messages[1]
    assert match.match_date == date(2027, 2, 23)
    assert match.date_history == [MATCH_DAY]


#e2,3,4
#match that cannot be moved at all
#one error
@pytest.mark.parametrize("match, expected_text", [
    #ac1 e2 input match, expected to not exist
    pytest.param(None, "does not exist", id="AC1-E2-no-match"),
    #ac1 e3 match already played, expected to say played or cancelled
    pytest.param(our_match(status=MatchStatus.PLAYED), "played or cancelled",
                 id="AC1-E3-played"),
    #ac1 e4 input match 1 cancelled, explected to say played or cancelled
    pytest.param(our_match(status=MatchStatus.CANCELLED), "played or cancelled",
                 id="AC1-E4-cancelled"),
])
def test_match_that_cannot_move_is_rejected(match, expected_text):
    errors, short_notice, messages = move(match)
    assert len(errors) == 1
    assert expected_text in errors[0]
    assert messages == []


#ac2-8 e6,8,10,12,14,17,20,26
#every row checks e26 match keeps its old date and nothing added to history
@pytest.mark.parametrize("match_date, move_changes, expected_text", [

    #ac2 e6 input new date 20th feb same as now
    #expected error as its same as current date
    pytest.param(MATCH_DAY, {"new_date": MATCH_DAY}, "same as the current date",
                 id="AC2-E6-same-date"),

    #ac3 e8 new date 5th june after season ends with club agreeing and admin says okay
    #erorr after the end of the season
    pytest.param(MATCH_DAY, {"new_date": date(2027, 6, 5), "clubs_agree": True,
                             "admin_override": True}, "after the end of the season",
                 id="AC3-E8-after-season-end"),

    #ac4 e10 t4 vs 3 m3, is ready at stadium 1 on 23rd February
    #error as the venues clash
    pytest.param(MATCH_DAY, {"others": [make_match("M002", 6, "T004", "T003",
                                                   date(2027, 2, 23), "S001")]},
                 "Venue clash", id="AC4-E10-venue-clash"),

    #ac5 e12 t2 plays on 24th feb 24 hours after new date
    #error rest rules fail for T2
    pytest.param(MATCH_DAY, {"others": [make_match("M003", 6, "T002", "T003",
                                                   date(2027, 2, 24))]},
                 "Rest rules fail for T002", id="AC5-E12-rest-rules-fail"),

    #ac6, e14 match 1 tuesday 19th jan 15 days away moved to 21st jan
    #error can only move to wednesday not thursday
    pytest.param(date(2027, 1, 19), {"new_date": date(2027, 1, 21)},
                 "can only move to the Wednesday", id="AC6-E14-tuesday-not-to-wednesday"),

    #ac7, e17 moved 18 days, wednesday 10th march, clubs don't agree
    #error move than 14 days
    pytest.param(MATCH_DAY, {"new_date": date(2027, 3, 10)}, "more than 14 days",
                 id="AC7-E17-over-14-days-no-agreement"),

    #ac8 e20 moved to 24th may final round, clubs agree
    #error final round needs admin priv
    pytest.param(MATCH_DAY, {"new_date": date(2027, 5, 24), "clubs_agree": True},
                 "final round needs the administrator", id="AC8-E20-final-round-no-admin"),
])
def test_invalid_move_is_rejected(match_date, move_changes, expected_text):
    match = our_match(match_date)
    errors, short_notice, messages = move(match, **move_changes)
    assert expected_text in errors[0]
    assert messages == []
    assert match.match_date == match_date
    assert match.date_history == []


#ac6,7,8 e13,15,18,21
#valid partition next to invalid ones
#no errors and the match is moved to a new date
@pytest.mark.parametrize("match_date, move_changes", [
    #e13 match 19th jan 15 days away moved 24 hours to wednesday 20th
    pytest.param(date(2027, 1, 19), {"new_date": date(2027, 1, 20)},
                 id="AC6-E13-tuesday-to-wednesday"),
    #e15 m1 on tuesday 16th feb 43 days away moved to thursday 18th jfeb
    pytest.param(date(2027, 2, 16), {"new_date": date(2027, 2, 18)},
                 id="AC6-E15-tuesday-with-enough-notice"),
    #e18 moved 18 days to 10th march with both clubs agreeing
    pytest.param(MATCH_DAY, {"new_date": date(2027, 3, 10), "clubs_agree": True},
                 id="AC7-E18-over-14-days-clubs-agree"),
    #e21 24th may movement to final round with both clubs agreeing and admin override
    pytest.param(MATCH_DAY, {"new_date": date(2027, 5, 24), "clubs_agree": True,
                             "admin_override": True}, id="AC8-E21-final-round-with-admin"),
])
def test_valid_move_is_allowed(match_date, move_changes):
    match = our_match(match_date)
    errors, short_notice, messages = move(match, **move_changes)
    assert errors == []
    assert match.match_date == move_changes["new_date"]


#ac9 e23
#input m1 on saturday 9th jan moved to 8th january with 4 days from today if it were 4th january
#allowed short notice, both messages with short notice
def test_under_7_days_is_short_notice():
    match = our_match(date(2027, 1, 9))
    errors, short_notice, messages = move(match, new_date=date(2027, 1, 8))
    assert errors == []
    assert short_notice is True
    assert "SHORT_NOTICE" in messages[0]
    assert "SHORT_NOTICE" in messages[1]


#ac10 e24
#m1 is postponed and moved to tuesday 23rd feb
#allowed and the status has changed to scheduled
def test_postponed_match_becomes_scheduled():
    match = our_match(status=MatchStatus.POSTPONED)
    errors, short_notice, messages = move(match)
    assert errors == []
    assert match.status == MatchStatus.SCHEDULED


#ac11 e25
#m1 moved twice to 20th and 23 and 27 feb
#date history keeps old dates in order
def test_history_keeps_every_old_date():
    match = our_match()
    move(match, new_date=date(2027, 2, 23))
    move(match, new_date=date(2027, 2, 27))
    assert match.date_history == [date(2027, 2, 20), date(2027, 2, 23)]
    assert match.match_date == date(2027, 2, 27)