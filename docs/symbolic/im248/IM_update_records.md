# Ismail-2 `update_team_records`: symbolic execution and concolic testing

Code: `league/results/IM_update_records.py`. The helper `rebuild_table` is covered at the end.
Cyclomatic complexity: 9 decisions + 1 = **10** (11 if the `or` is also counted).

## Symbols

| Symbol | Input |
|---|---|
| RH, RA | `home_row`, `away_row` |
| EH, EA | `home_row.expunged`, `away_row.expunged` |
| P | `previous_result` |
| K, H, A | type, home goals and away goals of `result` |
| KP, HP, AP | type, home goals and away goals of `previous_result` |
| w, d, l | `win_pts`, `draw_pts`, `loss_pts` |

## Symbolic tree

```mermaid
flowchart TD
    D1{"RH = None?"} -- T --> D2a{"RA = None?"}
    D2a -- T --> P1["PC1: two errors"]
    D2a -- F --> P2["PC2: home error"]
    D1 -- F --> D2b{"RA = None?"}
    D2b -- T --> P3["PC3: away error"]
    D2b -- F --> D4{"EH or EA?"}
    D4 -- T --> P4["PC4: ignored, no change"]
    D4 -- F --> D5{"P given?"}
    D5 -- F --> N["Outcome of the new result, sign +1"]
    D5 -- T --> O["Outcome of the previous result, sign -1"]
    O -- "each of its 4 outcomes" --> N2["Outcome of the new result, sign +1"]
    N --> P5["PC5 to PC8"]
    N2 --> P9["PC9 to PC24"]
```

Each "Outcome" box is the same subtree, run once per pass of the loop:

```mermaid
flowchart TD
    D7{"type = BOTH_FORFEIT?"} -- T --> B["BF: a loss each, 0 points"]
    D7 -- F --> D8{"home goals > away goals?"}
    D8 -- T --> HW["HW: home + w, away + l"]
    D8 -- F --> D9{"home goals < away goals?"}
    D9 -- T --> AW["AW: home + l, away + w"]
    D9 -- F --> DR["DR: both + d"]
```

## Path conditions

Let `V` = RH exists ∧ RA exists ∧ ¬EH ∧ ¬EA. The four outcome conditions on (K, H, A) are:

| Name | Condition | Solution |
|---|---|---|
| BF | K = BOTH_FORFEIT | 0-0, BOTH_FORFEIT |
| HW | K ≠ BOTH_FORFEIT ∧ H > A | 1-0 |
| AW | K ≠ BOTH_FORFEIT ∧ H < A | 0-1 |
| DR | K ≠ BOTH_FORFEIT ∧ H = A | 0-0 |

`BFp`, `HWp`, `AWp` and `DRp` are the same conditions on (KP, HP, AP).

| Path | Path condition | Change in home points | Change in away points |
|---|---|---|---|
| PC1 | RH = None ∧ RA = None | none (2 errors) | none |
| PC2 | RH = None ∧ RA exists | none (1 error) | none |
| PC3 | RH exists ∧ RA = None | none (1 error) | none |
| PC4 | RH exists ∧ RA exists ∧ (EH ∨ EA) | none (ignored) | none |
| PC5 | V ∧ P = None ∧ BF | 0 | 0 |
| PC6 | V ∧ P = None ∧ HW | +w | +l |
| PC7 | V ∧ P = None ∧ AW | +l | +w |
| PC8 | V ∧ P = None ∧ DR | +d | +d |
| PC9 to PC12 | V ∧ P given ∧ BFp ∧ (BF, HW, AW, DR) | 0, +w, +l, +d | 0, +l, +w, +d |
| PC13 to PC16 | V ∧ P given ∧ HWp ∧ (BF, HW, AW, DR) | -w, 0, l-w, d-w | -l, 0, w-l, d-l |
| PC17 to PC20 | V ∧ P given ∧ AWp ∧ (BF, HW, AW, DR) | -l, w-l, 0, d-l | -w, l-w, 0, d-w |
| PC21 to PC24 | V ∧ P given ∧ DRp ∧ (BF, HW, AW, DR) | -d, w-d, l-d, 0 | -d, l-d, w-d, 0 |

There are 24 feasible paths: 3 + 1 + 4 + (4 × 4).

Infeasible paths:

- `if errors` cannot be false when a row is None, or true when both rows exist, because `errors` is filled only by the two checks before it. It is therefore not drawn as its own node.
- The loop cannot run 0 times, or more than twice. There is always the new result, plus the previous one if given.

## Concolic runs

Seed: both rows None, both teams expunged, previous and new results both BOTH_FORFEIT 0-0.
Inputs that the kept constraints do not mention go back to their seed value.

| Run | Constraint negated | Concrete input | Path |
|---|---|---|---|
| 1 | seed | RH = None, RA = None | PC1 |
| 2 | RA = None | RH = None, RA exists | PC2 |
| 3 | RH = None | RH exists, RA = None | PC3 |
| 4 | RA = None | both rows exist, both expunged | PC4 |
| 5 | EH ∨ EA | not expunged, previous BF, new BF | PC9 |
| 6 | K = BOTH_FORFEIT | new 0-0 NORMAL | PC12 |
| 7 | ¬(H < A) | new 0-1 | PC11 |
| 8 | ¬(H > A) | new 1-0 | PC10 |
| 9 to 12 | KP = BOTH_FORFEIT | previous 0-0 NORMAL; new BF, DR, AW, HW as in runs 5 to 8 | PC21, PC24, PC23, PC22 |
| 13 to 16 | ¬(HP < AP) | previous 0-1; new BF, DR, AW, HW | PC17, PC20, PC19, PC18 |
| 17 to 20 | ¬(HP > AP) | previous 1-0; new BF, DR, AW, HW | PC13, PC16, PC15, PC14 |
| 21 to 24 | P given | no previous result; new BF, DR, AW, HW | PC5, PC8, PC7, PC6 |

24 runs cover all 24 feasible paths, and no constraint is left to negate.

## Helper `rebuild_table`

Cyclomatic complexity: 5 decisions + 1 = 6 (it is a helper, so the minimum of 10 does not apply).
The loops have no fixed limit, so the tree is cut off at two concrete teams, at most one
match (status S) and at most one deduction (status Q). The call to
`update_team_records` is not expanded again; the match is a 1-0 home win for T001.

```mermaid
flowchart TD
    R2{"a match?"} -- F --> M0["points 0"]
    R2 -- T --> R3{"S = PLAYED?"}
    R3 -- F --> M0
    R3 -- T --> M1["T001 + w, T002 + l"]
    M0 --> R4{"a deduction?"}
    M1 --> R4
    R4 -- F --> E["no deduction"]
    R4 -- T --> R5{"team found and Q = ACTIVE?"}
    R5 -- F --> E
    R5 -- T --> X["points - 5, points_deducted + 5"]
```

| Path and run | Match | Deduction | Points of T001 (w = 4) |
|---|---|---|---|
| 1 (seed) | none | none | 0 |
| 2 | none | Q = SUSPENDED | 0 |
| 3 | none | Q = ACTIVE | -5 |
| 4 | S = SCHEDULED | none | 0 |
| 5 | S = SCHEDULED | Q = SUSPENDED | 0 |
| 6 | S = SCHEDULED | Q = ACTIVE | -5 |
| 7 | S = PLAYED | none | 4 |
| 8 | S = PLAYED | Q = SUSPENDED | 4 |
| 9 | S = PLAYED | Q = ACTIVE | -1 |

The concolic runs visit the paths in this order. Each run negates the last unexplored
constraint: first "a deduction?", then "Q = ACTIVE", then "a match?", then "S = PLAYED".
