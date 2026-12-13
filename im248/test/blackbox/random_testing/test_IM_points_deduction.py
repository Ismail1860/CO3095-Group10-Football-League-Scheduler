# Technique: Random testing
# Tool(s): pytest, coverage.py, random (seeded so every run is the same)
# Owner: Ismail Mahomed
# Function under test: process_deduction (Ismail-5)

import copy
import random

from league.constants import DeductionAction, DeductionStatus
from league.models import PointsDeduction, TableRow, Team
from league.results.IM_points_deduction import process_deduction
from league.results.IM_update_records import rebuild_table

APPLY, REVERSE = DeductionAction.APPLY, DeductionAction.REVERSE
ACTIVE = DeductionStatus.ACTIVE
SUSPENDED = DeductionStatus.SUSPENDED
REVERSED = DeductionStatus.REVERSED


def row(**values):
    return TableRow("T001", "Ashford", **values)


def deduction(deduction_id, status=ACTIVE, team_id="T001", points=5):
    return PointsDeduction(deduction_id, team_id, points, "Late accounts",
                           status)


def assert_rejected(outcome, word):
    """No ID is returned and the single error mentions the cause."""
    deduction_id, errors = outcome
    assert deduction_id is None
    assert len(errors) == 1
    assert word in errors[0].lower()


# Ismail-5 AC1-11 | Random testing
# Input: 300 random seasons of 30 random apply and reverse calls for 3 teams,
# with random points (-2 to 33), reasons, suspensions and IDs
# Expected:
#   - a rejected call changes nothing
#   - an accepted apply adds exactly one deduction, with the next ID
#   - an accepted reverse only changes that deduction, to REVERSED
#   - no reverse is accepted for a deduction already REVERSED
#   - the rebuilt table takes off exactly the ACTIVE deductions
def test_random_sequences():
    rng = random.Random(3095)
    teams = [Team("T%03d" % n, "Team %d" % n, "AAA") for n in range(3)]
    for _ in range(300):
        deductions = []
        for _ in range(30):
            team = rng.choice(teams + [None])
            team_row = None if team is None else TableRow(
                team.team_id, team.name, withdrawn=rng.random() < 0.1)
            before = copy.deepcopy(deductions)
            action = rng.choice([APPLY, REVERSE, REVERSE, "other"])
            chosen = "D%03d" % rng.randint(1, len(deductions) + 1)
            target = next((d for d in before if d.deduction_id == chosen), None)
            deduction_id, errors = process_deduction(
                action, team_row, deductions, rng.randint(-2, 33),
                rng.choice(["Crowd", "", None]), rng.random() < 0.3,
                rng.choice([chosen, None]))
            if deduction_id is None:
                assert errors != []
                assert deductions == before
            elif action == APPLY:
                assert errors == []
                assert deductions[:-1] == before
                assert deduction_id == "D%03d" % len(deductions)
                assert 1 <= deductions[-1].points <= 30
                assert not team_row.withdrawn
            else:
                assert errors == [] and deduction_id == chosen
                assert target.status != REVERSED
                assert target.team_id == team_row.team_id
                changed = [d for d, old in zip(deductions, before) if d != old]
                assert [(d.deduction_id, d.status) for d in changed] == [
                    (chosen, REVERSED)]
        table = rebuild_table(teams, [], deductions, 3, 1, 0)
        for table_row in table:
            assert table_row.points == -sum(
                d.points for d in deductions
                if d.team_id == table_row.team_id and d.status == ACTIVE)
