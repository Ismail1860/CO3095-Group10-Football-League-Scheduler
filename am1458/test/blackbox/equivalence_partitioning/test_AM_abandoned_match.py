# Technique: Equivalence partitioning
# Tool(s): pytest, coverage.py
# Owner: Anay Makan
# Function under test: decide_abandonment (Anay-9)

#the current setup is match 1 with team 1 vs team 2 in progress and now abandoned after 60 minutes
#score was 1-0 and the league forefeit score was 3-0

#Partitions

"""
e1 in progres, e2 none
e3 not in progress schedule error
e4 abandoned so will confirm a decision later
e5 one of the 5 defined causes valid
e6 unknown cause
e7 under 80 minutes so replay
e8 80+ played and league to keep the results
e9 80+ played but league doesn't keep it so replay
e10 home team awardedaway, e11 awayteam, awaredhome
e12 both teams = no points
e13 winner not ahead by more than the forefeit score so they keep the score
e14 winner ahead by more than the forefeit score so the actual score is kept
e15 not confirmed so abandoned, no score yet
e16 confrimed, score saved and match played or postponed
e17 minute, cause, decision saved about the match
"""

from league.constants import AbandonmentCause, AbandonmentDecision, MatchStatus, ResultType
from league.models import Match
from league.constraints.AM_abandoned_match import decide_abandonment


def make_match(status=MatchStatus.IN_PROGRESS):
    return Match("M001", 5, "T001", "T002", status=status)


#ac1 e2
#input none,
#expected, error, doesn't exist
def test_missing_match_is_rejected():
    decision, errors = decide_abandonment(None, AbandonmentCause.WEATHER, 60, 1, 0,
                                          False, (3, 0), True)
    assert decision is None
    assert "does not exist" in errors[0]


#ac1 e3
#input match is scheduled, never started
#expected, no decision, not in progress
def test_match_not_in_progress_is_rejected():
    match = make_match(MatchStatus.SCHEDULED)
    decision, errors = decide_abandonment(match, AbandonmentCause.WEATHER, 60, 1, 0,
                                          False, (3, 0), True)
    assert decision is None
    assert "not in progress" in errors[0]
    assert match.status == MatchStatus.SCHEDULED



#ac2 e6
#input e.g. aliens,timetravel not known cause,
#expected, no decision, error, unknown
def test_unknown_cause_is_rejected():
    decision, errors = decide_abandonment(make_match(), "TIMETRAVEL", 60, 1, 0,
                                          False, (3, 0), True)
    assert decision is None
    assert "Unknown" in errors[0]


#ac3, 9, e1,5,7,16
#input, weather, 60 mins played, confirmed
#expected is replay with no score, match is postponed so anay_5 si able to find a new date
def test_weather_under_80_minutes_is_replayed():
    match = make_match()
    decision, errors = decide_abandonment(match, AbandonmentCause.WEATHER, 60, 1, 0,
                                          False, (3, 0), True)
    assert decision == AbandonmentDecision.REPLAY
    assert errors == []
    assert match.result is None
    assert match.status == MatchStatus.POSTPONED



#ac3 e7
#input floodlights fail after 30 minutes, confirmed,
#expected to replay
def test_floodlights_failure_is_replayed():
    decision, errors = decide_abandonment(make_match(), AbandonmentCause.FLOODLIGHTS, 30,
                                          0, 0, False, (3, 0), True)
    assert decision == AbandonmentDecision.REPLAY



#ac4, e8, e16
#input, weather after 85 minutes at 1 nill, league will let reuslts stand
#expected, result stand, 1-0 saved as normal result and the match is played
def test_weather_after_80_minutes_result_can_stand():
    match = make_match()
    decision, errors = decide_abandonment(match, AbandonmentCause.WEATHER, 85, 1, 0,
                                          True, (3, 0), True)
    assert decision == AbandonmentDecision.RESULT_STANDS
    assert match.result.home_goals == 1
    assert match.result.away_goals == 0
    assert match.result.result_type == ResultType.NORMAL
    assert match.status == MatchStatus.PLAYED



#ac4, e9
#input, weather after 85 minutes, league doesn't let the results stand
#expected to replay
def test_weather_after_80_minutes_league_chooses_replay():
    decision, errors = decide_abandonment(make_match(), AbandonmentCause.WEATHER, 85, 1, 0,
                                          False, (3, 0), True)
    assert decision == AbandonmentDecision.REPLAY



#ac5, 8, e10, 13
#input home supporters caused 1-0
#expected, away awarded, forefeit score 0-3, match played
def test_home_conduct_awards_match_to_away_team():
    match = make_match()
    decision, errors = decide_abandonment(match, AbandonmentCause.HOME_CONDUCT, 60, 1, 0,
                                          False, (3, 0), True)
    assert decision == AbandonmentDecision.AWARDED_AWAY
    assert match.result.home_goals == 0
    assert match.result.away_goals == 3
    assert match.result.result_type == ResultType.FORFEIT
    assert match.status == MatchStatus.PLAYED



#ac6,8, e11,13
#input, away players caused 1-0
#expected awarded home, forefeit score 3-0
def test_away_conduct_awards_match_to_home_team():
    match = make_match()
    decision, errors = decide_abandonment(match, AbandonmentCause.AWAY_CONDUCT, 60, 1, 0,
                                          False, (3, 0), True)
    assert decision == AbandonmentDecision.AWARDED_HOME
    assert match.result.home_goals == 3
    assert match.result.away_goals == 0


#ac8, e14
#input, away team caused issue while 5-0 till home team, (more than 3)
#expected, awayded home, real score 5-0 is kept
def test_awarded_team_keeps_bigger_real_score():
    match = make_match()
    decision, errors = decide_abandonment(match, AbandonmentCause.AWAY_CONDUCT, 60, 5, 0,
                                          False, (3, 0), True)
    assert decision == AbandonmentDecision.AWARDED_HOME
    assert match.result.home_goals == 5
    assert match.result.away_goals == 0


#ac7, e12
#input both teams caused issues
#expected, no points, 0-0 both to forefeit so neither gets points
def test_both_teams_conduct_gives_no_points():
    match = make_match()
    decision, errors = decide_abandonment(match, AbandonmentCause.BOTH_CONDUCT, 60, 1, 0,
                                          False, (3, 0), True)
    assert decision == AbandonmentDecision.NO_POINTS
    assert match.result.result_type == ResultType.BOTH_FORFEIT
    assert match.status == MatchStatus.PLAYED


#ac10, e15
#input home supporters caused issues, decision not confirmed
#expected, awarded_away is given, no score is saved, match abandoned
def test_unconfirmed_decision_does_not_count():
    match = make_match()
    decision, errors = decide_abandonment(match, AbandonmentCause.HOME_CONDUCT, 60, 1, 0,
                                          False, (3, 0), False)
    assert decision == AbandonmentDecision.AWARDED_AWAY
    assert match.result is None
    assert match.status == MatchStatus.ABANDONED



#ac10, e4,16
#input an abandoned match is now confirmed
#expected the decision is applied, score saved and the match
def test_abandoned_match_can_be_confirmed_later():
    match = make_match(MatchStatus.ABANDONED)
    decision, errors = decide_abandonment(match, AbandonmentCause.HOME_CONDUCT, 60, 1, 0,
                                          False, (3, 0), True)
    assert errors == []
    assert match.result is not None
    assert match.status == MatchStatus.PLAYED


#ac11, e17
#home supporters caused it after 72 minutes
#expected, minute 72, cause and decision are saved on match records
def test_minute_cause_and_decision_are_recorded():
    match = make_match()
    decide_abandonment(match, AbandonmentCause.HOME_CONDUCT, 72, 1, 0, False, (3, 0), True)
    assert match.abandon_minute == 72
    assert match.abandon_cause == AbandonmentCause.HOME_CONDUCT
    assert match.abandon_decision == AbandonmentDecision.AWARDED_AWAY