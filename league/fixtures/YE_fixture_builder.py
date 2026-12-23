"""Fixture-generation helper (owner: Yousef Rwis).

Build a complete fixture schedule using the existing Yousef user stories.

This helper is reused by Yousef-8 when fixtures must be regenerated.
"""

from datetime import date
from typing import List, Tuple

from league.constants import (
    CheckStatus,
    LeagueFormat,
    TeamStatus,
)
from league.models import League, Match

from league.fixtures.YE_round_robin import generate_pairings
from league.fixtures.YE_home_away import assign_home_away
from league.fixtures.YE_mirror_season import mirror_second_half
from league.fixtures.YE_derby_spacing import space_derbies
from league.fixtures.YE_assign_dates import assign_round_dates
from league.fixtures.YE_kickoff_times import assign_kickoff
from league.fixtures.YE_validate_fixtures import validate_fixtures


def generate_fixture_list(
    league: League,
    today: date,
) -> Tuple[bool, List[str]]:
    """Generate and validate a complete fixture list.

    Pipeline:
        Yousef-1: Generate round-robin pairings
        Yousef-2: Assign home and away
        Yousef-3: Mirror the second half
        Yousef-5: Space out derbies
        Yousef-4: Assign round dates
        Yousef-6: Assign kick-off times
        Yousef-7: Validate fixtures

    Existing league fixtures are only replaced after successful
    generation and validation.
    """

    errors = []
    warnings = []

    # Validate season settings.
    if league.season_start is None or league.season_end is None:
        return False, ["Season dates are missing"]

    if today >= league.season_start:
        return False, ["Cannot generate fixtures after season starts"]

    if league.fmt not in LeagueFormat.ALL:
        return False, ["Unknown league format"]

    # Identify active teams.
    active_teams = [
        team for team in league.teams
        if team.status == TeamStatus.ACTIVE
    ]

    team_ids = [team.team_id for team in active_teams]

    if len(team_ids) < 2:
        return False, ["At least two active teams are required"]

    if len(team_ids) != len(set(team_ids)):
        return False, ["Duplicate team IDs"]

    # Find stadiums belonging to active teams.
    stadiums = {
        stadium.stadium_id: stadium
        for stadium in league.stadiums
    }

    team_stadiums = {}

    for team in active_teams:
        if not team.stadium_id:
            return False, [
                f"Team {team.team_id} has no assigned stadium"
            ]

        if team.stadium_id not in stadiums:
            return False, [
                f"Unknown stadium for team {team.team_id}"
            ]

        team_stadiums[team.team_id] = team.stadium_id

    # Identify teams sharing stadiums.
    ground_share_pairs = []

    for i, team_a in enumerate(active_teams):
        for team_b in active_teams[i + 1:]:
            if (
                team_a.stadium_id == team_b.stadium_id
            ):
                ground_share_pairs.append(
                    (team_a.team_id, team_b.team_id)
                )

    # Keep only derby pairs involving active teams.
    active_ids = set(team_ids)

    derby_pairs = [
        pair for pair in league.derby_pairs
        if (
            len(pair) == 2
            and pair[0] in active_ids
            and pair[1] in active_ids
            and pair[0] != pair[1]
        )
    ]

    # Yousef-1: Generate pairings.
    rounds, byes, total_rounds, pair_errors = generate_pairings(
        team_ids,
        [],
        league.fmt,
    )

    if pair_errors:
        return False, pair_errors

    # Yousef-2: Balance home and away games.
    rounds, breaks, home_away_errors = assign_home_away(
        rounds,
        byes,
        ground_share_pairs,
    )

    if home_away_errors:
        return False, home_away_errors

    # Yousef-3: Generate second half if required.
    if league.fmt == LeagueFormat.DOUBLE:
        second_half, second_byes, mirror_errors = (
            mirror_second_half(
                rounds,
                byes,
                league.fmt,
                ground_share_pairs,
            )
        )

        if mirror_errors:
            return False, mirror_errors

        rounds = rounds + second_half
        byes = byes + second_byes

    if len(rounds) != total_rounds:
        return False, [
            "Generated round count does not match expected count"
        ]

    # Yousef-5: Spread out derby fixtures.
    if derby_pairs:
        rounds, byes, failed_derbies, derby_errors = (
            space_derbies(
                rounds,
                byes,
                derby_pairs,
                team_ids,
            )
        )

        if failed_derbies or derby_errors:
            return False, (
                derby_errors or
                [f"Unable to place derbies: {failed_derbies}"]
            )

    # Yousef-4: Assign dates.
    try:
        date_result = assign_round_dates(
            num_rounds=len(rounds),
            start_date=league.season_start,
            end_date=league.season_end,
            blackout_dates=league.blackout_dates,
            stadium_unavailable=[],
        )

    except (ValueError, TypeError) as exc:
        return False, [str(exc)]

    round_dates = date_result["round_dates"]

    if len(round_dates) != len(rounds):
        return False, ["Not every round received a date"]

    warnings.extend(
        str(conflict)
        for conflict in date_result["stadium_conflicts"]
    )

    # Construct each Match object.
    fixtures = []
    recorded_byes = []
    match_number = 1

    derby_keys = {
        tuple(sorted(pair))
        for pair in derby_pairs
    }

    for index, round_matches in enumerate(rounds):
        round_no = index + 1
        match_date = round_dates[index]

        if index < len(byes) and byes[index] is not None:
            recorded_byes.append(
                (round_no, byes[index])
            )

        for home, away in round_matches:
            stadium_id = team_stadiums[home]
            stadium = stadiums[stadium_id]

            is_derby = (
                tuple(sorted((home, away))) in derby_keys
            )

            # Yousef-6: Assign kick-off time.
            kickoff, kickoff_errors = assign_kickoff(
                match_date=match_date,
                is_derby=is_derby,
                capacity=stadium.capacity,
                tv_slot=None,
                played_previous_sunday=False,
                is_final_round=(
                    index == len(rounds) - 1
                ),
                ground_share_match_same_day=False,
            )

            if kickoff_errors:
                errors.extend(kickoff_errors)
                continue

            fixture = Match(
                match_id=f"M{match_number:04d}",
                round_no=round_no,
                home_team_id=home,
                away_team_id=away,
                stadium_id=stadium_id,
                match_date=match_date,
                kickoff=kickoff,
            )

            fixtures.append(fixture)
            match_number += 1

    if errors:
        return False, errors

    # Yousef-7: Validate the complete schedule.
    result = validate_fixtures(
        fixtures=fixtures,
        team_ids=team_ids,
        fmt=league.fmt,
        season_start=league.season_start,
        season_end=league.season_end,
        byes=recorded_byes,
        derby_pairs=derby_pairs,
    )

    if result.status == CheckStatus.INVALID:
        return False, result.messages

    # Only replace the original schedule after validation succeeds.
    league.matches = fixtures
    league.byes = recorded_byes
    league.generated_team_ids = list(team_ids)

    messages = [
        f"Successfully generated {len(fixtures)} fixtures",
        f"Scheduled across {len(rounds)} rounds",
    ]

    messages.extend(warnings)
    messages.extend(result.messages)

    return True, messages