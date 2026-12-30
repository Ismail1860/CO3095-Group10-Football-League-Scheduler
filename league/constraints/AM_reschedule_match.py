"""Anay-6: Reschedule a match (owner: Anay Makan).

Move a match to a new date after checking notice periods, agreements and the
venue and rest rules, and record the old date.
"""

from datetime import date, time, timedelta
from typing import List, Tuple

from league.constants import (
    MOVE_AGREEMENT_DAYS,
    SHORT_NOTICE_DAYS,
    TUESDAY_NOTICE_DAYS,
    CheckStatus,
    MatchStatus,
)
from league.constraints.AM_rest_days import check_rest_days
from league.constraints.AM_venue_clash import check_venue_clash
from league.models import Stadium, Match, CupRound

def reschedule_match(
    match: Match,
    new_date: date,
    today: date,
    season_end: date,
    clubs_agree: bool,
    admin_override: bool,
    fixtures: List[Match],
    stadium: Stadium,
    team_ids: List[str],
    cup_rounds: List[CupRound],
) -> Tuple[List[str], bool, List[str]]:
    """Anay-6: Reschedule a match.

    User story:
        As the fixture secretary, I want to move a match to a new date, with
        checks for notice periods and the clubs' agreement, so that every
        rearrangement follows the rules.

    Acceptance criteria:
        1) Reject if the match is played or cancelled.
        2) Reject if the new date is the same as the current one.
        3) Reject a new date after the season end.
        4) Reject a new date with a venue clash (Anay-1).
        5) Reject a new date that breaks rest rules (Anay-2).
        6) Tuesday match with under 28 days' notice: allow only a 24-hour move
           to Wednesday.
        7) A move of more than 14 days requires both clubs' agreement.
        8) A move into the final round requires administrator override.
        9) Notify both clubs; if less than 7 days' notice, flag as
           SHORT_NOTICE.
        10) Update status from POSTPONED to SCHEDULED if it was postponed.
        11) Record the old date in the match history.

    Args:
        match: the match to move.
        new_date: requested date.
        today: date of the request.
        season_end: season end.
        clubs_agree: both clubs agree (AC7).
        admin_override: administrator override (AC8).
        fixtures: all matches.
        stadium: the match's stadium (for Anay-1).
        team_ids: team IDs (for Anay-2).
        cup_rounds: cup rounds (for Anay-2).

    Returns:
        (errors, True if SHORT_NOTICE, notification messages for both clubs).
    """
    #returns above
    #move not allowed
    errors = []
    #short notice is true if it has less than 7 days
    short_notice = False
    #notification
    messages = []

    #ac1 match has to exist, can't already be played or cancelled
    if match is None:
        errors.append("The match does not exist.")
        return (errors, short_notice, messages)
    if match.status == MatchStatus.PLAYED or match.status == MatchStatus.CANCELLED:
        errors.append("A played or cancelled match cannot be moved.")
        return (errors, short_notice, messages)

    old_date = match.match_date

    #ac2 new date different to current one
    if new_date == old_date:
        errors.append("The new date is the same as the current date.")

    #ac3 new date can't be after season finishes
    if new_date > season_end:
        errors.append("The new date is after the end of the season.")

    #match kick off or if no time, then 15:00
    kickoff = match.kickoff
    if kickoff is None:
        kickoff = time(15, 0)

    #ac4 stadium free on the new date related back to Anay_1
    venue = check_venue_clash(match, new_date, kickoff, stadium, fixtures)
    if venue.status == CheckStatus.CLASH:
        errors.append("Venue clash: " + venue.messages[0])

    #ac5 both teams must still get enough rest back to Anay_2
    rest = check_rest_days(match.home_team_id, match.away_team_id, team_ids,
                           new_date, kickoff, fixtures, cup_rounds,
                           exclude_match_id=match.match_id)
    for team_id in rest:
        if rest[team_id].status == CheckStatus.FAIL:
            errors.append("Rest rules fail for " + team_id + ": " + rest[team_id].messages[0])

    #date rules ac6,7,8
    if old_date is not None:
        days_moved = abs((new_date - old_date).days)

        #ac6 tuesday match under 28 days notice can only move 24h to wednesday
        if old_date.weekday() == 1 and (old_date - today).days < TUESDAY_NOTICE_DAYS:
            if new_date != old_date + timedelta(days=1):
                errors.append("With under 28 days' notice a Tuesday match can only move to the Wednesday.")

        #ac7 more than 14 day movement, both clubs to agree
        if days_moved > MOVE_AGREEMENT_DAYS and not clubs_agree:
            errors.append("Moving more than 14 days needs both clubs to agree.")

    #ac8 final round needs admin priviledge
    final_round = 0
    for other in fixtures:
        if other.round_no > final_round:
            final_round = other.round_no
    final_round_start = None
    for other in fixtures:
        if other.round_no == final_round and other.match_id != match.match_id and other.match_date is not None:
            if final_round_start is None or other.match_date < final_round_start:
                final_round_start = other.match_date
    if final_round_start is not None and new_date >= final_round_start and match.round_no != final_round:
        if not admin_override:
            errors.append("Moving into the final round needs the administrator.")

    #anything fails, nobody changes
    if len(errors) > 0:
        return (errors, short_notice, messages)

    #ac9,10,11
    #ac9 both clubs, short notice flag if new date is under 7 days away
    if (new_date - today).days < SHORT_NOTICE_DAYS:
        short_notice = True
    for team_id in [match.home_team_id, match.away_team_id]:
        message = "To " + team_id + ": match " + match.match_id + " has moved from " + str(old_date) + " to " + str(new_date) + "."
        if short_notice:
            message = message + " SHORT_NOTICE"
        messages.append(message)

    #ac10 postponed match to be scheduled again
    if match.status == MatchStatus.POSTPONED:
        match.status = MatchStatus.SCHEDULED

    #ac11 keep the old date in the systems history, then to move the match 
    if old_date is not None:
        match.date_history.append(old_date)
    match.match_date = new_date

    return (errors, short_notice, messages)