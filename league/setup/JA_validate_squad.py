
from datetime import date
from typing import List, Optional, Tuple

from league.models import Player


def validate_squad(
    players: List[Player],
    team_id: str,
    other_team_player_ids: List[str],
    registration_deadline: Optional[date],
    window_start: Optional[date],
    window_end: Optional[date],
    today: date,
) -> List[Tuple[str, Optional[str]]]:

    errors = []
    goalkeepers = 0
    loans = 0
    shirts_seen = []

    if len(players) < 18:
        errors.append(("squad contains under 18 players", None))

    if len(players) > 25:
        errors.append(("squad contains over 25 players", None))

    for player in players:
        if player.position == "GK":
            goalkeepers = goalkeepers + 1

        if player.on_loan:
            loans = loans + 1

        if player.shirt_number in shirts_seen:
            errors.append(("shirt number currently used", player.id))
        shirts_seen.append(player.shirt_number)

        if player.shirt_number < 1 or player.shirt_number > 99:  # AC6
            errors.append(("shirt number must be around 1 to 99", player.id))

        age = today.year - player.date_of_birth.year
        if age < 16:
            errors.append(("player is under 16", player.id))

        if player.id in other_team_player_ids:
            errors.append(("player is in other team", player.id))

    if goalkeepers < 2:
        errors.append(("less than 2 goalkeepers", None))

    if loans > 5:
        errors.append(("more than 5 loan players", None))

    if registration_deadline is not None and today > registration_deadline:  # AC9
        if window_start is None or window_end is None or today < window_start or today > window_end:
            errors.append(("registration is closed outside the transfer window", None))

    return errors