# Ismail-4 `build_h2h_table`: symbolic execution and concolic testing

Code: `league/results/IM_head_to_head.py`.
Cyclomatic complexity: 19 decisions + 1 = **20** (24 if each `and`/`or` is also counted).

## Decisions

| | Decision | | Decision |
|---|---|---|---|
| D1 | fewer than 2 teams | D11 | home goals > away goals |
| D2 | for each match | D12 | home goals < away goals |
| D3 | a team outside the group | D13 | for each ranked team after the first |
| D4 | PLAYED with a result | D14 | level with the run before it |
| D5 | not played yet | D15 | only one run (nobody separates) |
| D6 | while groups are pending | D16 | decides a place |
| D7 | group of one team | D17 | for each team in the fallback |
| D8 | for each counted match | D18 | for each run |
| D9 | a team no longer tied | D19 | the run's points are unique |
| D10 | both teams forfeit | | |

## Bounded model

The loops have no fixed limit, so the tree is drawn for a bounded input:
the group is A (T001, Ashford) and B (T002, Barton), there is **one game M**
(A at home to B), and points are fixed at 3/1/0.

| Symbol | Input |
|---|---|
| n | number of different teams in `team_ids` |
| O | M has a team outside the group |
| S, R | M's status, and whether it has a result |
| K, H, X | result type, home goals and away goals |
| Z | `decides_place` |

Using 3/1/0, A and B are level on points when M is a draw or a double forfeit.
They are then level on away goals only when X = 0, because B is the only team
that plays away. When they are level, the fallback depends only on Z.

## Symbolic tree

```mermaid
flowchart TD
    D1{"n < 2?"} -- T --> P1["PC1: rejected"]
    D1 -- F --> D3{"O?"}
    D3 -- T --> F1{"Z?"}
    F1 -- T --> P2["PC2: play-off"]
    F1 -- F --> P3["PC3: alphabetical"]
    D3 -- F --> D4{"S = PLAYED and R?"}
    D4 -- T --> D10{"K = BOTH_FORFEIT?"}
    D10 -- T --> X1{"X = 0?"}
    X1 -- T --> F2{"Z?"}
    F2 -- T --> P4["PC4: play-off"]
    F2 -- F --> P5["PC5: alphabetical"]
    X1 -- F --> P6["PC6: B first on away goals"]
    D10 -- F --> D11{"H > X?"}
    D11 -- T --> P11["PC11: A first on points"]
    D11 -- F --> D12{"H < X?"}
    D12 -- T --> P10["PC10: B first on points"]
    D12 -- F --> X2{"X = 0?"}
    X2 -- T --> F3{"Z?"}
    F3 -- T --> P7["PC7: play-off"]
    F3 -- F --> P8["PC8: alphabetical"]
    X2 -- F --> P9["PC9: B first on away goals"]
    D4 -- F --> D5{"S not played yet?"}
    D5 -- F --> W{"S = PLAYED?"}
    W -- "T (no result)" --> F4{"Z?"}
    F4 -- T --> P12["PC12: play-off"]
    F4 -- F --> P13["PC13: alphabetical"]
    W -- "F (CANCELLED, EXPUNGED)" --> F6{"Z?"}
    F6 -- T --> P16["PC16: play-off"]
    F6 -- F --> P17["PC17: alphabetical"]
    D5 -- T --> F5{"Z?"}
    F5 -- T --> P14["PC14: play-off, provisional"]
    F5 -- F --> P15["PC15: alphabetical, provisional"]
```

"X = 0?" is not a separate `if` in the code. It is the outcome of D14 (level
with the run before it) after the mini-table has been built.

## Path conditions

Let `G` = n ≥ 2 ∧ ¬O, and `C` = G ∧ S = PLAYED ∧ R (the game is counted).

| Path | Path condition | Solution used | Returns (order, provisional) |
|---|---|---|---|
| PC1 | n < 2 | n = 1 | rejected, 1 error (AC1) |
| PC2 | n ≥ 2 ∧ O ∧ Z | A v outside team | A, B play-off; final (AC2, AC8) |
| PC3 | n ≥ 2 ∧ O ∧ ¬Z | A v outside team | A, B alphabetical; final |
| PC4 | C ∧ K = BOTH_FORFEIT ∧ X = 0 ∧ Z | 0-0 double forfeit | A, B play-off (AC11) |
| PC5 | C ∧ K = BOTH_FORFEIT ∧ X = 0 ∧ ¬Z | 0-0 double forfeit | A, B alphabetical |
| PC6 | C ∧ K = BOTH_FORFEIT ∧ X > 0 | 0-1 double forfeit | B, A on away goals (AC6) |
| PC7 | C ∧ K ≠ BOTH_FORFEIT ∧ H = X = 0 ∧ Z | 0-0 | A, B play-off |
| PC8 | C ∧ K ≠ BOTH_FORFEIT ∧ H = X = 0 ∧ ¬Z | 0-0 | A, B alphabetical |
| PC9 | C ∧ K ≠ BOTH_FORFEIT ∧ H = X > 0 | 1-1 | B, A on away goals (AC6) |
| PC10 | C ∧ K ≠ BOTH_FORFEIT ∧ H < X | 0-1 | B, A on points (AC5) |
| PC11 | C ∧ K ≠ BOTH_FORFEIT ∧ H > X | 1-0 | A, B on points (AC5) |
| PC12 | G ∧ S = PLAYED ∧ ¬R ∧ Z | played, no result | A, B play-off (AC3) |
| PC13 | G ∧ S = PLAYED ∧ ¬R ∧ ¬Z | played, no result | A, B alphabetical |
| PC14 | G ∧ S ∈ {SCHEDULED, IN_PROGRESS, POSTPONED, ABANDONED} ∧ Z | SCHEDULED | play-off, **provisional** (AC4) |
| PC15 | G ∧ S ∈ {SCHEDULED, IN_PROGRESS, POSTPONED, ABANDONED} ∧ ¬Z | SCHEDULED | alphabetical, **provisional** |
| PC16 | G ∧ S ∈ {CANCELLED, EXPUNGED} ∧ Z | CANCELLED | A, B play-off (AC3) |
| PC17 | G ∧ S ∈ {CANCELLED, EXPUNGED} ∧ ¬Z | CANCELLED | A, B alphabetical |

All 17 paths are feasible. PC12/PC13 and PC16/PC17 run the same lines of
code; they differ only in which condition of D4 is false (R or S = PLAYED).
A forfeit (K = FORFEIT) takes the same paths as a normal result, PC10 or PC11,
because it holds the awarded score in its goals (AC11).

## Beyond the bound: three teams and re-application (AC7)

With three teams, the D18 loop places each run of teams that are level on
both criteria. A run of 2 or more is re-applied on its own, and D9 then skips
the games against teams already placed. Example (path P16 in the
path_coverage tests, and the AC7 equivalence partitioning test):

| Game | Score | Effect in the 3-team table |
|---|---|---|
| A v B | 2-0 | A +3 |
| B v C | 1-0 | B +3 |
| C v A | 2-1 | C +3, A +1 away goal |

All three have 3 points. A has 1 away goal and B and C have 0, so A is placed
first on away goals. B and C are re-applied with only B v C counted (D9 skips
A v B and C v A), so B is placed above C on points. Without re-application,
B and C would still be level and would go in alphabetical order.

The bounded two-team model never re-applies, so D9 is never true there. That
is why the symbolic_execution and concolic_testing tests leave line 100 (the
`continue` after D9) uncovered. The path_coverage tests P15 to P19 cover it.

## Concolic runs

Seed: n = 1, M = A v B PLAYED, BOTH_FORFEIT 0-0, Z = True. Each run negates the
last constraint whose other side has not been explored. Inputs that the kept
constraints do not mention go back to their seed value.

| Run | Constraint negated | Concrete input | Path |
|---|---|---|---|
| 1 | seed | n = 1 | PC1 |
| 2 | n < 2 | n = 2 | PC4 |
| 3 | Z | Z = False | PC5 |
| 4 | X = 0 | X = 1 (Z back to True) | PC6 |
| 5 | K = BOTH_FORFEIT | normal 0-0 | PC7 |
| 6 | Z | Z = False | PC8 |
| 7 | X = 0 | 1-1 | PC9 |
| 8 | ¬(H < X) | 0-1 | PC10 |
| 9 | ¬(H > X) | 1-0 | PC11 |
| 10 | R | PLAYED, no result | PC12 |
| 11 | Z | Z = False | PC13 |
| 12 | S = PLAYED | SCHEDULED | PC14 |
| 13 | Z | Z = False | PC15 |
| 14 | S not played yet | CANCELLED | PC16 |
| 15 | Z | Z = False | PC17 |
| 16 | ¬O | A v an outside team | PC2 |
| 17 | Z | Z = False | PC3 |

17 runs cover all 17 paths of the bounded model, and no constraint is left to negate.
