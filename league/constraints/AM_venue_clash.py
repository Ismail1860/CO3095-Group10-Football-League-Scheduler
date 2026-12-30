"""Anay-1: Check a venue for clashes (owner: Anay Makan).

Check whether a stadium is free for a match on a proposed date, listing every
conflict found.
"""
from datetime import date, datetime, time, timedelta
from typing import List, Optional

from league.constants import CheckStatus, MatchStatus
from league.models import Stadium, Match, CheckResult


def check_venue_clash(
    match: Optional[Match],
    proposed_date: date,
    proposed_kickoff: Optional[time],
    stadium: Optional[Stadium],
    fixtures: List[Match],
) -> CheckResult:
    """Anay-1: Check a venue for clashes.

    User story:
        As the fixture secretary, I want to know if a stadium is already booked
        or unavailable on a given date, so that a ground is never
        double-booked.

    Acceptance criteria:
        1) Reject if the match or stadium does not exist.
        2) Clash if the same stadium hosts another match that day.
        3) Clash if the stadium is marked unavailable that day.
        4) Clash if a ground-share partner is at home that day.
        5) For ground shares, allow back-to-back days only if at least 24 hours
           apart.
        6) Ignore postponed or cancelled matches when checking.
        7) Ignore the match being checked (rescheduling the same match).
        8) Warn (not clash) for a non-football event within 24 hours.
        9) Return NO_CLASH, WARNING or CLASH with the conflicting item.
        10) Check all stadium rules before returning, so every conflict is
            listed.

    Args:
        match: the match being placed, or None if not found.
        proposed_date: date being checked.
        proposed_kickoff: kick-off being checked (AC5).
        stadium: the stadium, or None if not found.
        fixtures: all league matches.

    Returns:
        status NO_CLASH, WARNING or CLASH; messages name each conflicting match
        or date (AC9-10).
    """
    if match is None:  #AC1
        return CheckResult(CheckStatus.CLASH, ["The match does not exist unfortunately."])
    if stadium is None:  #AC1
        return CheckResult(CheckStatus.CLASH, ["The stadium does not exist unfortunately."])

    clashes = []
    warnings = []

    if proposed_date in stadium.unavailable_dates:  #AC3
        clashes.append(f"The stadium is unavailable on {proposed_date}.")

    for other in fixtures:
        if other.match_id == match.match_id:  #AC7
            continue
        if other.status in (MatchStatus.POSTPONED, MatchStatus.CANCELLED):  # AC6
            continue
        if other.match_date is None:
            continue

        partner_at_home = (other.home_team_id in stadium.tenant_ids
                           and other.home_team_id != match.home_team_id)
        days_apart = abs((other.match_date - proposed_date).days)

        if other.stadium_id == stadium.stadium_id and days_apart == 0:  #AC2
            clashes.append(f"Match {other.match_id} is already at this stadium on {proposed_date}.")
        elif partner_at_home and days_apart == 0:  #AC4
            clashes.append(f"Ground-share partner is at home on {proposed_date} (match {other.match_id}).")
        elif partner_at_home and days_apart == 1:  #AC5
            if proposed_kickoff is None or other.kickoff is None:
                clashes.append(f"Match {other.match_id} is the day before or after and the kick-off times are unknown.")
            else:
                ours = datetime.combine(proposed_date, proposed_kickoff)
                theirs = datetime.combine(other.match_date, other.kickoff)
                if abs(ours - theirs) < timedelta(hours=24):
                    clashes.append(f"Match {other.match_id} is less than 24 hours apart at the shared stadium.")

    for event_day in stadium.event_dates:  #AC8
        if abs((event_day - proposed_date).days) <= 1:
            warnings.append(f"Non-football event at the stadium on {event_day}.")

    if clashes:  #AC9AC10
        return CheckResult(CheckStatus.CLASH, clashes + warnings)
    if warnings:
        return CheckResult(CheckStatus.WARNING, warnings)
    return CheckResult(CheckStatus.NO_CLASH, [])