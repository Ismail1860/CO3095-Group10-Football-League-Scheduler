#technique: equivalence partitioning
#tools: pytest, coverage.py
#owner: Anay Makan
#function being tested: postpone_match Anay-4

# Partitions: (AI was used for grammatical sectioning)
#   match           E1 exists (valid)             E2 None (invalid)
#   status          E3 SCHEDULED (valid)          E4 PLAYED  E5 POSTPONED  E6 IN_PROGRESS (invalid)
#   reason          E7 one of the six (valid)     E8 anything else (invalid)
#   note ('other')  E9 has text (valid)           E10 missing or blank (invalid)
#   notice          E11 7+ days (valid)           E12 under 7 days (invalid)
#   requested_by    E13 ADMIN (valid)             E14 a club (invalid)
#   postponements   E15 under 3, not flagged      E16 3 or more, flagged

from datetime import date

from league.constants import ADMIN, MatchStatus
from league.models import Match
from league.constraints.AM_postpone_match import postpone_match


TODAY = date(2026, 12, 7)


def make_match(**changes):
    values = dict(
        match_id="M001",
        round_no=1,
        home_team_id="T001",
        away_team_id="T002",
        match_date=date(2026, 12, 20)
    )
    values.update(changes)
    return Match(**values)


def check_error(result, message):
    errors, flagged = result
    assert len(errors) == 1
    assert message in errors[0].lower()
    assert flagged == False


#AC10 can a valid match be postponed, equivalence partitioning.
#input - match scheduled, bad weather, is an admin, has no postponements
#output - no errors, not flagged, match is postponed and saved
def test_postpone_match():
    match = make_match()

    errors, flagged = postpone_match(match, "weather", None, ADMIN, TODAY, {})
    assert errors == []
    assert flagged == False
    assert match.status == MatchStatus.POSTPONED
    assert match.postponement_reason == "weather"
    assert match.postponed_on == TODAY


#AC1 test that a match does not, exist equivalence partitioning.
#input - no match, weather, admin
#output - rejected, error with match not existing, not flagged
def test_match_none():
    result = postpone_match(None, "weather", None, ADMIN, TODAY, {})
    check_error(result, "exist")


#AC2 a match that has already been played, exist equivalence partitioning.
#input - match has been played, weather, admin
#output - rejected says already been played, match stays as played
def test_match_already_played():
    match = make_match(status=MatchStatus.PLAYED)
    result = postpone_match(match, "weather", None, ADMIN, TODAY, {})
    check_error(result, "played")
    assert match.status == MatchStatus.PLAYED


#AC3 the match has been postponed already, exist equivalence partitioning.
#input - match status is postponed, weather, admin
#output - rejected, already been postponed, not flagged
def test_match_already_postponed():
    match = make_match(status=MatchStatus.POSTPONED)
    result = postpone_match(match, "weather", None, ADMIN, TODAY, {})
    check_error(result, "postponed")


#AC4 a match is being played at the moment, exist equivalence partitioning.
#input - match status is in progress, weather, admin
#output - rejected, says in progress, not flagged
def test_match_in_progress():
    match = make_match(status=MatchStatus.IN_PROGRESS)
    result = postpone_match(match, "weather", None, ADMIN, TODAY, {})
    check_error(result, "progress")


#AC5 accepted reason is not in the valid reasons allowed, exist equivalence partitioning.
#input - scheduled, reason bored, admin
#output - rejected, bad error, match stays scheduled
def test_wrong_reason():
    match = make_match()
    result = postpone_match(match, "bored", None, ADMIN, TODAY, {})
    check_error(result, "reason")
    assert match.status == MatchStatus.SCHEDULED


#AC6 if other, why, exist equivalence partitioning.
#input - reason other, no note, admin
#output - rejected, says we need an explanation
def test_other_reason_no_note():
    match = make_match()

    result = postpone_match(match, "other", None, ADMIN, TODAY, {})

    check_error(result, "other")


#AC6 no blank spaces allowed, exist equivalence partitioning.
#input - note is only blank spaces
#output - rejected, blank dont count
def test_other_reason_blank_note():
    match = make_match()
    result = postpone_match(match, "other", "   ", ADMIN, TODAY, {})
    check_error(result, "other")


#AC6 other reason with explanation, exist equivalence partitioning.
#input - scheduled match, reason other, with powerfailure, admin
#output - accepted, no errors, saved
def test_other_reason_with_note():
    match = make_match()
    errors, flagged = postpone_match(
        match, "other", "Power failure", ADMIN, TODAY, {}
    )

    assert errors == []
    assert match.postponement_note == "Power failure"


#AC7 7 day notice, exist equivalence partitioning.
#input - 20th December, reason CUP, today 15th so only 5 days, admin
#output - rejected due to the 7 day rule
def test_cup_short_notice():
    match = make_match()
    result = postpone_match(match, "cup", None, ADMIN, date(2026, 12, 15), {})
    check_error(result, "7 days")


#AC7 international matches 7 days, exist equivalence partitioning.
#input - match 20th december, international reason, today 15th so 5 days notice, admin
#output - rejected, still need 3 days notice
def test_international_short_notice():
    match = make_match()
    result = postpone_match(
        match, "international", None, ADMIN, date(2026, 12, 15), {}
    )
    check_error(result, "7 days")


#AC7 enough notice is allowed, exist equivalence partitioning.
#input - 20th december match, reason cup, today 7th december so 13 days notice, admin
#output - accepted with no errors and match is postponed
def test_cup_enough_notice():
    match = make_match()
    errors, flagged = postpone_match(match, "cup", None, ADMIN, TODAY, {})
    assert errors == []
    assert match.status == MatchStatus.POSTPONED


#AC8 own clubs cant postpone
#input - scheduled match, weather, requested by club T001
#output - rejected with error says only admin can postpone, match is scheduled still
def test_club_cannot_postpone():
    match = make_match()
    result = postpone_match(match, "weather", None, "T001", TODAY, {})
    check_error(result, "administrator")
    assert match.status == MatchStatus.SCHEDULED


#AC9 3 postponements to be flagged, exist equivalence partitioning.
#input - scheduled match, weather, admin, away team has 3 postponements
#output - accepted with no errors, flagged, match is postponed
def test_three_postponements_flagged():
    match = make_match()
    errors, flagged = postpone_match(
        match, "weather", None, ADMIN, TODAY, {"T002": 3}
    )
    assert errors == []
    assert flagged == True
    assert match.status == MatchStatus.POSTPONED


#AC9 less than 3 postponements, exist equivalence partitioning.
#input - scheduled match, weather, admin, team home has 2 postponements
#output - accepted, no errors, not flagged
def test_less_than_three_postponements():
    match = make_match()
    errors, flagged = postpone_match(
        match, "weather", None, ADMIN, TODAY, {"T001": 2}
    )
    assert errors == []
    assert flagged == False
