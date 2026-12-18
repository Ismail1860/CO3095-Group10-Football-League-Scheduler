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

        #AC1: if the team does not exist, to reject it
        if team_id not in known_teams:
            results[team_id] = CheckResult(CheckStatus.FAIL, [f"Team {team_id} does not exist."])
            continue

        #AC2: teams matches before and after the propsed match
        prev_start = None
        prev_kickoff = None
        next_start = None
        for match in fixtures:
            if match.match_id == exclude_match_id:
                continue
            if match.status in IGNORED_STATUSES:  #AC7: ignoreing any matches that have been postponed or cancelled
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


        #AC9: treated with an okay
        gaps = []
        if prev_start is not None:
            hours = (proposed_start - prev_start).total_seconds() / 3600
            gaps.append((hours, prev_kickoff, "since the previous match"))
        if next_start is not None:
            hours = (next_start - proposed_start).total_seconds() / 3600

            #AC3, 4 and 5 fal under my 1 user story. Going through hours, earlier_kickoff and label
            #rest min hours is 48. Anything below 48 hours is rejected/ failed
            #AC4 under 72 hours, after an evening kick off will break
            #AC5 under 72 hours is a warning
            #AC6 is a fail if there is a cup match within 48 hours
            #AC8, report each team seperately, if elif, else,
            #fails are a straight fail, only warnings are warning, neither of the latter are just an OK
