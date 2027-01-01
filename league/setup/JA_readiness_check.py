from datetime import date

from league.constants import CheckStatus, LeagueFormat, TeamStatus
from league.models import League, CheckResult
from league.setup.JA_validate_squad import validate_squad


def check_readiness(
    league: League,
    today: date,
) -> CheckResult:
    failures = []
    warnings = []
    active_count = 0

    for team in league.teams:
        if team.status == TeamStatus.ACTIVE:
            active_count = active_count + 1
        if team.status == TeamStatus.ACTIVE and team.stadium_id is None:
            failures.append("team is missing stadiums")
        if team.ground_share_partner_id is not None:
            warnings.append("there are ground share pairs")

        squad = []
        other_ids = []
        for player in league.players:
            if player.team_id == team.team_id:
                squad.append(player)
            else:
                other_ids.append(player.player_id)
        squad_errors = validate_squad(squad, team.team_id, other_ids,
                                      league.registration_deadline,
                                      league.transfer_window_start, league.transfer_window_end, today)
        if len(squad_errors) > 0:
            failures.append("squad is invalid")

    if active_count < 4:
        failures.append("there are less than 4 active teams")
    if active_count % 2 == 1:
        warnings.append("team is odd number")

    if len(league.matches) > 0:
        failures.append("fixtures already exist")

    start = league.season_start
    end = league.season_end
    if start is None or end is None or end <= start:
        failures.append("season dates are invalid")
    else:
        rounds = active_count - 1
        if active_count % 2 == 1:
            rounds = active_count
        if league.fmt == LeagueFormat.DOUBLE:
            rounds = rounds * 2
        if (end - start).days // 7 < rounds:
            failures.append("not enough weekends")

        for team in league.teams:
            for ground in league.stadiums:
                if ground.stadium_id == team.stadium_id:
                    for day in ground.unavailable_dates:
                        if start <= day and day <= end:
                            warnings.append("stadium unavailable")

    if len(league.derby_pairs) == 0:
        warnings.append("no derbies found")

    status = CheckStatus.READY
    if len(warnings) > 0:
        status = CheckStatus.READY_WITH_WARNINGS
    if len(failures) > 0:
        status = CheckStatus.NOT_READY
    return CheckResult(status, failures + warnings)
