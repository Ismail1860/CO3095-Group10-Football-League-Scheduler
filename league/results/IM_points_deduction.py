"""Ismail-5: Apply or reverse a points deduction (owner: Ismail Mahomed).

Apply a points deduction to a team, or reverse one after a successful appeal.
"""

from typing import List, Optional, Tuple

from league.constants import MAX_DEDUCTION, DeductionAction, DeductionStatus
from league.models import PointsDeduction, TableRow


def process_deduction(
    action: str,
    row: Optional[TableRow],
    deductions: List[PointsDeduction],
    points: int = 0,
    reason: Optional[str] = None,
    suspended: bool = False,
    deduction_id: Optional[str] = None,
) -> Tuple[Optional[str], List[str]]:
    """Ismail-5: Apply or reverse a points deduction.

    User story:
        As a league admin, I want to deduct points from a team (and reverse it
        if an appeal succeeds), so that sanctions show up correctly in the
        table.

    Acceptance criteria:
        1) Reject an unknown team.
        2) Reject a deduction of 0.
        3) Reject a deduction greater than 30.
        4) A reason is required.
        5) Allow a deduction before the season starts (team starts negative).
        6) Allow the total to go negative.
        7) Reject a deduction for a withdrawn team.
        8) A suspended deduction is recorded but not applied until activated.
        9) Reversing a deduction requires the original deduction ID.
        10) Reject reversing an already reversed deduction.
        11) Trigger a standings recalculation.

    Args:
        action: DeductionAction.APPLY or DeductionAction.REVERSE.
        row: the team's row, or None if the team is unknown.
        deductions: all deductions in the league.
        points: points to deduct (apply).
        reason: reason (apply, AC4).
        suspended: record without applying (AC8).
        deduction_id: deduction to reverse (AC9).

    Returns:
        (the deduction ID applied or reversed, []) on success; (None, errors)
        on rejection. The caller then rebuilds the table (AC11).
        Stops at the first rejection and leaves the list unchanged.
    """
    if row is None:  # AC1
        return None, ["The team is not in the league."]

    if action == DeductionAction.APPLY:
        if row.withdrawn:  # AC7
            return None, ["A withdrawn team cannot be deducted points."]
        if points < 1:  # AC2: 0, or a negative that would add points
            return None, ["A deduction must be at least 1 point."]
        if points > MAX_DEDUCTION:  # AC3
            return None, [f"A deduction cannot be more than {MAX_DEDUCTION} "
                          "points."]
        if reason is None or not reason.strip():  # AC4
            return None, ["A deduction needs a reason."]
        # AC5-6 need no check: the total may start or go below zero.
        status = DeductionStatus.ACTIVE
        if suspended:  # AC8: recorded, but rebuild_table skips it
            status = DeductionStatus.SUSPENDED
        new_id = "D%03d" % (len(deductions) + 1)
        deductions.append(
            PointsDeduction(new_id, row.team_id, points, reason, status))
        return new_id, []

    if action == DeductionAction.REVERSE:
        if deduction_id is None:  # AC9
            return None, ["Reversing needs the original deduction ID."]
        found = None
        for existing in deductions:
            if (existing.deduction_id == deduction_id
                    and existing.team_id == row.team_id):
                found = existing
        if found is None:  # AC9
            return None, [f"There is no deduction {deduction_id} for this "
                          "team."]
        if found.status == DeductionStatus.REVERSED:  # AC10
            return None, [f"Deduction {deduction_id} is already reversed."]
        found.status = DeductionStatus.REVERSED
        return deduction_id, []

    return None, [f"Unknown action '{action}': use apply or reverse."]
