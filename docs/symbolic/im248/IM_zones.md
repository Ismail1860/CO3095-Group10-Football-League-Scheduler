# Ismail-6 `assign_zones`: symbolic execution and concolic testing

Code: `league/results/IM_zones.py`.
Cyclomatic complexity: 9 decisions + 1 = **10** (12 if each `or` is also counted).

## Bounded model

The loop has no fixed limit, so the tree is bounded to a table of **two
teams**, where only the second can be withdrawn. The first team is then always
in the top places.

| Symbol | Input |
|---|---|
| p, q, r | `promotion`, `playoff`, `relegation` |
| Z | `top_division` |
| W | the second team is withdrawn |
| t | top places: 1 when p = 0 (the champion), otherwise p |

## Symbolic tree

```mermaid
flowchart TD
    D1{"p, q or r < 0?"} -- T --> P1["PC1: rejected, negative"]
    D1 -- F --> D2{"p = 0?"}
    D2 -- T --> A["top zone CHAMPION, t = 1: PC2 to PC6"]
    D2 -- F --> D3{"Z?"}
    D3 -- T --> B["top zone QUALIFICATION, t = p: PC7 to PC12"]
    D3 -- F --> C["top zone PROMOTION, t = p: PC13 to PC18"]
```

A, B and C each continue with the same subtree for the second team:

```mermaid
flowchart TD
    D4{"t + q + r > 2?"} -- T --> X["rejected, overlap"]
    D4 -- F --> D6{"W?"}
    D6 -- T --> R1["RELEGATION, withdrawn"]
    D6 -- F --> D7{"2 <= t?"}
    D7 -- T --> T2["top zone"]
    D7 -- F --> D8{"2 <= t + q?"}
    D8 -- T --> PO["PLAYOFF"]
    D8 -- F --> D9{"2 > 2 - r?"}
    D9 -- T --> R2["RELEGATION, bottom places"]
    D9 -- F --> S["SAFE"]
```

## Path conditions

Let `N` = p ≥ 0 ∧ q ≥ 0 ∧ r ≥ 0, and `F` = N ∧ t + q + r ≤ 2 (the zones fit).
The zone shown is the second team's.

| Condition on the second team | Zone | p = 0 | p > 0 ∧ Z | p > 0 ∧ ¬Z |
|---|---|---|---|---|
| N ∧ t + q + r > 2 | rejected (AC1) | PC2 | PC7 | PC13 |
| F ∧ W | RELEGATION (AC7) | PC3 | PC8 | PC14 |
| F ∧ ¬W ∧ t ≥ 2 | top zone (AC2, AC8) | infeasible | PC9 | PC15 |
| F ∧ ¬W ∧ t < 2 ∧ t + q ≥ 2 | PLAYOFF (AC3) | PC4 | PC10 | PC16 |
| F ∧ ¬W ∧ t + q < 2 ∧ r > 0 | RELEGATION (AC4) | PC5 | PC11 | PC17 |
| F ∧ ¬W ∧ t + q < 2 ∧ r = 0 | SAFE (AC5) | PC6 | PC12 | PC18 |

With PC1 (p < 0 ∨ q < 0 ∨ r < 0, rejected) there are 18 feasible paths.

Infeasible: with p = 0 there is one top place (t = 1), so the second team
cannot be in it. This is AC6, "the top position is CHAMPION only".

AC7's "zone shrinks by one" has no decision of its own. Ismail-3 sorts withdrawn
teams to the bottom, so each one already takes one of the bottom `relegation`
places. D6 is still needed when more teams withdraw than there are places.

AC9 has no decision: the zones are worked out again on every call.

## Concolic runs

Seed: p = -1, q = 0, r = 0, Z = True, W = True. Each run negates the last
constraint whose other side has not been explored. Inputs that the kept
constraints do not mention go back to their seed value.

| Run | Constraint negated | p, q, r | Z | W | Path |
|---|---|---|---|---|---|
| 1 | seed | -1, 0, 0 | True | True | PC1 |
| 2 | p < 0 | 0, 0, 0 | True | True | PC3 |
| 3 | W | 0, 0, 0 | True | False | PC6 |
| 4 | ¬(2 > 2 - r) | 0, 0, 1 | True | False | PC5 |
| 5 | ¬(2 ≤ t + q) | 0, 1, 0 | True | False | PC4 |
| 6 | ¬(t + q + r > 2) | 0, 2, 0 | True | True | PC2 |
| 7 | p = 0 | 1, 0, 0 | True | True | PC8 |
| 8 | W | 1, 0, 0 | True | False | PC12 |
| 9 | ¬(2 > 2 - r) | 1, 0, 1 | True | False | PC11 |
| 10 | ¬(2 ≤ t + q) | 1, 1, 0 | True | False | PC10 |
| 11 | ¬(2 ≤ t) | 2, 0, 0 | True | False | PC9 |
| 12 | ¬(t + q + r > 2) | 3, 0, 0 | True | True | PC7 |
| 13 | Z | 1, 0, 0 | False | True | PC14 |
| 14 to 18 | as runs 8 to 12 | as runs 8 to 12 | False | as runs 8 to 12 | PC18, PC17, PC16, PC15, PC13 |

18 runs cover all 18 feasible paths, and no constraint is left to negate.
