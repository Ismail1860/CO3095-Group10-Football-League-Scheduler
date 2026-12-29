"""Anay-5: Find the next free date for a postponed match (owner: Anay Makan).

Suggest the earliest date that works for both teams and the venue for a
postponed match, explaining rejected candidates.
"""

from datetime import date, time, timedelta
from typing import Dict, List, Optional, Tuple

from league.constants import CheckStatus, MatchStatus
from league.constraints.AM_rest_days import check_rest_days
from league.constraints.AM_venue_clash import check_venue_clash
from league.models import Stadium, Match, CupRound


def find_next_date(
    match: Match,
    fixtures: List[Match],
    stadium: Stadium,
    team_ids: List[str],
    cup_rounds: List[CupRound],
    today: date,
    deadline: date,
    blackout_dates: List[date],
    preferred_date: Optional[date] = None,
) -> Tuple[Optional[date], Dict[str, int], Optional[int], List[str]]:
    """Anay-5: Find the next free date for a postponed match.

    User story:
        As the fixture secretary, I want the system to suggest the earliest
        date that works for both teams and the venue, so that postponed games
        get rearranged quickly.

    Acceptance criteria:
        1) Reject if the match is not postponed.
        2) Search from tomorrow up to the rearrangement deadline.
        3) Skip blackout dates.
        4) Skip dates where either team plays (uses Anay-2).
        5) Skip dates with a venue clash (uses Anay-1).
        6) Prefer midweek dates over weekends.
        7) Skip dates that would give either team 3 consecutive home or away
           games.
        8) Skip dates after the second-last round (all postponed matches must
           finish before the final round).
        9) If the deadline is reached, report that no date is available.
        10) If both clubs proposed a preferred date and it is valid, return
            that first.
        11) Return the chosen date and how many candidates were rejected, and
            why.
        12) Report the number of days of notice the date gives.

    Args:
        match: the postponed match.
        fixtures: all matches.
        stadium: the match's stadium (for Anay-1).
        team_ids: team IDs (for Anay-2).
        cup_rounds: cup rounds (for Anay-2).
        today: search starts tomorrow.
        deadline: last date allowed for rearrangement.
        blackout_dates: dates with no football.
        preferred_date: date both clubs proposed (AC10).

    Returns:
        (chosen date or None, rejected candidates counted by reason, days of
        notice, errors).
    """

    chosen_date = None
    rejected = {}
    notice_days = None
    errors = []

    #ac1 match has to exist and then be postponed
    if match is None:
        errors.append("The match does not exist.")
        return (chosen_date, rejected, notice_days, errors)
    if match.status != MatchStatus.POSTPONED:
        errors.append("The match is not postponed.")
        return (chosen_date, rejected, notice_days, errors)
    if stadium is None:
        errors.append("The stadium does not exist.")
        return (chosen_date, rejected, notice_days, errors)

    #matches own kick off time or 15:00 if we dont have one

    kickoff = match.kickoff
    if kickoff is None:
        kickoff = time(15, 0)

    #ac8 last date of the second to last round
    final_round = 0
    for other in fixtures:
        if other.round_no > final_round:
            final_round = other.round_no
    last_allowed_date = None
    for other in fixtures:
        if other.round_no == final_round - 1 and other.match_date is not None:
            if last_allowed_date is None or other.match_date > last_allowed_date:
                last_allowed_date = other.match_date

    #ac2 and ac10, clubs preferred date first if they have one
    #every day from tomorrow till the deadline

    candidates = []
    if preferred_date is not None:
        candidates.append(preferred_date)
    day = today + timedelta(days=1)
    while day <= deadline:
        candidates.append(day)
        day = day + timedelta(days=1)

    first_weekend = None

    for index in range(len(candidates)):
        day = candidates[index]
        reason = None

        #ac2 date to be after this moment but before the deadline
        if day <= today or day > deadline:
            reason = "outside the looking period"

        #ac3 skip the blackout dates
        if reason is None and day in blackout_dates:
            reason = "blackout date"

        #ac8 skip dates after the second to last round
        if reason is None and last_allowed_date is not None and day > last_allowed_date:
            reason = "after the second last round"

        #ac4 skip dates where either team is playing or the rest rules fail in anay2
        if reason is None:
            rest = check_rest_days(match.home_team_id, match.away_team_id, team_ids,
                                   day, kickoff, fixtures, cup_rounds,
                                   exclude_match_id=match.match_id)
            for team_id in rest:
                if rest[team_id].status == CheckStatus.FAIL:
                    reason = "the team isn't available"

        #ac5 skip dates with a venue clash Anay_1
        if reason is None:
            venue = check_venue_clash(match, day, kickoff, stadium, fixtures)
            if venue.status == CheckStatus.CLASH:
                reason = "the venue isn't available due to a clash"

        #ac7 skip dates that would give both teams three
        if reason is None:
            for team_id in [match.home_team_id, match.away_team_id]:
                games = []

                for other in fixtures:
                    if other.match_id == match.match_id:
                        continue

                    if other.match_date is None:
                        continue

                    if other.status in [MatchStatus.POSTPONED, MatchStatus.CANCELLED]:
                        continue

                    if other.home_team_id == team_id:
                        games.append((other.match_date, "H"))

                    elif other.away_team_id == team_id:
                        games.append((other.match_date, "A"))

                #the proposed match
                if team_id == match.home_team_id:
                    games.append((day, "H"))
                else:
                    games.append((day, "A"))

                games.sort()


                for i in range(len(games)):
                    if games[i][0] == day:
                        position = i
                        break

                #three games around the proposed match
                start = max(0, position - 2)
                end = min(len(games) - 2, position)

                for i in range(start, end + 1):
                    if games[i][1] == games[i + 1][1] == games[i + 2][1]:
                        reason = "three home or away in a row"
                        break

                if reason is not None:
                    break

        #ac10, both clubs proposed date is valid and return it
        if index == 0 and preferred_date is not None:
            if reason is None:
                chosen_date = day
                notice_days = (day - today).days
                return (chosen_date, rejected, notice_days, errors)
            continue

        #ac11 return the date that was chosen and who was rejected and reasons why

        if reason is not None:
            if reason in rejected:
                rejected[reason] = rejected[reason] + 1
            else:
                rejected[reason] = 1


        #ac6 midweek dates over weekend, free midweek wins, first weekend free is kept as backup
        elif day.weekday() < 5:
            chosen_date = day
            notice_days = (day - today).days  #ac12 days of notice
            return (chosen_date, rejected, notice_days, errors)
        elif first_weekend is None:
            first_weekend = day

    #ac6 continued,if no midweek date, we use the first free weekend date if there was one available
    if first_weekend is not None:
        chosen_date = first_weekend
        notice_days = (first_weekend - today).days  #AC12 days of notice
        return (chosen_date, rejected, notice_days, errors)

    #ac9 deadline reached with no free date
    errors.append("No date is available before the deadline.")
    return (chosen_date, rejected, notice_days, errors)