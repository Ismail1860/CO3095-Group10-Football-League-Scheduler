"""Anay-3: Check TV slot rules (owner: Anay Makan).

Checks a proposed TV broadcast slot against league rules.
If the move is allowed, updates the match and saves its original slot.
"""

from datetime import date, time, timedelta
from typing import List, Optional

from league.constants import (
    TV_BLACKOUT_END,
    TV_BLACKOUT_START,
    TV_NOTICE_DAYS,
    TV_WARN_ROUNDS_LEFT,
    CheckStatus,
    MatchStatus,
)
from league.constraints.AM_rest_days import check_rest_days
from league.models import Match, CupRound, CheckResult

IGNORED_STATUSES = {MatchStatus.POSTPONED, MatchStatus.CANCELLED}


def check_tv_slot(
    match: Optional[Match],
    slot_date: date,
    slot_time: time,
    today: date,
    clubs_agree: bool,
    max_picks: int,
    min_picks: int,
    rounds_left: int,
    fixtures: List[Match],
    team_ids: List[str],
    cup_rounds: List[CupRound],
) -> CheckResult:

    """Anay-3: Check TV slot rules.

    User story:
        As the fixture secretary, I want a TV pick checked against the
        broadcast rules, including the Saturday 2:45 to 5:15pm blackout and the
        notice period, so that moves for TV follow league regulations.

    Acceptance criteria:
        1) Reject if the match does not exist.
        2) Reject a TV slot between 14:45 and 17:15 on a Saturday (UK
           blackout).
        3) Reject a pick made with less than 5 weeks' notice, unless both clubs
           agree.
        4) Reject if two TV matches share the same slot.
        5) Reject if a team exceeds its maximum TV picks per season.
        6) Warn if a team falls below its minimum TV picks with less than 10
           rounds left.
        7) Moving to a Sunday must still meet rest rules (uses Anay-2).
        8) Moving to a Friday is blocked for a team that played on the Tuesday
           before.
        9) Final-round matches cannot be moved for TV.
        10) Return ALLOWED, ALLOWED_WITH_WARNING or REJECTED with the reason.
        11) Record the original slot so the move can be undone.

    Args:
        match: the match, or None if not found.
        slot_date: broadcast date.
        slot_time: broadcast kick-off.
        today: date of the pick.
        clubs_agree: both clubs agree to short notice (AC3).
        max_picks: maximum TV picks per team per season.
        min_picks: minimum TV picks per team per season.
        rounds_left: rounds remaining in the season (AC6).
        fixtures: all matches (TV counts, final round, Tuesday games).
        team_ids: team IDs (for Anay-2).
        cup_rounds: cup rounds (for Anay-2).

    Returns:
        status ALLOWED, ALLOWED_WITH_WARNING or REJECTED with the reason
        (AC10)."""



    #AC1 making sure the match actually exists
    if match is None:
        return CheckResult(CheckStatus.REJECTED, ["Match does not exist."])

    errors = []
    warnings = []

    match_teams = [match.home_team_id, match.away_team_id]

    # don't double count matches that have been cancelled or postponed
    other_matches = []
    for m in fixtures:
        if m.match_id != match.match_id and m.status not in IGNORED_STATUSES:
            other_matches.append(m)

    #AC2 tv blackbout (Saturday 14:45 - 17:15)
    #5 falls under a saturday because we start at 0
    is_saturday = slot_date.weekday() == 5
    in_blackout_window = TV_BLACKOUT_START <= slot_time <= TV_BLACKOUT_END
    if is_saturday and in_blackout_window:
        errors.append("Cannot schedule TV match during Saturday 14:45-17:15 blackout.")

    #AC3 5 weeks notice unless the clubs agree
    days_notice = (slot_date - today).days
    if days_notice < TV_NOTICE_DAYS and not clubs_agree:
        errors.append("TV pick requires at least 5 weeks' notice unless both clubs agree.")

    #AC4 tv matches cant share the same kickoff and timeing
    for other in other_matches:
        if other.is_tv and other.match_date == slot_date and other.kickoff == slot_time:
            errors.append(f"Match {other.match_id} is already booked for TV in this slot.")

    #AC5AC6 Check max and min TV picks per team for the season
    for team_id in match_teams:
        tv_count = 1  # count this match as a TV pick
        for other in other_matches:
            if other.is_tv:
                if team_id == other.home_team_id or team_id == other.away_team_id:
                    tv_count += 1

        if tv_count > max_picks:
            errors.append(f"Team {team_id} would exceed the max of {max_picks} TV picks.")
        elif tv_count < min_picks and rounds_left < TV_WARN_ROUNDS_LEFT:
            warnings.append(f"Team {team_id} is below the minimum of {min_picks} TV picks.")

    #AC7 checking rest days using Story 2
    if slot_date.weekday() == 6:
        rest_results = check_rest_days(
            match.home_team_id,
            match.away_team_id,
            team_ids,
            slot_date,
            slot_time,
            fixtures,
            cup_rounds,
            exclude_match_id=match.match_id,
        )
        for team_id, res in rest_results.items():
            if res.status == CheckStatus.FAIL:
                errors.append(f"Rest rule failed for {team_id}: {res.messages[0]}")
            elif res.status == CheckStatus.WARNING:
                warnings.append(f"Rest rule warning for {team_id}: {res.messages[0]}")

    #AC8 if playing friday block the tuesday
    if slot_date.weekday() == 4:
        tuesday_before = slot_date - timedelta(days=3)
        for other in other_matches:
            if other.match_date == tuesday_before:
                for team_id in match_teams:
                    if team_id == other.home_team_id or team_id == other.away_team_id:
                        errors.append(f"Team {team_id} played on the Tuesday before ({tuesday_before}).")

    #AC9 Final round matches can't be moved for TV
    final_round = match.round_no
    for m in fixtures:
        if m.round_no > final_round:
            final_round = m.round_no

    if match.round_no == final_round:
        errors.append("Final-round matches cannot be moved for TV.")

    #AC10 Rejected Return for errors
    if len(errors) > 0:
        return CheckResult(CheckStatus.REJECTED, errors)

    #AC11 keep original slots then update the previous slots later
    #to be saved it the match hasn't been moved before
    if match.tv_original_date is None:
        match.tv_original_date = match.match_date
        match.tv_original_kickoff = match.kickoff

    match.match_date = slot_date
    match.kickoff = slot_time
    match.is_tv = True

    if len(warnings) > 0:
        return CheckResult(CheckStatus.ALLOWED_WITH_WARNING, warnings)

    return CheckResult(CheckStatus.ALLOWED, [])