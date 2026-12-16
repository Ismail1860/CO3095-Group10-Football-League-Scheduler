"""Ismail-6: Show promotion, play-off and relegation zones (owner: Ismail Mahomed).

Label every place in a sorted table as champion, promotion or qualification,
play-off, safe or relegation.
"""

from typing import List, Tuple

from league.constants import Zone
from league.models import TableRow


def assign_zones(
    sorted_rows: List[TableRow],
    promotion: int,
    playoff: int,
    relegation: int,
    top_division: bool,
) -> Tuple[List[Tuple[int, str, str]], List[str]]:
    """Ismail-6: Show promotion, play-off and relegation zones.

    User story:
        As a supporter, I want each place in the table labelled as promotion,
        play-off, safe or relegation, so that I can see what each team is
        playing for.

    Acceptance criteria:
        1) Reject if zone sizes overlap or exceed the number of teams.
        2) Positions 1..automatic promotion → PROMOTION.
        3) Next play-off positions → PLAYOFF.
        4) Bottom relegation positions → RELEGATION.
        5) Everyone else → SAFE.
        6) If promotion size is 0, the top position is CHAMPION only.
        7) Withdrawn teams count as relegated and the relegation zone shrinks
           by one.
        8) If the league is top division, promotion zones become
           'qualification' zones.
        9) A team with a points deduction can move zone: recalculated each
           time.
        10) Return position, team and zone for every team.

    Args:
        sorted_rows: table rows in final order.
        promotion: automatic promotion places.
        playoff: play-off places.
        relegation: relegation places.
        top_division: league is the top division (AC8).

    Returns:
        ((position, team ID, Zone value) for every team, errors).
        Withdrawn teams are expected at the bottom, where Ismail-3 puts them.
    """
    if promotion < 0 or playoff < 0 or relegation < 0:  # AC1
        return [], ["A zone size cannot be negative."]

    top_places, top_zone = promotion, Zone.PROMOTION  # AC2
    if promotion == 0:  # AC6
        top_places, top_zone = 1, Zone.CHAMPION
    elif top_division:  # AC8
        top_zone = Zone.QUALIFICATION

    if top_places + playoff + relegation > len(sorted_rows):  # AC1
        return [], ["The zones overlap: there are more places than teams."]

    # AC7: withdrawn teams are at the bottom, so each one already takes one of
    # these relegation places and leaves one fewer for the other teams.
    last_safe = len(sorted_rows) - relegation

    # AC9 needs no check: the zones are worked out again on every call.
    places = []
    for position, row in enumerate(sorted_rows, start=1):
        if row.withdrawn:  # AC7: relegated even if no places are left
            zone = Zone.RELEGATION
        elif position <= top_places:  # AC2, AC6, AC8
            zone = top_zone
        elif position <= top_places + playoff:  # AC3
            zone = Zone.PLAYOFF
        elif position > last_safe:  # AC4
            zone = Zone.RELEGATION
        else:  # AC5
            zone = Zone.SAFE
        places.append((position, row.team_id, zone))  # AC10
    return places, []
