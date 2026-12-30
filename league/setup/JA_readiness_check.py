from datetime import date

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
        if team.status == "ACTIVE":
            active_count = active_count + 1
        if team.status == "ACTIVE" and team.stadium is None:
            failures.append("team is missing stadiums")
        if team.partner is not None:
            warnings.append("there are ground share pairs")

        other_ids = []
        for other in league.teams:
            if other.team_id != team.team_id:
                for player in other.players:
                    other_ids.append(player.id)
        squad_errors = validate_squad(team.players, team.team_id, other_ids,
                                      league.registration_deadline,
                                      league.transfer_window_start, league.transfer_window_end, today)
        if len(squad_errors) > 0:
            failures.append("squad is invalid")

    if active_count < 4:
        failures.append("there are less than 4 active teams")

    if active_count % 2 == 1:
        warnings.append("team is odd number")

    if len(league.fixtures) > 0:
        failures.append("fixtures already exist")

    start = league.season_start
    end = league.season_end
    if start is None or end is None or end <= start:
        failures.append("season dates are invalid")
    else:
        rounds = active_count - 1
        if active_count % 2 == 1:
            rounds = active_count
        if league.fmt == "double":
            rounds = rounds * 2
        if (end - start).days // 7 < rounds:
            failures.append("not enough weekends")

        for team in league.teams:
            if team.stadium is not None:
                for day in team.stadium.unavailable_dates:
                    if start <= day and day <= end:
                        warnings.append("stadium unavailable")

    if len(league.derby_pairs) == 0:
        warnings.append("no derbies found")

    status = "READY"
    if len(warnings) > 0:
        status = "READY_WITH_WARNINGS"
    if len(failures) > 0:
        status = "NOT_READY"
    return CheckResult(status, failures + warnings)
