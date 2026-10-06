# Table 11 equivalent: accuracy of the proposed hybrid (measured, this reproduction)

Percent. Only the paper's own row is reproduced; the nine third-party rows of Table 11 are not copied and not re-measured (different dataset subsets, binary vs multiclass: `docs/PAPER_NOTES.md` section 5.2). Measured rows are mean ± sample std over seeds 0-2 (paper_mode) or the 5 folds of seed 0 (honest_mode); test prevalence differs by panel [DEV-24/F5], see Tables 7-10.

| Row | CSE-CIC-IDS2018 | CIC-IDS2017 | NSL-KDD | UNSW-NB15 |
|---|---|---|---|---|
| Our proposed method, paper_reported (Table 11; = Hybrid accuracy of Tables 7-10) | 98.92 | 99.91 | 99.24 | 97.11 |
| hybrid_combo, measured paper_mode | 96.91±0.20 | 96.48±0.61 | 98.90±0.13 | 91.87±1.32 |
| hybrid_combo, measured honest_mode arm U | 98.39±0.22 | 99.85±0.05 | 98.97±0.11 | 93.52±0.64 |
| hybrid_combo, measured honest_mode arm B | 95.24±0.45 | 93.14±0.89 | 98.81±0.03 | 88.72±1.27 |
| hybrid_proba_avg, measured paper_mode | 98.59±0.24 | 99.93±0.01 | 99.53±0.06 | 96.84±0.08 |
| hybrid_proba_avg, measured honest_mode arm U | 98.88±0.14 | 99.84±0.05 | 99.40±0.09 | 96.06±0.22 |
| hybrid_proba_avg, measured honest_mode arm B | 98.67±0.11 | 99.84±0.05 | 99.38±0.07 | 95.83±0.23 |
