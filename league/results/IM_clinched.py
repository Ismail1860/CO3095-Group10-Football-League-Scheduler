"""Ismail-9: Has the title or relegation been decided? (owner: Ismail Mahomed).

Decide whether a team has mathematically won the title, been relegated or is
safe, and how many points it needs.
"""

from typing import Dict, List, Optional, Tuple

from league.constants import ClinchStatus, ClinchTarget
from league.models import TableRow


def check_clinched(
    team_id: str,
    sorted_rows: List[TableRow],
    games_left: Dict[str, int],
    win_pts: int,
    relegation_places: int,
    target: str,
) -> Tuple[Optional[str], int, List[str]]:
    """Ismail-9: Has the title or relegation been decided?.

    User story:
        As a supporter, I want to know when a team has mathematically won the
        league or been relegated, so that it can be confirmed as soon as nobody
        can catch them.

    Acceptance criteria:
        1) Reject an unknown team.
        2) Max possible points = current points + games left × points for a
           win.
        3) CHAMPION if the leader's points exceed every other team's maximum.
        4) If the leader's points equal a rival's maximum, CHAMPION only if the
           rival can't overtake on goal difference this season.
        5) Otherwise NOT_DECIDED for the title.
        6) RELEGATED if the team's maximum is below the points of the team just
           above the relegation zone.
        7) If the team's maximum equals that team's points, decide on goal
           difference as above.
        8) SAFE if the team's points exceed the maximum of every team in the
           relegation zone.
        9) Point deductions are included in current points.
        10) Withdrawn teams are excluded.
        11) If any matches are postponed with no date, still count them as
            games left.
        12) Return status and the number of points needed to secure the
            outcome.

    Note: an acceptance-criterion wording change is pending (OQ-26). Re-sync
    this docstring when docs/user_stories.csv is updated.

    Args:
        team_id: team being checked.
        sorted_rows: current table in order.
        games_left: team ID -> games left, including undated postponements
            (AC11).
        win_pts: points for a win (AC2).
        relegation_places: size of the relegation zone.
        target: ClinchTarget.TITLE or ClinchTarget.RELEGATION.

    Returns:
        (ClinchStatus value, points needed to secure the outcome, errors).
        Points needed is 0 once the outcome is decided; otherwise it is the
        points the team needs to pass every team that could still catch it
        (title) or finish below it (relegation). A team "cannot overtake on
        goal difference" only when both teams have no games left and the
        team ahead has the better goal difference.
    """
    rows = {row.team_id: row for row in sorted_rows}
    team = rows.get(team_id)
    if team is None:  # AC1
        return None, 0, ["Unknown team: %s." % team_id]
    if target not in ClinchTarget.ALL:
        return None, 0, ["The target must be title or relegation."]
    if team.withdrawn:  # AC10
        return None, 0, ["%s has withdrawn, so it is not checked." % team_id]

    active = [row for row in sorted_rows if not row.withdrawn]  # AC10
    others = [row for row in active if row.team_id != team_id]

    def most(row: TableRow) -> int:
        # AC2. Points already include deductions (AC9), and games left
        # include undated postponed matches (AC11).
        return row.points + games_left.get(row.team_id, 0) * win_pts

    if target == ClinchTarget.TITLE:
        rivals = others
    else:
        if relegation_places < 0 or relegation_places >= len(active):
            return None, 0, ["The relegation places do not fit the table."]
        above_zone = active[len(active) - relegation_places - 1]
        if most(team) < above_zone.points:  # AC6
            return ClinchStatus.RELEGATED, 0, []
        if most(team) == above_zone.points and locked(  # AC7
                above_zone, team, games_left):
            return ClinchStatus.RELEGATED, 0, []
        # AC8: the teams that must finish below this one. For a team above
        # the zone these are exactly the teams in the zone.
        rivals = others[len(others) - relegation_places:]

    needed = 0
    for rival in rivals:
        if most(rival) > team.points or (  # AC3, AC5, AC8
                most(rival) == team.points
                and not locked(team, rival, games_left)):  # AC4
            needed = max(needed, most(rival) + 1 - team.points)
    if needed == 0:
        if target == ClinchTarget.TITLE:
            return ClinchStatus.CHAMPION, 0, []  # AC3-4
        return ClinchStatus.SAFE, 0, []  # AC8
    return ClinchStatus.NOT_DECIDED, needed, []  # AC5, AC12


def locked(ahead: TableRow, behind: TableRow,
           games_left: Dict[str, int]) -> bool:
    """locked (Ismail-9 helper).

    Helper, not a user story function (exempt from the complexity rule).

    Args:
        ahead: the team in front on points.
        behind: the team level with it.
        games_left: team ID -> games left.

    Returns:
        True when behind can no longer overtake ahead on goal difference
        this season (AC4, AC7): neither has a game left and ahead's goal
        difference is better.
    """
    return (games_left.get(ahead.team_id, 0) == 0
            and games_left.get(behind.team_id, 0) == 0
            and ahead.goal_difference > behind.goal_difference)
