# Ismail-3 `compare_teams`: symbolic execution and concolic testing

Code: `league/results/IM_compare_teams.py`.
Cyclomatic complexity: 15 decisions + 1 = **16** (18 if each `and` is also counted).

## Symbols

`a` means team A and `b` means team B.

| Symbol | Input |
|---|---|
| Wa, Wb | `withdrawn` |
| Pa, Pb | `points` |
| Da, Db | `goal_difference` |
| Ga, Gb | `goals_for` |
| Ha, Hb | head-to-head points |
| Xa, Xb | head-to-head away goals |
| Na, Nb | `team_name` in small letters |
| C | `h2h_complete` |
| Z | `decides_place` |

## Symbolic tree

```mermaid
flowchart TD
    D1{"Wa and not Wb?"} -- T --> P1["PC1: 1"]
    D1 -- F --> D2{"Wb and not Wa?"}
    D2 -- T --> P2["PC2: -1"]
    D2 -- F --> D3{"Pa > Pb?"}
    D3 -- T --> P3["PC3: -1"]
    D3 -- F --> D4{"Pa < Pb?"}
    D4 -- T --> P4["PC4: 1"]
    D4 -- F --> D5{"Da > Db?"}
    D5 -- T --> P5["PC5: -1"]
    D5 -- F --> D6{"Da < Db?"}
    D6 -- T --> P6["PC6: 1"]
    D6 -- F --> D7{"Ga > Gb?"}
    D7 -- T --> P7["PC7: -1"]
    D7 -- F --> D8{"Ga < Gb?"}
    D8 -- T --> P8["PC8: 1"]
    D8 -- F --> D9{"C?"}
    D9 -- T --> D10{"Ha > Hb?"}
    D10 -- T --> P9["PC9: -1"]
    D10 -- F --> D11{"Ha < Hb?"}
    D11 -- T --> P10["PC10: 1"]
    D11 -- F --> D12{"Xa > Xb?"}
    D12 -- T --> P11["PC11: -1"]
    D12 -- F --> D13{"Xa < Xb?"}
    D13 -- T --> P12["PC12: 1"]
    D13 -- F --> D14{"Z?"}
    D14 -- T --> P13["PC13: 0, play-off"]
    D14 -- F --> D15{"Na < Nb?"}
    D15 -- T --> P14["PC14: -1"]
    D15 -- F --> P15["PC15: 1"]
    D9 -- F --> E14{"Z?"}
    E14 -- T --> P16["PC16: 0, play-off"]
    E14 -- F --> E15{"Na < Nb?"}
    E15 -- T --> P17["PC17: -1"]
    E15 -- F --> P18["PC18: 1"]
```

## Path conditions

Let `L` = (Wa = Wb) ∧ (Pa = Pb) ∧ (Da = Db) ∧ (Ga = Gb), and `M` = L ∧ C ∧ (Ha = Hb) ∧ (Xa = Xb).

| Path | Path condition | Solution (other numbers 0) | Returns | Criterion |
|---|---|---|---|---|
| PC1 | Wa ∧ ¬Wb | Wa = True | 1 | AC8 |
| PC2 | Wb ∧ ¬Wa | Wb = True | -1 | AC8 |
| PC3 | Wa = Wb ∧ Pa > Pb | Pa = 1 | -1 | AC1 |
| PC4 | Wa = Wb ∧ Pa < Pb | Pb = 1 | 1 | AC1 |
| PC5 | Wa = Wb ∧ Pa = Pb ∧ Da > Db | Da = 1 | -1 | AC2 |
| PC6 | Wa = Wb ∧ Pa = Pb ∧ Da < Db | Db = 1 | 1 | AC2 |
| PC7 | Wa = Wb ∧ Pa = Pb ∧ Da = Db ∧ Ga > Gb | Ga = 1 | -1 | AC3 |
| PC8 | Wa = Wb ∧ Pa = Pb ∧ Da = Db ∧ Ga < Gb | Gb = 1 | 1 | AC3 |
| PC9 | L ∧ C ∧ Ha > Hb | Ha = 1 | -1 | AC4 |
| PC10 | L ∧ C ∧ Ha < Hb | Hb = 1 | 1 | AC4 |
| PC11 | L ∧ C ∧ Ha = Hb ∧ Xa > Xb | Xa = 1 | -1 | AC5 |
| PC12 | L ∧ C ∧ Ha = Hb ∧ Xa < Xb | Xb = 1 | 1 | AC5 |
| PC13 | M ∧ Z | Z = True | 0 | AC6 |
| PC14 | M ∧ ¬Z ∧ Na < Nb | "A", "B" | -1 | AC7 |
| PC15 | M ∧ ¬Z ∧ Na ≥ Nb | "B", "A" | 1 | AC7 |
| PC16 | L ∧ ¬C ∧ Z | C = False, Z = True | 0 | AC6, AC10 |
| PC17 | L ∧ ¬C ∧ ¬Z ∧ Na < Nb | C = False, "A", "B" | -1 | AC7, AC10 |
| PC18 | L ∧ ¬C ∧ ¬Z ∧ Na ≥ Nb | C = False, "B", "A" | 1 | AC7, AC10 |

All 18 paths are feasible. In PC15 and PC18, Na = Nb is impossible in a real
league because Jose-2 AC4 rejects duplicate names ignoring case.

AC9 has no decision: Ismail-2 leaves expunged results out of the rows, so the
totals are already the remaining results.

## Concolic runs

Seed: Wa = True, Wb = False, P = 12 and 10, D = 5 and 3, G = 20 and 18, H = 4 and 1,
X = 2 and 1, C = True, Z = True, names Ashford and Barton. Inputs that the kept
constraints do not mention go back to their seed value.

| Run | Constraint negated | Solved input | Path | Returns |
|---|---|---|---|---|
| 1 | seed | | PC1 | 1 |
| 2 | Wa ∧ ¬Wb | Wb = True (both withdrawn) | PC3 | -1 |
| 3 | Pa > Pb | Pa = 10 | PC5 | -1 |
| 4 | Da > Db | Da = 3 | PC7 | -1 |
| 5 | Ga > Gb | Ga = 18 | PC9 | -1 |
| 6 | Ha > Hb | Ha = 1 | PC11 | -1 |
| 7 | Xa > Xb | Xa = 1 | PC13 | 0 |
| 8 | Z | Z = False | PC14 | -1 |
| 9 | Na < Nb | A is called Corby | PC15 | 1 |
| 10 | ¬(Xa < Xb) | Xa = 0 | PC12 | 1 |
| 11 | ¬(Ha < Hb) | Ha = 0 | PC10 | 1 |
| 12 | C | C = False | PC16 | 0 |
| 13 | Z | Z = False | PC17 | -1 |
| 14 | Na < Nb | A is called Corby | PC18 | 1 |
| 15 | ¬(Ga < Gb) | Ga = 17 | PC8 | 1 |
| 16 | ¬(Da < Db) | Da = 2 | PC6 | 1 |
| 17 | ¬(Pa < Pb) | Pa = 9 | PC4 | 1 |
| 18 | ¬(Wb ∧ ¬Wa) | Wa = False, Wb = True | PC2 | -1 |

18 runs cover all 18 paths, and no constraint is left to negate.
