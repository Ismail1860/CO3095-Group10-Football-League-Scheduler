#technique: equivalence partitioning
#Run with pytest, coverage.py
#Anay Makan
#under test: check_rest_days

from datetime import date, time
import pytest

from league.constants import CheckStatus, MatchStatus
from league.models import CupRound, Match
from league.constraints.AM_rest_days import check_rest_days

TEAMS = ["T001", "T002", "T003"]
DAY = date(2026, 12, 19)
KICKOFF = time(15, 0)
EVENING = time(19, 45)


def run_check(fixtures=None, cup_rounds=None, kickoff=KICKOFF, away="T002", exclude=None):
    return check_rest_days(
        "T001",
        away,
        TEAMS,
        DAY,
        kickoff,
        fixtures or [],
        cup_rounds or [],
        exclude_match_id=exclude,
    )


def test_no_other_matches():
    res = run_check()
    assert res["T001"].status == CheckStatus.OK
    assert res["T002"].status == CheckStatus.OK
    assert res["T001"].messages == []


def test_unknown_team():
    res = run_check(away="T999")
    assert res["T999"].status == CheckStatus.FAIL
    assert "does not exist" in res["T999"].messages[0]
    assert res["T001"].status == CheckStatus.OK


@pytest.mark.parametrize(
    "m_date, m_time, expected, msg_part",
    [
        (date(2026, 12, 16), KICKOFF, CheckStatus.OK, None),  #E4 72 hours before
        (date(2026, 12, 17), time(14, 0), CheckStatus.WARNING, "since the previous match"),  #E5 49 hours
        (date(2026, 12, 16), EVENING, CheckStatus.FAIL, "evening"),  #E6 6767
        (date(2026, 12, 18), KICKOFF, CheckStatus.FAIL, "24 hours"),  #E7 24 horus exactly
    ],
)
def test_previous_match_partitions(m_date, m_time, expected, msg_part):
    m = Match("M1", 1, "T001", "T003", match_date=m_date, kickoff=m_time)
    res = run_check([m])
    assert res["T001"].status == expected
    if msg_part:
        assert msg_part in res["T001"].messages[0]


def test_next_match_cases():
    #e9 under 48 hours
    m1 = Match("M1", 1, "T003", "T001", match_date=date(2026, 12, 21), kickoff=time(14, 0))
    res = run_check([m1])
    assert res["T001"].status == CheckStatus.FAIL
    assert "before the next match" in res["T001"].messages[0]

    #e10 evening kickoff
    m2 = Match("M2", 1, "T001", "T003", match_date=date(2026, 12, 22), kickoff=time(17, 45))
    res = run_check([m2], kickoff=EVENING)
    assert res["T001"].status == CheckStatus.FAIL
    assert "evening" in res["T001"].messages[0]

    #e11 daytime warning
    m3 = Match("M3", 1, "T001", "T003", match_date=date(2026, 12, 21), kickoff=EVENING)
    res = run_check([m3])
    assert res["T001"].status == CheckStatus.WARNING


@pytest.mark.parametrize("status", [MatchStatus.POSTPONED, MatchStatus.CANCELLED])
def test_ignored_match_statuses(status):
    m = Match("M1", 1, "T001", "T003", match_date=date(2026, 12, 18), kickoff=KICKOFF, status=status)
    res = run_check([m])
    assert res["T001"].status == CheckStatus.OK


def test_cup_rounds():
    #e14 next day fail
    c1 = CupRound("C1", "FA Cup", date(2026, 12, 20), ["T002"])
    res = run_check(cup_rounds=[c1])
    assert res["T002"].status == CheckStatus.FAIL
    assert "FA Cup" in res["T002"].messages[0]

    #e15
    c2 = CupRound("C2", "FA Cup", date(2026, 12, 22), ["T002"])
    res = run_check(cup_rounds=[c2])
    assert res["T002"].status == CheckStatus.OK

    #e16 a knockout has been ignored
    c3 = CupRound("C3", "FA Cup", date(2026, 12, 20), ["T002"], eliminated_team_ids=["T002"])
    res = run_check(cup_rounds=[c3])
    assert res["T002"].status == CheckStatus.OK


def test_reporting_exclude_and_nearest():
    #e17 different results
    m = Match("M1", 1, "T001", "T003", match_date=date(2026, 12, 18), kickoff=KICKOFF)
    res = run_check([m])
    assert len(res) == 2
    assert res["T001"].status == CheckStatus.FAIL
    assert res["T002"].status == CheckStatus.OK

    #e18 an excluded match has been ignored
    m_excl = Match("M1", 1, "T001", "T002", match_date=date(2026, 12, 18), kickoff=KICKOFF)
    res = run_check([m_excl], exclude="M1")
    assert res["T001"].status == CheckStatus.OK
    assert res["T002"].status == CheckStatus.OK

    #e19 the nearest match will take priority
    fixtures = [
        Match("M1", 1, "T001", "T003", match_date=date(2026, 12, 10), kickoff=KICKOFF),
        Match("M2", 1, "T003", "T001", match_date=date(2026, 12, 18), kickoff=KICKOFF),
    ]
    res = run_check(fixtures)
    assert res["T001"].status == CheckStatus.FAIL
    assert "24 hours" in res["T001"].messages[0]