# Ismail-5 `process_deduction`: symbolic execution and concolic testing

Code: `league/results/IM_points_deduction.py`.
Cyclomatic complexity: 13 decisions + 1 = **14** (16 if each `and`/`or` is also counted).

The function only records a deduction, or marks one REVERSED, in the league's
list. The table is changed when the caller runs `rebuild_table` (AC11), which
takes off only ACTIVE deductions. That is how a SUSPENDED deduction is
"recorded but not applied" (AC8), and why no check is needed to let points go
below zero (AC5, AC6).

## Symbols

| Symbol | Input |
|---|---|
| T | `row` (None or a row) |
| W | `row.withdrawn` |
| A | `action` |
| P, R, S | `points`, `reason`, `suspended` |
| I | `deduction_id` |
| J, U, Q | ID, team and status of the deduction in the list |

The search loop (D10) has no fixed limit, so the tree is bounded to a list of
0 or 1 deduction.

## Symbolic tree

```mermaid
flowchart TD
    D1{"T = None?"} -- T --> P1["PC1: rejected, not in the league"]
    D1 -- F --> D2{"A = apply?"}
    D2 -- T --> D3{"W?"}
    D3 -- T --> P2["PC2: rejected, withdrawn"]
    D3 -- F --> D4{"P < 1?"}
    D4 -- T --> P3["PC3: rejected, at least 1"]
    D4 -- F --> D5{"P > 30?"}
    D5 -- T --> P4["PC4: rejected, over 30"]
    D5 -- F --> D6{"R missing or blank?"}
    D6 -- T --> P5["PC5: rejected, reason"]
    D6 -- F --> D7{"S?"}
    D7 -- T --> P6["PC6: recorded SUSPENDED"]
    D7 -- F --> P7["PC7: recorded ACTIVE"]
    D2 -- F --> D8{"A = reverse?"}
    D8 -- F --> P13["PC13: rejected, unknown action"]
    D8 -- T --> D9{"I = None?"}
    D9 -- T --> P8["PC8: rejected, needs the ID"]
    D9 -- F --> D10{"one deduction in the list?"}
    D10 -- F --> P9["PC9: rejected, no deduction"]
    D10 -- T --> D11{"J = I and U = team?"}
    D11 -- F --> P10["PC10: rejected, no deduction"]
    D11 -- T --> D13{"Q = REVERSED?"}
    D13 -- T --> P11["PC11: rejected, already reversed"]
    D13 -- F --> P12["PC12: REVERSED"]
```

D12 ("nothing found") is not drawn as its own node. In the bounded model it is
true exactly when D10 is false or D11 is false.

## Path conditions

Let `V` = T ≠ None ∧ A = apply ∧ ¬W ∧ 1 ≤ P ≤ 30 ∧ R not blank,
and `E` = T ≠ None ∧ A = reverse ∧ I ≠ None.

| Path | Path condition | Solution used | Returns |
|---|---|---|---|
| PC1 | T = None | no row | rejected (AC1) |
| PC2 | T ≠ None ∧ A = apply ∧ W | withdrawn row | rejected (AC7) |
| PC3 | T ≠ None ∧ A = apply ∧ ¬W ∧ P < 1 | P = 0 | rejected (AC2) |
| PC4 | T ≠ None ∧ A = apply ∧ ¬W ∧ P ≥ 1 ∧ P > 30 | P = 31 | rejected (AC3) |
| PC5 | T ≠ None ∧ A = apply ∧ ¬W ∧ 1 ≤ P ≤ 30 ∧ R blank | P = 1, R = None | rejected (AC4) |
| PC6 | V ∧ S | R = "x", S = True | new ID, SUSPENDED (AC8) |
| PC7 | V ∧ ¬S | R = "x", S = False | new ID, ACTIVE (AC5, AC6) |
| PC8 | T ≠ None ∧ A = reverse ∧ I = None | no ID | rejected (AC9) |
| PC9 | E ∧ list empty | I = "D001", [] | rejected (AC9) |
| PC10 | E ∧ one deduction ∧ ¬(J = I ∧ U = team) | J = "D002" | rejected (AC9) |
| PC11 | E ∧ one deduction ∧ J = I ∧ U = team ∧ Q = REVERSED | Q = REVERSED | rejected (AC10) |
| PC12 | E ∧ one deduction ∧ J = I ∧ U = team ∧ Q ≠ REVERSED | Q = ACTIVE | I, now REVERSED (AC9) |
| PC13 | T ≠ None ∧ A ≠ apply ∧ A ≠ reverse | A = "other" | rejected |

All 13 paths of the bounded model are feasible. With longer lists the only new
paths come from running D10 more times. The path_coverage test P13 runs it
twice, with the match on the second deduction.

## Concolic runs

Seed: T = None, A = apply, W = True, P = 0, R = None, S = True, I = None, list =
[D001 of this team, REVERSED]. Each run negates the last constraint whose
other side has not been explored. Inputs that the kept constraints do not
mention go back to their seed value.

| Run | Constraint negated | Concrete input | Path |
|---|---|---|---|
| 1 | seed | T = None | PC1 |
| 2 | T = None | T = a withdrawn row | PC2 |
| 3 | W | W = False | PC3 |
| 4 | P < 1 | P = 1 | PC5 |
| 5 | R blank | R = "x" | PC6 |
| 6 | S | S = False | PC7 |
| 7 | ¬(P > 30) | P = 31 (R back to None) | PC4 |
| 8 | A = apply | A = reverse | PC8 |
| 9 | I = None | I = "D001" | PC11 |
| 10 | Q = REVERSED | Q = ACTIVE | PC12 |
| 11 | J = I ∧ U = team | I = "D002" | PC10 |
| 12 | one deduction | empty list | PC9 |
| 13 | A = reverse | A = "other" | PC13 |

13 runs cover all 13 paths of the bounded model, and no constraint is left to negate.
