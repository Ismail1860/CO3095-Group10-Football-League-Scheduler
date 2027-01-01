from league.models import Player
def validate_squad(players, team_id, other_team_player_ids, registration_deadline, window_start, window_end, today):
    errors = []
    goalkeepers = 0
    loans = 0
    shirts_seen = []

    if len(players) < 18:  # AC1
        errors.append(("squad contains under 18 players", None))

    if len(players) > 25:  # AC2
        errors.append(("squad contains over 25 players", None))

    for player in players:
        if player.is_goalkeeper:  # AC3
            goalkeepers = goalkeepers + 1

        if player.is_loan:  # AC4
            loans = loans + 1

        if player.shirt_number in shirts_seen:  # AC5
            errors.append(("shirt number currently used", player.player_id))
        shirts_seen.append(player.shirt_number)

        if player.shirt_number < 1 or player.shirt_number > 99:  # AC6
            errors.append(("shirt number must be around 1 to 99", player.player_id))

        age = today.year - player.date_of_birth.year
        if age < 16:  # AC7
            errors.append(("player is under 16", player.player_id))

        if player.player_id in other_team_player_ids:  # AC8
            errors.append(("player is in other team", player.player_id))

    if goalkeepers < 2:  # AC3
        errors.append(("less than 2 goalkeepers", None))

    if loans > 5:  # AC4
        errors.append(("more than 5 loan players", None))

    if registration_deadline is not None and today > registration_deadline:  # AC9
        if window_start is None or window_end is None or today < window_start or today > window_end:
            errors.append(("registration is closed outside the transfer window", None))

    return errors  # AC10
