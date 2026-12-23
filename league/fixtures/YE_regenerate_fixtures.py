"""Yousef-8: Regenerate fixtures after a pre-season change.

Rebuild fixtures when active teams change, preserving dates where possible
and restoring the previous schedule if regeneration fails.
"""

from copy import deepcopy
from datetime import date
from typing import List, Tuple

from league.constants import CheckStatus, TeamStatus
from league.models import League, LogEntry

from league.fixtures.YE_fixture_builder import generate_fixture_list
from league.fixtures.YE_validate_fixtures import validate_fixtures


def regenerate_fixtures(
    league: League,
    today: date,
    reason: str,
) -> Tuple[bool, List[str]]:
    """Yousef-8: Regenerate fixtures after a pre-season team change.

    Acceptance criteria:
    1. Reject after the season starts.
    2. Reject if active teams have not changed.
    3. Add byes when the new team count is odd.
    4. Remove byes when the new team count is even.
    5. Preserve dates when the round count is unchanged.
    6. Reassign dates when the round count changes.
    7. Remove derby pairs involving removed teams.
    8. Validate the regenerated fixture list.
    9. Restore the previous schedule on failure.
    10. Log successful regeneration with its reason.

    Returns:
        (success, messages)
    """

    # Check season dates.
    if league.season_start is None:
        return False, ["Season start date is missing"]

    # AC1: Reject after the season begins.
    if today >= league.season_start:
        return False, [
            "Cannot regenerate fixtures after the season starts"
        ]

    # Identify currently active teams.
    active_team_ids = [
        team.team_id
        for team in league.teams
        if team.status == TeamStatus.ACTIVE
    ]

    previous_team_ids = list(league.generated_team_ids)

    # AC2: Detect additions and removals.
    if set(active_team_ids) == set(previous_team_ids):
        return False, [
            "No team changes since the last fixture generation"
        ]

    # Safeguard against invalid team lists.
    if len(active_team_ids) < 2:
        return False, [
            "At least two active teams are required"
        ]

    if len(active_team_ids) != len(set(active_team_ids)):
        return False, [
            "Duplicate active team IDs"
        ]

    # Save existing state for rollback.
    previous_matches = deepcopy(league.matches)
    previous_byes = deepcopy(league.byes)
    previous_generated_ids = deepcopy(league.generated_team_ids)
    previous_derbies = deepcopy(league.derby_pairs)
    previous_log = deepcopy(league.log)

    # Record old round dates.
    old_round_dates = {}

    for match in previous_matches:
        if match.match_date is not None:
            old_round_dates.setdefault(
                match.round_no,
                match.match_date
            )

    old_round_count = len({
        match.round_no
        for match in previous_matches
    })

    def restore_previous_state():
        """Restore league scheduling data after failure."""

        league.matches = previous_matches
        league.byes = previous_byes
        league.generated_team_ids = previous_generated_ids
        league.derby_pairs = previous_derbies
        league.log = previous_log

    # AC7: Remove derby pairs involving inactive teams.
    active_set = set(active_team_ids)

    league.derby_pairs = [
        pair
        for pair in league.derby_pairs
        if (
            len(pair) == 2
            and pair[0] in active_set
            and pair[1] in active_set
            and pair[0] != pair[1]
        )
    ]

    try:
        # Rebuild fixtures using the shared generation pipeline.
        success, messages = generate_fixture_list(
            league,
            today,
        )

        if not success:
            restore_previous_state()
            return False, [
                "Fixture regeneration failed"
            ] + messages

        new_round_count = len({
            match.round_no
            for match in league.matches
        })

        # AC5: Preserve old dates if the number of rounds matches.
        if (
            old_round_count == new_round_count
            and all(
                round_no in old_round_dates
                for round_no in range(1, new_round_count + 1)
            )
        ):
            for match in league.matches:
                match.match_date = old_round_dates[
                    match.round_no
                ]

            # Refresh kick-off times to match preserved dates.
            from league.fixtures.YE_kickoff_times import assign_kickoff

            stadiums = {
                stadium.stadium_id: stadium
                for stadium in league.stadiums
            }

            derby_keys = {
                tuple(sorted(pair))
                for pair in league.derby_pairs
            }

            for match in league.matches:
                stadium = stadiums.get(match.stadium_id)

                if stadium is None:
                    restore_previous_state()
                    return False, [
                        "Unknown stadium during regeneration"
                    ]

                kickoff, kickoff_errors = assign_kickoff(
                    match_date=match.match_date,
                    is_derby=tuple(sorted((
                        match.home_team_id,
                        match.away_team_id
                    ))) in derby_keys,
                    capacity=stadium.capacity,
                    tv_slot=None,
                    played_previous_sunday=False,
                    is_final_round=(
                        match.round_no == new_round_count
                    ),
                    ground_share_match_same_day=False,
                )

                if kickoff_errors:
                    restore_previous_state()
                    return False, kickoff_errors

                match.kickoff = kickoff

        # AC6: When the count changes, the generator has
        # already called assign_round_dates().

        # AC8: Validate the rebuilt schedule.
        result = validate_fixtures(
            fixtures=league.matches,
            team_ids=active_team_ids,
            fmt=league.fmt,
            season_start=league.season_start,
            season_end=league.season_end,
            byes=league.byes,
            derby_pairs=league.derby_pairs,
        )

        # AC9: Restore everything if validation fails.
        if result.status == CheckStatus.INVALID:
            restore_previous_state()

            return False, [
                "Regenerated fixtures failed validation"
            ] + result.messages

        # AC3 and AC4: Verify expected bye handling.
        if len(active_team_ids) % 2 == 0 and league.byes:
            restore_previous_state()

            return False, [
                "Even team count must not produce byes"
            ]

        if len(active_team_ids) % 2 == 1 and not league.byes:
            restore_previous_state()

            return False, [
                "Odd team count requires byes"
            ]

        # AC10: Record successful regeneration.
        league.log.append(
            LogEntry(
                on=today,
                source="Yousef-8",
                subject_id=league.name,
                message=(
                    f"Fixtures regenerated: {reason}. "
                    f"Active teams: {len(active_team_ids)}."
                ),
            )
        )

        return True, [
            "Fixtures regenerated successfully",
            f"Active teams: {len(active_team_ids)}",
            f"Rounds: {new_round_count}",
        ] + result.messages

    except Exception as exc:
        # Never leave a partly regenerated fixture list.
        restore_previous_state()

        return False, [
            f"Fixture regeneration failed: {exc}"
        ]