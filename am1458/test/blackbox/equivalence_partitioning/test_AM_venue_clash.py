# Equivalence partitioning tests for check_venue_clash (Anay-1)
# Run with: pytest / coverage.py
# Owner: Anay Makan
#
# Partitions:
#   match: E1 exists, E2 None
#   stadium: E3 exists, E4 None
#   same-day fixtures: E5 free, E6 clash
#   unavailable dates: E7 ok, E8 clash
#   ground-share partner: E9 not home, E10 home same day
#   next-day partner: E11 >=24h apart, E12 <24h apart, E13 kickoff unknown
#   ignored fixtures: E14 postponed/cancelled, E15 self
#   non-football events: E16 none within 24h, E17 warning within 24h
#   multiple issues: E18 all conflicts returned

from datetime import date, time

from league.constants import CheckStatus, MatchStatus
from league.models import Match, Stadium
from league.constraints.AM_venue_clash import check_venue_clash

MATCH_DAY = date(2026, 12, 19)
NEXT_DAY = date(2026, 12, 20)
KICKOFF = time(15, 0)


def make_stadium(**overrides):
    data = {
        "stadium_id": "S001",
        "name": "City Ground",
        "capacity": 20000,
        "tenant_ids": ["T001", "T003"],
    }
    data.update(overrides)
    return Stadium(**data)


def make_match(match_id="M001", home="T001", away="T002", **overrides):
    data = {
        "match_id": match_id,
        "round_no": 1,
        "home_team_id": home,
        "away_team_id": away,
        "stadium_id": "S001",
        "match_date": MATCH_DAY,
        "kickoff": KICKOFF,
    }
    data.update(overrides)
    return Match(**data)


# AC9 - E1, E3, E5, E7, E9, E16
def test_free_stadium_has_no_clash():
    match = make_match()
    res = check_venue_clash(match, MATCH_DAY, KICKOFF, make_stadium(), [match])
    assert res.status == CheckStatus.NO_CLASH
    assert res.messages == []


# AC1 - E2
def test_missing_match_is_rejected():
    res = check_venue_clash(None, MATCH_DAY, KICKOFF, make_stadium(), [])
    assert res.status == CheckStatus.CLASH
    assert "match does not exist" in res.messages[0].lower()


# AC1 - E4
def test_missing_stadium_is_rejected():
    res = check_venue_clash(make_match(), MATCH_DAY, KICKOFF, None, [])
    assert res.status == CheckStatus.CLASH
    assert "stadium does not exist" in res.messages[0].lower()


# AC2 - E6
def test_another_match_same_day_is_a_clash():
    match = make_match()
    other = make_match("M002", home="T005", away="T006")
    res = check_venue_clash(match, MATCH_DAY, KICKOFF, make_stadium(), [match, other])
    assert res.status == CheckStatus.CLASH
    assert "M002" in res.messages[0]


# AC3 - E8
def test_unavailable_stadium_is_a_clash():
    stadium = make_stadium(unavailable_dates=[MATCH_DAY])
    res = check_venue_clash(make_match(), MATCH_DAY, KICKOFF, stadium, [])
    assert res.status == CheckStatus.CLASH
    assert "unavailable" in res.messages[0]


# AC4 - E10 (partner fixture has no stadium assigned yet)
def test_partner_at_home_same_day_is_a_clash():
    partner = make_match("M003", home="T003", away="T009", stadium_id=None)
    res = check_venue_clash(make_match(), MATCH_DAY, KICKOFF, make_stadium(), [partner])
    assert res.status == CheckStatus.CLASH
    assert "partner" in res.messages[0].lower()


# AC5 - E11 (boundary: exactly 24h)
def test_partner_next_day_24_hours_apart_is_allowed():
    partner = make_match("M004", home="T003", away="T009", match_date=NEXT_DAY)
    res = check_venue_clash(make_match(), MATCH_DAY, KICKOFF, make_stadium(), [partner])
    assert res.status == CheckStatus.NO_CLASH


# AC5 - E12 (21h apart)
def test_partner_next_day_under_24_hours_is_a_clash():
    partner = make_match(
        "M004", home="T003", away="T009", match_date=NEXT_DAY, kickoff=time(12, 0)
    )
    res = check_venue_clash(make_match(), MATCH_DAY, KICKOFF, make_stadium(), [partner])
    assert res.status == CheckStatus.CLASH
    assert "24 hours" in res.messages[0]


# AC5 - E13
def test_partner_next_day_unknown_kickoff_is_a_clash():
    partner = make_match("M004", home="T003", away="T009", match_date=NEXT_DAY)
    res = check_venue_clash(make_match(), MATCH_DAY, None, make_stadium(), [partner])
    assert res.status == CheckStatus.CLASH
    assert "unknown" in res.messages[0]


# AC6 - E14
def test_postponed_match_is_ignored():
    other = make_match("M002", home="T005", away="T006", status=MatchStatus.POSTPONED)
    res = check_venue_clash(make_match(), MATCH_DAY, KICKOFF, make_stadium(), [other])
    assert res.status == CheckStatus.NO_CLASH


# AC6 - E14
def test_cancelled_match_is_ignored():
    other = make_match("M002", home="T005", away="T006", status=MatchStatus.CANCELLED)
    res = check_venue_clash(make_match(), MATCH_DAY, KICKOFF, make_stadium(), [other])
    assert res.status == CheckStatus.NO_CLASH


# AC7 - E15 (shouldn't clash with itself)
def test_match_being_checked_is_ignored():
    match = make_match()
    res = check_venue_clash(match, MATCH_DAY, KICKOFF, make_stadium(), [match])
    assert res.status == CheckStatus.NO_CLASH


# AC8 - E17
def test_event_within_24_hours_is_a_warning():
    stadium = make_stadium(event_dates=[date(2026, 12, 18)])
    res = check_venue_clash(make_match(), MATCH_DAY, KICKOFF, stadium, [])
    assert res.status == CheckStatus.WARNING
    assert "2026-12-18" in res.messages[0]


# AC8 - E16
def test_event_far_away_is_ignored():
    stadium = make_stadium(event_dates=[date(2026, 12, 22)])
    res = check_venue_clash(make_match(), MATCH_DAY, KICKOFF, stadium, [])
    assert res.status == CheckStatus.NO_CLASH


# AC10 - E18 (unavailable + M002 + same-day event)
def test_every_conflict_is_listed():
    stadium = make_stadium(unavailable_dates=[MATCH_DAY], event_dates=[MATCH_DAY])
    other = make_match("M002", home="T005", away="T006")
    res = check_venue_clash(make_match(), MATCH_DAY, KICKOFF, stadium, [other])
    assert res.status == CheckStatus.CLASH
    assert len(res.messages) == 3