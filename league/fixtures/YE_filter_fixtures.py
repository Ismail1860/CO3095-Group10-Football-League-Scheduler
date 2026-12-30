"""Yousef-9: Search and filter fixtures (owner: Yousef Rwis).

Filter fixtures by team, round, date range and venue.
Return sorted results, limited to 50 matches.
"""

from datetime import date, time
from typing import Dict, List, Optional, Tuple

from league.constants import VenueFilter, MatchStatus, FILTER_LIMIT
from league.models import Match


def filter_fixtures(
    fixtures: List[Match],
    team_names: Dict[str, str],
    total_rounds: int,
    team: Optional[str] = None,
    round_no: Optional[int] = None,
    date_from: Optional[date] = None,
    date_to: Optional[date] = None,
    venue: str = VenueFilter.ANY,
    include_postponed: bool = False,
) -> Tuple[List[Match], bool, List[str]]:
    """Yousef-9: Filter fixtures using optional search criteria.

    Acceptance criteria:
    1. Reject unknown team names.
    2. Reject rounds outside the valid range.
    3. Reject reversed date ranges.
    4. Reject invalid venue filters.
    5. Require a team for home/away filtering.
    6. Apply only supplied filters.
    7. Exclude postponed matches by default.
    8. Sort by date, kick-off and home team.
    9. Return an empty list when nothing matches.
    10. Limit results to 50 and report truncation.
    """

    errors = []

    # Validate venue filter.
    if venue not in VenueFilter.FIXTURE_FILTERS:
        errors.append(
            "Venue must be home, away or any"
        )

    # Validate round number.
    if round_no is not None:
        if (
            not isinstance(round_no, int)
            or isinstance(round_no, bool)
            or round_no < 1
            or round_no > total_rounds
        ):
            errors.append(
                f"Round must be between 1 and {total_rounds}"
            )

    # Validate date range.
    if (
        date_from is not None
        and date_to is not None
        and date_from > date_to
    ):
        errors.append(
            "Start date cannot be after end date"
        )

    # Validate team name.
    matching_team_ids = set()

    if team is not None:
        matching_team_ids = {
            team_id
            for team_id, name in team_names.items()
            if name.casefold() == team.casefold()
        }

        if not matching_team_ids:
            errors.append(
                f"Unknown team name: {team}"
            )

    # Home/away filters require a team.
    if (
        venue in (VenueFilter.HOME, VenueFilter.AWAY)
        and team is None
    ):
        errors.append(
            "Home or away filtering requires a team"
        )

    if errors:
        return [], False, errors

    matching = []

    # Apply filters.
    for match in fixtures:

        # Exclude postponed matches by default.
        if (
            not include_postponed
            and match.status == MatchStatus.POSTPONED
        ):
            continue

        # Filter by round.
        if (
            round_no is not None
            and match.round_no != round_no
        ):
            continue

        # Filter by date range.
        if date_from is not None:
            if (
                match.match_date is None
                or match.match_date < date_from
            ):
                continue

        if date_to is not None:
            if (
                match.match_date is None
                or match.match_date > date_to
            ):
                continue

        # Filter by team and venue.
        if team is not None:

            home_match = (
                match.home_team_id in matching_team_ids
            )

            away_match = (
                match.away_team_id in matching_team_ids
            )

            if venue == VenueFilter.HOME:
                if not home_match:
                    continue

            elif venue == VenueFilter.AWAY:
                if not away_match:
                    continue

            else:
                if not (home_match or away_match):
                    continue

        matching.append(match)

    # Sort by date, kick-off time and home team.
    matching.sort(
        key=lambda match: (
            match.match_date or date.max,
            match.kickoff or time.max,
            team_names.get(
                match.home_team_id,
                match.home_team_id
            ).casefold(),
        )
    )

    # Limit results.
    truncated = len(matching) > FILTER_LIMIT

    return matching[:FILTER_LIMIT], truncated, []