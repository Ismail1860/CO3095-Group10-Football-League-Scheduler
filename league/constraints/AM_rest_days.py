"""Anay-2: Check rest days between matches (owner: Anay Makan).

Check that both teams get enough rest before and after a proposed match,
reporting each team separately.
"""

from datetime import date, datetime, time
from typing import Dict, List, Optional

from league.constants import (
    EVENING_FROM,
    MatchStatus,
    REST_EVENING_HOURS,
    REST_MIN_HOURS,
    CheckStatus,
)
from league.models import CheckResult, CupRound, Match

DEFAULT_KICKOFF = time(15, 0)
IGNORED_STATUSES = {MatchStatus.POSTPONED, MatchStatus.CANCELLED}


def check_rest_days(
    home_id: str,
    away_id: str,
    team_ids: List[str],
    proposed_date: date,
    kickoff: time,
    fixtures: List[Match],
    cup_rounds: List[CupRound],
    exclude_match_id: Optional[str] = None,
) -> Dict[str, CheckResult]:
    """Anay-2: Check rest days between matches.

    User story:
        As the fixture secretary, I want to check that both teams get at least
        48 hours between games (more after an evening kick-off), so that
        players get fair recovery time.

    Acceptance criteria:
        1) Reject if either team does not exist.
        2) Find each team's nearest match before and after the proposed date.
        3) Fail if any gap is under 48 hours.
        4) Fail if the gap is under 72 hours after an evening (19:45) kick-off.
        5) Warn if the gap is under 72 hours otherwise.
        6) Fail if a team has a cup match within 48 hours.
        7) Ignore postponed or cancelled matches.
        8) Check both teams and report each team separately.
        9) If no previous or next match exists, treat that side as OK.

    Args:
        home_id: home team ID.
        away_id: away team ID.
        team_ids: known team IDs (AC1).
        proposed_date: proposed match date.
        kickoff: proposed kick-off.
        fixtures: all league matches.
        cup_rounds: cup rounds (AC6).
        exclude_match_id: match being moved, ignored when searching (suggested,
            not in the acceptance criteria).

    Returns:
        team ID -> CheckResult with status OK, WARNING or FAIL. If a team is
        unknown, the dict holds that ID with FAIL and the reason.
    """
    known_teams = set(team_ids)
    proposed_start = datetime.combine(proposed_date, kickoff)
    results: Dict[str, CheckResult] = {}

    for team_id in (home_id, away_id):  # each team is checked separately (AC8)

        #AC1 if the team doesnt exist then to reject
        if team_id not in known_teams:
            results[team_id] = CheckResult(CheckStatus.FAIL, [f"Team {team_id} does not exist."])
            continue

        #AC2 what the teams matches are before and after, for the proposed match
        prev_start = None
        prev_kickoff = None
        next_start = None
        for match in fixtures:
            if match.match_id == exclude_match_id:
                continue
            if match.status in IGNORED_STATUSES:  #AC7 ignore postponed or cancelled matches
                continue
            if team_id not in (match.home_team_id, match.away_team_id):
                continue
            if match.match_date is None:
                continue
            match_kickoff = match.kickoff if match.kickoff is not None else DEFAULT_KICKOFF
            start = datetime.combine(match.match_date, match_kickoff)
            if start <= proposed_start:
                if prev_start is None or start > prev_start:
                    prev_start = start
                    prev_kickoff = match_kickoff
            elif next_start is None or start < next_start:
                next_start = start

        #ac9, treated with okay
        gaps = []
        if prev_start is not None:
            hours = (proposed_start - prev_start).total_seconds() / 3600
            gaps.append((hours, prev_kickoff, "since the previous match"))
        if next_start is not None:
            hours = (next_start - proposed_start).total_seconds() / 3600
            gaps.append((hours, kickoff, "before the next match"))

        fails: List[str] = []
        warnings: List[str] = []

        #AC3 4 5 hours, earlier kickoff and label
        for hours, earlier_kickoff, label in gaps:
            if hours < REST_MIN_HOURS:  #AC3 below 48 hours fails
                fails.append(f"Only {hours:.0f} hours {label}.")
            elif hours < REST_EVENING_HOURS and earlier_kickoff >= EVENING_FROM:  #AC4: below 72 and evening fails
                fails.append(f"Only {hours:.0f} hours {label} after an evening kick-off.")
            elif hours < REST_EVENING_HOURS:  #AC5 72 hours below is warning
                warnings.append(f"Only {hours:.0f} hours {label}.")

        #AC6 cup within 48 hours is fail
        for cup in cup_rounds:
            if team_id in cup.team_ids and team_id not in cup.eliminated_team_ids:
                if abs((cup.cup_date - proposed_date).days) <= 1:
                    fails.append(f"Cup match ({cup.name}) on {cup.cup_date} is within 48 hours.")

        #AC8 if each team is not seperate than a fail
        if fails:
            results[team_id] = CheckResult(CheckStatus.FAIL, fails + warnings)
        elif warnings:
            results[team_id] = CheckResult(CheckStatus.WARNING, warnings)
        else:
            results[team_id] = CheckResult(CheckStatus.OK, [])


    return results