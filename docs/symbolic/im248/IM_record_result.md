# Ismail-1 `record_result`: symbolic execution and concolic testing

Code: `league/results/IM_record_result.py`.
Cyclomatic complexity: 10 decisions + 1 = **11** (15 if each `and`/`or` is also counted).

## Symbols

| Symbol | Input |
|---|---|
| M | `match` |
| H, A | `home_goals`, `away_goals` |
| D, T | `match.match_date`, `today` |
| S | `match.status` |
| X | `match.result` (the existing result) |
| O, R | `override`, `reason` |

## Symbolic tree

```mermaid
flowchart TD
    D1{"M = None?"} -- T --> P1["PC1: rejected, does not exist"]
    D1 -- F --> D2{"H < 0 or A < 0?"}
    D2 -- T --> P2["PC2: rejected, negative"]
    D2 -- F --> D3{"H > 30 or A > 30?"}
    D3 -- T --> P3["PC3: rejected, over 30"]
    D3 -- F --> D4{"D set and D > T?"}
    D4 -- T --> P4["PC4: rejected, future"]
    D4 -- F --> D5{"S = POSTPONED?"}
    D5 -- T --> P5["PC5: rejected, postponed"]
    D5 -- F --> D6{"S = CANCELLED?"}
    D6 -- T --> P6["PC6: rejected, cancelled"]
    D6 -- F --> D7{"S = ABANDONED?"}
    D7 -- T --> P7["PC7: rejected, abandoned"]
    D7 -- F --> D8{"X exists?"}
    D8 -- T --> D9{"not O?"}
    D9 -- T --> P8["PC8: rejected, already has a result"]
    D9 -- F --> D10{"R missing or blank?"}
    D10 -- T --> P9["PC9: rejected, needs a reason"]
    D10 -- F --> P10["PC10: recorded (override)"]
    D8 -- F --> P11["PC11: recorded"]
```

## Path conditions

Let `V` = M exists ∧ 0 ≤ H ≤ 30 ∧ 0 ≤ A ≤ 30, and `P` = V ∧ (D not set ∨ D ≤ T).
Let `B` = {POSTPONED, CANCELLED, ABANDONED}.

| Path | Path condition | Solution used in the test | Outcome |
|---|---|---|---|
| PC1 | M = None | M = None | rejected (AC1) |
| PC2 | M exists ∧ (H < 0 ∨ A < 0) | H = -1, A = 0 | rejected (AC2) |
| PC3 | M exists ∧ H ≥ 0 ∧ A ≥ 0 ∧ (H > 30 ∨ A > 30) | H = 31, A = 0 | rejected (AC3) |
| PC4 | V ∧ D set ∧ D > T | D = T + 1 day | rejected (AC4) |
| PC5 | P ∧ S = POSTPONED | D = T, S = POSTPONED | rejected (AC5) |
| PC6 | P ∧ S ≠ POSTPONED ∧ S = CANCELLED | S = CANCELLED | rejected (AC5) |
| PC7 | P ∧ S ∉ {POSTPONED, CANCELLED} ∧ S = ABANDONED | S = ABANDONED | rejected (AC6) |
| PC8 | P ∧ S ∉ B ∧ X exists ∧ O = False | S = PLAYED, X = 1-1 | rejected (AC7) |
| PC9 | P ∧ S ∉ B ∧ X exists ∧ O = True ∧ R missing or blank | R = None | rejected (AC8) |
| PC10 | P ∧ S ∉ B ∧ X exists ∧ O = True ∧ R not blank | R = "x" | recorded (AC8, AC9) |
| PC11 | P ∧ S ∉ B ∧ X = None | S = SCHEDULED | recorded (AC9) |

All 11 paths are feasible. There are no loops, so the tree is complete.

## Concolic runs

Seed: M = None, H = -4, A = 40, O = False, R = None. When M first exists (run 2), the
match is dated tomorrow, is POSTPONED and already has a 1-1 result. Each later
run changes only what the negated constraint needs.

| Run | Concrete input (change from the run before) | Last constraint on the path | Path | Negated and solved for the next run |
|---|---|---|---|---|
| 1 | seed | M = None | PC1 | M exists |
| 2 | M exists | H < 0 ∨ A < 0 | PC2 | H ≥ 0 ∧ A ≥ 0: H = 0 |
| 3 | H = 0 | H > 30 ∨ A > 30 | PC3 | H ≤ 30 ∧ A ≤ 30: A = 30 |
| 4 | A = 30 | D > T | PC4 | D ≤ T: D = T |
| 5 | D = T | S = POSTPONED | PC5 | S ≠ POSTPONED: S = CANCELLED |
| 6 | S = CANCELLED | S = CANCELLED | PC6 | S ≠ CANCELLED: S = ABANDONED |
| 7 | S = ABANDONED | S = ABANDONED | PC7 | S ≠ ABANDONED: S = PLAYED |
| 8 | S = PLAYED | O = False | PC8 | O = True |
| 9 | O = True | R missing | PC9 | R not blank: R = "x" |
| 10 | R = "x" | R not blank (both sides done, so go back to X exists) | PC10 | X = None |
| 11 | X = None | X = None | PC11 | nothing left to negate, stop |

11 runs cover all 11 paths.
