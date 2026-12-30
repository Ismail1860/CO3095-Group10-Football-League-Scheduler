# Technique: Equivalence partitioning
# Tool(s): pytest, coverage.py
# Owner: Anay Makan
# Function under test: check_tv_slot (Anay-3)
#match t001 vs t002 round 5 saturday 16 January 2027 3pm
#The last round of the season is 38.
#partitions
#match E1 is valid but E2 is rejected
#saturday E3 is outside 14:45 to 17:15 and E4 inside the blackout so rejected
#notice E5 has 5 weeks notice while E6 is under 5 weeks so should be rejected
#E7 is under 5 weeks but the clubs have agreed
#same slot E8 the slot is free so valid but E9 has another match in the slot so is rejected
#max TV picks E10 is below the max validand E11 is over the max
#min TV picks E12 under the minimum with 10 rounds left acccept
#E13 under the minimum but less than 10 rounds left so still acepted but with a warning
#Sunday rest E14 meets the rules E15 doesn't and rejected
#Friday e 16 there isnt a tuesday game E17 a team has played the tuesday before
#round E18 not the final round vs the final round E19
#undo E20 saved because its allowed E21 match is unchanged when it has been rejected

from datetime import date, time

import pytest

from league.constants import CheckStatus, MatchStatus
from league.models import Match
from league.constraints.AM_tv_slots import check_tv_slot

TEAMS = ["T001", "T002", "T003", "T004"]
TODAY = date(2026, 12, 1)
FRIDAY = date(2027, 1, 15)
SATURDAY = date(2027, 1, 16)
SUNDAY = date(2027, 1, 17)
TV_TIME = time(16, 30)


def make_match(match_id="M001", round_no=5, home="T001", away="T002",
               match_date=SATURDAY, kickoff=time(15, 0), **changes):
    return Match(match_id, round_no, home, away, match_date=match_date,
                 kickoff=kickoff, **changes)


def check(match, slot_date=SUNDAY, slot_time=TV_TIME, today=TODAY, clubs_agree=False,
          max_picks=10, min_picks=2, rounds_left=20, others=None):
#round 38 always in the fixtures
    final = make_match("M038", 38, "T003", "T004", date(2027, 5, 22))
    fixtures = [final] + (others or [])
    if match is not None:
        fixtures.append(match)
    return check_tv_slot(match, slot_date, slot_time, today, clubs_agree, max_picks,
                         min_picks, rounds_left, fixtures, TEAMS, [])


#AC1 E2
#Input match None
#Output does not exist
def test_missing_match_is_rejected():
    result = check(None)
    assert result.status == CheckStatus.REJECTED
    assert "does not exist" in result.messages[0]


#AC2 to AC9
#E4 E6 E9 E11 E15 E17 E19 E21
#invalid partitions
@pytest.mark.parametrize("match_changes, check_changes, expected_text", [
    #AC2 E4
    #input sat 16th jan 3pm, blackout period
    #output rejected because blackout
    pytest.param({}, {"slot_date": SATURDAY, "slot_time": time(15, 0)}, "blackout",
                 id="AC2-E4-saturday-blackout"),

    #ac3 e6, input 28 days notice, clubs don't agree
    #output rejected due to 5 weeks notice required
    pytest.param({}, {"today": date(2026, 12, 20)}, "5 weeks",
                 id="AC3-E6-short-notice"),

    #ac4 e9 team 3 and 4 on 17th january 4:30pm
    #output cannot play as team 2 are playing
    pytest.param({}, {"others": [make_match("M002", 5, "T003", "T004", SUNDAY, TV_TIME,
                                            is_tv=True)]}, "M002",
                 id="AC4-E9-slot-taken"),

    #ac5 e11 1 tv pick but t1 has m3
    #output rejected for T1
    pytest.param({}, {"max_picks": 1,
                      "others": [make_match("M003", 3, "T001", "T003", date(2026, 12, 5),
                                            is_tv=True)]}, "T001",
                 id="AC5-E11-over-max-picks"),

    #ac7 e15 17th january 4:30pm t1 plays monday 18th jan 19:45 around 30 hours
    #output is rejected due to the rest rules
    pytest.param({}, {"others": [make_match("M004", 6, "T001", "T003", date(2027, 1, 18),
                                            time(19, 45))]}, "Rest rule",
                 id="AC7-E15-sunday-rest-fails"),

    #ac8 e17 15th january 19:45 but T2 played on tuesday 12th
    # rejected tuesday
    pytest.param({}, {"slot_date": FRIDAY, "slot_time": time(19, 45),
                      "others": [make_match("M005", 4, "T002", "T003", date(2027, 1, 12),
                                            time(19, 45))]}, "Tuesday",
                 id="AC8-E17-friday-after-tuesday"),

    #ac9 e19 input match 39 in round 38
    #output rejectedd as its the final round
    pytest.param({"match_id": "M039", "round_no": 38, "match_date": date(2027, 5, 22)}, {},
                 "Final-round", id="AC9-E19-final-round"),
])
def test_invalid_partitions_are_rejected(match_changes, check_changes, expected_text):
    match = make_match(**match_changes)
    original_date = match.match_date
    result = check(match, **check_changes)
    assert result.status == CheckStatus.REJECTED
    assert expected_text in result.messages[0]
    assert match.match_date == original_date
    assert match.is_tv is False


#AC2,3,6,7,8 E3,7,12,14,16
@pytest.mark.parametrize("check_changes", [
    #ac2 e3 saturday 15th january 530pm after blackout
    #output is allowed
    pytest.param({"slot_date": SATURDAY, "slot_time": time(17, 30)},
                 id="AC2-E3-saturday-after-blackout"),
    #ac3 e7 input 29 days notice with both clubs agreeing
    #output is allowed
    pytest.param({"today": date(2026, 12, 20), "clubs_agree": True},
                 id="AC3-E7-short-notice-clubs-agree"),
    #ac6 e12 first tv pick with 20 rounds left
    #output is allowed
    pytest.param({"rounds_left": 20}, id="AC6-E12-early-season-no-warning"),

    #ac7 e14 sunday t1 match is next day so ignored postponed
    #output is allowed
    pytest.param({"others": [make_match("M006", 6, "T001", "T003", date(2027, 1, 18),
                                        time(19, 45), status=MatchStatus.POSTPONED)]},
                 id="AC7-E14-postponed-match-ignored"),

    #ac8 e16 input 15th january 19:45 with no team having played earlier on tuesday
    #output is allowed
    pytest.param({"slot_date": FRIDAY, "slot_time": time(19, 45)},
                 id="AC8-E16-friday-no-tuesday-game"),
])
def test_valid_partitions_are_allowed(check_changes):
    result = check(make_match(), **check_changes)
    assert result.status == CheckStatus.ALLOWED
    assert result.messages == []


#ac6 e13
#2 tv picks, each teams first with only 5 rounds remaining
#output is allowed with a warning for each team

def test_below_min_picks_late_in_season_warns():
    result = check(make_match(), rounds_left=5)
    assert result.status == CheckStatus.ALLOWED_WITH_WARNING
    assert len(result.messages) == 2
    assert "minimum" in result.messages[0]


#ac10,11 E1,5,8,10,18,20
#input match 1 moved to 17th jan 430pm 47 days notice with nothing in the way
#output is its allowed the match has been moved and tv, original slot of saturday 3pm has been saved

def test_valid_pick_moves_match_and_saves_original_slot():
    match = make_match()
    result = check(match)
    assert result.status == CheckStatus.ALLOWED
    assert (match.match_date, match.kickoff, match.is_tv) == (SUNDAY, TV_TIME, True)
    assert (match.tv_original_date, match.tv_original_kickoff) == (SATURDAY, time(15, 0))


#ac10 e4,6
#input saturday 3pm blackout 28 days notice
#output rejected

def test_every_reason_is_listed():
    result = check(make_match(), slot_date=SATURDAY, slot_time=time(15, 0),
                   today=date(2026, 12, 20))
    assert result.status == CheckStatus.REJECTED
    assert len(result.messages) == 2


#ac11 e20
#input match 1 moved for tv twice first 17th jan then 24th jan 12pm
#output 16th jan is the original saved

def test_second_move_keeps_first_original_slot():
    match = make_match()
    check(match)
    check(match, slot_date=date(2027, 1, 24), slot_time=time(12, 0))
    assert match.match_date == date(2027, 1, 24)
    assert (match.tv_original_date, match.tv_original_kickoff) == (SATURDAY, time(15, 0))