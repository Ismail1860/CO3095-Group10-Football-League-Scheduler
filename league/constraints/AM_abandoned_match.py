"""Anay-9: Decide what happens to an abandoned match (owner: Anay Makan).

Decide the outcome of an abandoned match from its cause and apply it once
confirmed.
"""

from typing import List, Optional, Tuple

from league.constants import (
    RESULT_STANDS_MINUTE,
    AbandonmentCause,
    AbandonmentDecision,
    MatchStatus,
    ResultType,
)
from league.models import Match, Result


def decide_abandonment(
    match: Match,
    cause: str,
    minute: int,
    home_goals: int,
    away_goals: int,
    let_result_stand: bool,
    forfeit_score: Tuple[int, int],
    confirmed: bool,
) -> Tuple[Optional[str], List[str]]:
    """Anay-9: Decide what happens to an abandoned match.

    User story:
        As a league admin, I want the outcome of an abandoned match decided by
        the cause (weather, crowd trouble, one or both teams' conduct), so that
        abandonments are treated the same way every time.

    Acceptance criteria:
        1) Reject if the match was not in progress.
        2) Reject an unknown abandonment cause.
        3) Cause outside both clubs' control (weather, floodlights): replay in
           full.
        4) Exception: if 80 or more minutes were played, the league can let the
           result stand.
        5) Caused by conduct of the home team or its supporters: award match to
           away team.
        6) Caused by conduct of the away team or its supporters: award match to
           home team.
        7) Caused by conduct of both teams: no points for either side, no
           replay.
        8) Awarded matches use the league forfeit score, or the actual score if
           the winner was leading by more.
        9) A replay is sent to Anay-5 to find a date.
        10) Points are not counted until the decision is confirmed.
        11) Record the minute of abandonment and the decision.

    Args:
        match: the abandoned match.
        cause: an AbandonmentCause value.
        minute: minute of abandonment.
        home_goals: score when abandoned.
        away_goals: score when abandoned.
        let_result_stand: league chooses to keep the result after 80+ minutes
            (AC4).
        forfeit_score: league forfeit score (winner, loser).
        confirmed: decision confirmed, so points may count (AC10).

    Returns:
        (AbandonmentDecision value, errors).
    """
    #returns from above
    decision = None
    #happening in the match
    errors = []
    #things that go wrong


    #ac1 match has to exist and be in progress when stopped
    #abandoned is allowed so a decision can be made later
    if match is None:
        errors.append("The match does not exist.")
        return (decision, errors)
    if match.status != MatchStatus.IN_PROGRESS and match.status != MatchStatus.ABANDONED:
        errors.append("The match was not in progress.")
        return (decision, errors)

    #ac2 the cause needs to be a known cause
    if cause not in AbandonmentCause.ALL:
        errors.append("Unknown abandonment cause.")
        return (decision, errors)

    # ac3 and ac4 weather or floodlights: replay in full, unless 80 or more
    # minutes were played and the league lets the result stand
    if cause == AbandonmentCause.WEATHER or cause == AbandonmentCause.FLOODLIGHTS:
        if minute >= RESULT_STANDS_MINUTE and let_result_stand:
            decision = AbandonmentDecision.RESULT_STANDS
        else:
            decision = AbandonmentDecision.REPLAY
    #ac5 the home team or support caused issue, therefore the away team wins
    elif cause == AbandonmentCause.HOME_CONDUCT:
        decision = AbandonmentDecision.AWARDED_AWAY
    #ac6 away team or supporters caused issue, home team wins
    elif cause == AbandonmentCause.AWAY_CONDUCT:
        decision = AbandonmentDecision.AWARDED_HOME
    #ac7 both teams cause issues, no points for either side, will be replayed
    else:
        decision = AbandonmentDecision.NO_POINTS

    #ac10 ac11
    #ac11 minute, cause decision on the match recorded
    match.abandon_minute = minute
    match.abandon_cause = cause
    match.abandon_decision = decision

    #ac10 points irrelevant till decision is confirmed
    if not confirmed:
        match.status = MatchStatus.ABANDONED
        return (decision, errors)

    #applying decisions ac4, ac7, ac8, ac9



    #ac8 awarded match uses the forfeits score or actual score if winner was already winning
    forfeit_margin = forfeit_score[0] - forfeit_score[1]
    if decision == AbandonmentDecision.AWARDED_HOME:
        if home_goals - away_goals > forfeit_margin:
            match.result = Result(match.match_id, home_goals, away_goals, ResultType.FORFEIT)
        else:
            match.result = Result(match.match_id, forfeit_score[0], forfeit_score[1], ResultType.FORFEIT)
        match.status = MatchStatus.PLAYED
    elif decision == AbandonmentDecision.AWARDED_AWAY:
        if away_goals - home_goals > forfeit_margin:
            match.result = Result(match.match_id, home_goals, away_goals, ResultType.FORFEIT)
        else:
            match.result = Result(match.match_id, forfeit_score[1], forfeit_score[0], ResultType.FORFEIT)
        match.status = MatchStatus.PLAYED

    #ac4 results stand, score at the time counts as final score
    elif decision == AbandonmentDecision.RESULT_STANDS:
        match.result = Result(match.match_id, home_goals, away_goals, ResultType.NORMAL)
        match.status = MatchStatus.PLAYED
    #ac7 forfeit both 0-0
    elif decision == AbandonmentDecision.NO_POINTS:
        match.result = Result(match.match_id, 0, 0, ResultType.BOTH_FORFEIT)
        match.status = MatchStatus.PLAYED
    #ac9 replay is marked as postponed for Anay_5 code can find it a new date
    else:
        match.result = None
        match.status = MatchStatus.POSTPONED

    return (decision, errors)