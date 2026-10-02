# Experiments

Every number the paper reports, what we must produce, and the protocol.

---

## Setup

The paper states **no hardware, OS, or library-version environment at all** (`docs/PAPER_NOTES.md`
§3 [GAP]) — contrast with papers that include a dedicated setup table. The only environment facts
given anywhere are "implemented... using Python," and the named libraries "pandas, numPy,
scikit-learn, matplotlib, seaborn" (§3). No `random_state`/seed is ever given for any step.

| Parameter | Paper | Ours |
|---|---|---|
| Language | Python (version unstated) | Python 3.11+ |
| OS / CPU / RAM | unstated | recorded per run (`results/logs/<run_id>.json`) |
| `scikit-learn` / `xgboost` / `imbalanced-learn` versions | unstated | pinned in `pyproject.toml`, recorded per run |
| Seed / `random_state` | unstated, for any step | ours, pinned, recorded per run (`util.seeding`) |
| Train/test ratio | 70:30 (prose) **vs.** 80:20 (Algorithm 1) — contradiction | 70:30, `paper_mode` (DEV-02, empirically confirmed against Figure 16's counts) |
| Balancing | `SMOTETomek`, default params (unstated) | `imbalanced-learn` defaults, applied before split in `paper_mode`, after split (train fold only) in `honest_mode` (DEV-01) |
| Epochs (CNN/ANN/MLP) | 200 | 200 (the one DL parameter the paper actually states) |
| Hybrid aggregation | `combo` `SimpleClassifierAggregator(method='average')`, version unstated (Q5) | `paper_mode`: combo's behaviour — hard-label mean thresholded at 0.5 (= OR for two estimators) `[SOURCE-READ]`; soft voting over `predict_proba` is a reported variant (DEV-09) |
| "AUC" | legend values equal `(TPR+TNR)/2` on hard labels `[PAPER-ARITHMETIC]` | `paper_mode`: same, labelled "AUC (paper definition)"; `honest_mode` adds score-based ROC-AUC and PR-AUC (DEV-15) |

Evidence tags used below: `[PAPER-ARITHMETIC]` (reproduced by `docs/evidence/paper_arithmetic.py`), `[PDF-CHECKED]` (independent re-read of the PDF page, session 3), `[FIGURE]` (visual claim about a figure), `[SOURCE-READ]`, `[EXTERNAL]`, `[VERIFIED]` (executed test against the pinned versions, recorded in constraints.txt), `[VERIFIED-DATA]` (an executed script against real data files, with a sidecar in `results/logs/`), `[RECALLED]` (unverified hypothesis).

**The target is the trend and the per-model ranking, not exact-to-the-decimal numbers** — given
the environment gaps above, nothing else is achievable. Where we can empirically pin a parameter
the paper left ambiguous (the 70:30 split, DEV-02), we do so and say how.

---

> **Session 3:** every table cell in Targets 1–4 (392), all six hybrid/RF/KNN confusion matrices and six AUC legends were re-read from the PDF independently and match `[PDF-CHECKED]`.

## Target 1 — Table 7: CSE-CIC-IDS2018 (14 models × 7 metrics)

Paper-reported values (`paper_mode` target; see `RESULTS.md` for the corresponding lines):

| Model | Accuracy | Precision | Recall | F1 | TNR | FPR | FNR |
|---|---|---|---|---|---|---|---|
| K-Nearest Neighbor | 98.40 | 98.56 | 98.22 | 98.39 | 98.58 | 1.42 | 1.78 |
| Decision Tree | 98.31 | 98.56 | 98.04 | 98.30 | 98.58 | 1.42 | 1.96 |
| SVM | 88.70 | 83.96 | 95.55 | 89.38 | 81.91 | 18.09 | 4.45 |
| Random Forest | 98.66 | 99.58 | 97.72 | 98.64 | 99.60 | 0.40 | 2.28 |
| XGBoost | 98.29 | 99.42 | 97.14 | 98.27 | 99.44 | 0.56 | 2.86 |
| Gradient Boosting | 97.38 | 98.56 | 96.15 | 97.34 | 98.61 | 1.39 | 3.85 |
| Kernel SVM | 97.16 | 98.66 | 95.59 | 97.10 | 98.71 | 1.29 | 4.41 |
| AdaBoost | 96.98 | 97.93 | 95.95 | 96.93 | 98.00 | 2.00 | 4.05 |
| Naive Bayes | 86.77 | 81.45 | 95.08 | 87.74 | 78.53 | 21.47 | 4.92 |
| Logistic Regression | 85.04 | 82.48 | 88.83 | 85.54 | 81.29 | 18.71 | 11.17 |
| **Hybrid (RF+XGB)** | **98.92** | **99.47** | **98.35** | **98.90** | **99.48** | **0.52** | **1.65** |
| CNN | 98.22 | 98.25 | 98.21 | 98.22 | 99.51 | 0.49 | 1.79 |
| ANN | 97.73 | 97.79 | 97.72 | 97.73 | 99.49 | 0.51 | 2.28 |
| MLP | 97.98 | 98.03 | 97.98 | 97.98 | 99.42 | 0.58 | 2.02 |

AUC (narrative, Figures 12/14/18): Hybrid 98.91%, Random Forest 98.65%, KNN 98.40%.
**Paper AUC = (TPR+TNR)/2 on hard labels** (0.9891314 / 0.9865489 / 0.9840135 to 6 digits) `[PAPER-ARITHMETIC]`, not a score-based ROC-AUC (DEV-15).
Confusion matrix, Hybrid (Figure 16): TP=7631, TN=7783, FP=41, FN=128 (15,583 test rows). Test prevalence .498; implied balanced n ∈ [51,941, 51,943] under `n_test = ceil(0.3n)` (paper states 51,942) `[PAPER-ARITHMETIC]`.

**M2 acceptance test: Table 3 must be reproduced EXACTLY at stage S1** (after stratified sampling, before cleaning; `docs/ARCHITECTURE.md` D5) — 26,969 / 1,372 / 1,152 / 924 / 572 / 387 / 375 / 324 / 280 / 83 / 22 / 3 / 1 (sum 32,464; Web-Attack XSS and SQL-Injection absent). `round(0.002 × per-class total over the 10 files)` reproduces every row `[PAPER-ARITHMETIC]` (`floor()` does not); the loader must drop the stray `Label` header rows in 02-16, 02-28, 03-01. Not "close" — a mismatch in Table 3 at S1 is a loader bug, not a paper gap.

**Later stages are matched within tolerance, not exactly.** Cleaning (duplicates, NaN, inf) runs between S1 and balancing and its outcome is unknown, so the final balanced `n` (S3, paper 51,942) and the test size (S4, 15,583) are compared with a tolerance, plus the check that the two balanced classes are equal and near 25,971 (Q2). Fig 7's pre-balancing bars (≈ 26.4k / ≈ 4.6k, read from the figure) are the S2 reference. Never compare an S2/S3 count with a Table 3 number. **Measured (session 19, DEV-23, Q2 closed):** the default `SMOTETomek` on the cleaned CSE sample gives two exactly equal classes of 25,736-25,934 (seeds 0-4, both feature spaces), 37-235 below 25,971, so n_final is 51,472-51,868 against 51,942; this is the tolerance to quote, and the paper's exact n is not reproduced.

---

## Target 2 — Table 8: CIC-IDS2017 (14 models × 7 metrics)

**Caveat: subsampling method for this dataset is undocumented (DEV-03).** Treat as a weaker
reproduction target than Table 7.
*Resolved (session 15, `[VERIFIED-DATA]`):* Table 4 = the sum over the eight day files of `round(0.02 × n_{file,class})` (per-file scope, both roundings; global scope misses by one Benign row), reproduced exactly at stage S1 from the real files (DEV-03 Amendment 2). The post-sampling/post-balancing size (89,051 – 89,053) is *not* explained by it (Q4, H-ST).

| Model | Accuracy | Precision | Recall | F1 | TNR | FPR | FNR |
|---|---|---|---|---|---|---|---|
| K-Nearest Neighbor | 99.54 | 99.27 | 99.82 | 99.54 | 99.26 | 0.74 | 0.18 |
| Decision Tree | 99.79 | 99.77 | 99.81 | 99.79 | 99.77 | 0.23 | 0.19 |
| SVM | 93.23 | 91.28 | 95.65 | 93.41 | 90.78 | 9.22 | 4.35 |
| Random Forest | 99.88 | 99.92 | 99.84 | 99.88 | 99.92 | 0.08 | 0.16 |
| XGBoost | 99.86 | 99.86 | 99.86 | 99.86 | 99.86 | 0.14 | 0.14 |
| Gradient Boosting | 99.10 | 98.96 | 99.25 | 99.10 | 98.95 | 1.05 | 0.75 |
| Kernel SVM | 95.42 | 93.44 | 97.73 | 95.54 | 93.08 | 6.92 | 2.27 |
| AdaBoost | 99.27 | 99.12 | 99.43 | 99.27 | 99.11 | 0.89 | 0.57 |
| Naive Bayes | 85.06 | 79.07 | 95.54 | 86.53 | 74.49 | 25.51 | 4.46 |
| Logistic Regression | 93.04 | 91.29 | 95.23 | 93.22 | 90.83 | 9.17 | 4.77 |
| **Hybrid (RF+XGB)** | **99.91** | **99.88** | **99.95** | **99.91** | **99.88** | **0.12** | **0.05** |
| CNN (table) | 98.22 | 98.25 | 98.21 | 98.22 | 99.51 | 0.49 | 1.79 |
| ANN (table) | 97.73 | 97.79 | 97.72 | 97.73 | 99.49 | 0.51 | 2.28 |
| MLP (table) | 97.98 | 98.03 | 97.98 | 97.98 | 99.42 | 0.58 | 2.02 |

**DEV-06 note:** the CNN/ANN/MLP rows above are identical to Table 7's and Table 9's and Table
10's — flagged, not corrected in this reproduction table. §5.1's prose *separately* states
99.71% / 98.51% / 99.29% accuracy for CNN/ANN/MLP on this dataset, matching neither this table
nor any other — also recorded in `RESULTS.md`, both as `paper_reported`.

AUC (narrative, Figure 20): Hybrid 99.91% (= (TPR+TNR)/2 on hard labels, 0.9991376 `[PAPER-ARITHMETIC]`). Confusion matrix, Hybrid (Figure 19): TP=13410,
TN=13283, FP=16, FN=7 (26,716 test rows; prevalence .502; implied n ∈ [89,051, 89,053] under `ceil(0.3n)`).

---

## Target 3 — Table 9: NSL-KDD (14 models × 7 metrics)

| Model | Accuracy | Precision | Recall | F1 | TNR | FPR | FNR |
|---|---|---|---|---|---|---|---|
| K-Nearest Neighbor | 95.03 | 94.15 | 95.19 | 94.67 | 94.89 | 5.11 | 4.81 |
| Decision Tree | 98.85 | 98.67 | 98.85 | 98.76 | 98.85 | 1.15 | 1.15 |
| SVM | 87.16 | 88.28 | 83.35 | 85.74 | 90.44 | 9.56 | 16.65 |
| Random Forest | 99.15 | 99.14 | 99.03 | 99.08 | 99.26 | 0.74 | 0.97 |
| XGBoost | 98.90 | 98.84 | 98.78 | 98.81 | 99.00 | 1.00 | 1.22 |
| Gradient Boosting | 93.74 | 95.16 | 91.12 | 93.10 | 96.00 | 4.00 | 8.88 |
| Kernel SVM | 90.00 | 93.54 | 84.24 | 88.65 | 94.98 | 5.02 | 15.76 |
| AdaBoost | 93.60 | 93.51 | 92.62 | 93.06 | 94.45 | 5.55 | 7.38 |
| Naive Bayes | 85.66 | 90.52 | 77.13 | 83.29 | 93.02 | 6.98 | 22.87 |
| Logistic Regression | 87.39 | 88.92 | 83.14 | 85.93 | 91.06 | 8.94 | 16.86 |
| **Hybrid (RF+XGB)** | **99.24** | **99.28** | **99.09** | **99.18** | **99.38** | **0.62** | **0.91** |
| CNN | 98.22 | 98.25 | 98.21 | 98.22 | 99.51 | 0.49 | 1.79 |
| ANN | 97.73 | 97.79 | 97.72 | 97.73 | 99.49 | 0.51 | 2.28 |
| MLP | 97.98 | 98.03 | 97.98 | 97.98 | 99.42 | 0.58 | 2.02 |

AUC (narrative, Figure 22): Hybrid 99.23% (= (TPR+TNR)/2 on hard labels, 0.9923372 `[PAPER-ARITHMETIC]`). Confusion matrix, Hybrid (Figure 21): TP=7958,
TN=9243, FP=58, FN=73 (17,332 test rows; **prevalence .463, ≥ 9σ from 0.5** — not the described balanced protocol, Q4; implied n ∈ [57,771, 57,773] under `ceil(0.3n)`). Table 5 ≈ 40% of `KDDTrain+ ∪ KDDTest+` is a `[RECALLED]` hypothesis (DEV-16). No feature-selection or SHAP figures given for this
dataset (DEV-04).

---

## Target 4 — Table 10: UNSW-NB15 (14 models × 7 metrics)

| Model | Accuracy | Precision | Recall | F1 | TNR | FPR | FNR |
|---|---|---|---|---|---|---|---|
| K-Nearest Neighbor | 95.50 | 96.30 | 95.56 | 95.53 | 95.43 | 4.57 | 4.44 |
| Decision Tree | 96.24 | 96.72 | 96.49 | 96.60 | 95.92 | 4.08 | 3.51 |
| SVM | 96.24 | 93.86 | 99.75 | 96.71 | 91.87 | 8.13 | 0.25 |
| Random Forest | 96.98 | 96.32 | 98.31 | 97.31 | 95.33 | 4.67 | 1.69 |
| XGBoost | 96.96 | 96.32 | 98.28 | 97.29 | 95.33 | 4.67 | 1.72 |
| Gradient Boosting | 96.84 | 95.52 | 98.94 | 97.20 | 94.22 | 5.78 | 1.06 |
| Kernel SVM | 96.39 | 93.88 | 100.00 | 96.84 | 91.88 | 8.12 | 0.00 |
| AdaBoost | 96.53 | 94.94 | 99.03 | 96.94 | 93.43 | 6.57 | 0.97 |
| Naive Bayes | 95.04 | 93.20 | 98.22 | 95.65 | 91.07 | 8.93 | 1.78 |
| Logistic Regression | 96.18 | 93.84 | 99.66 | **99.66 (DEV-07, erroneous — correct ≈96.66)** | 91.85 | 8.15 | 0.34 |
| **Hybrid (RF+XGB)** | **97.11** | **95.89** | **99.04** | **97.44** | **94.71** | **5.29** | **0.96** |
| CNN | 98.22 | 98.25 | 98.21 | 98.22 | 99.51 | 0.49 | 1.79 |
| ANN | 97.73 | 97.79 | 97.72 | 97.73 | 99.49 | 0.51 | 2.28 |
| MLP | 97.98 | 98.03 | 97.98 | 97.98 | 99.42 | 0.58 | 2.02 |

AUC (narrative, Figure 24): Hybrid 96.87% (= (TPR+TNR)/2 on hard labels, 0.9687592 `[PAPER-ARITHMETIC]`). Confusion matrix, Hybrid (Figure 23): TP=7022,
TN=5390, FP=301, FN=68 (12,781 test rows; **prevalence .555, ≥ 12σ from 0.5** — Q4; implied n ∈ [42,601, 42,603] under `ceil(0.3n)`). **Does not reconcile with Table 6** (61,472 attack + 19,488 normal): the 7,090 test positives imply ≈ 23.6k positives post-balancing, which SMOTETomek cannot make from a 61,472 majority `[PAPER-ARITHMETIC]`; open question, weaker reproduction target (DEV-10). No feature-selection or SHAP figures given for this
dataset either (DEV-04).

---

## Target 5 — Feature importance (Figures 8, 9, 25, 26)

| Dataset | Top-3 by mutual information (§3.2) | Top-3 by SHAP (§5.2) | Agreement |
|---|---|---|---|
| CSE-CIC-IDS2018 | Dst Port, Init Fwd Win Byts, Fwd Pkt Len Max | Fwd Pkt Len Max, Dst Port, Init Fwd Win Byts | same 3 features, different order |
| CIC-IDS2017 | Destination Port, Bwd Packet Length Max, Total Length of Fwd Packets | Destination Port, Bwd Packet Length Min, Fwd Packet Length Max | only 1 of 3 names matches exactly (`docs/PAPER_NOTES.md` §5.2) |
| NSL-KDD | not reported | not reported | DEV-04: we produce both |
| UNSW-NB15 | not reported | not reported | DEV-04: we produce both |

`Dst Port`/`Destination Port` ranks #1 or #2 in every reported ranking — the basis for DEV-08's
ablation.

---

## Not a reproduction target — Table 11 (cross-paper comparison)

Table 11 compares this paper's best accuracy per dataset against nine prior papers, several of
which report **multiclass** accuracy (e.g. Vinayakumar et al.'s 94.1%/93.4%/90.3% for
IDS2017/NSL-KDD/UNSW-NB15) against this paper's **binary**-anomaly numbers — not a controlled
comparison (`docs/PAPER_NOTES.md` §5.2). We do not attempt to reproduce the nine cited papers'
own pipelines. Kept here as context only; the "Our proposed method" row of Table 11 is identical
to this file's Hybrid rows above and is already covered by those `RESULTS.md` lines.

---

## Two evaluation modes

| Mode | Balancing | Split | Metrics reported |
|---|---|---|---|
| `paper_mode` | `SMOTETomek` on full dataset (DEV-01) | single 70:30 (DEV-02) | Eq. 1–6 + "AUC (paper definition)" = hard-label balanced accuracy (DEV-15), matching Tables 7–10's columns |
| `honest_mode` | `SMOTETomek` on train fold only (DEV-01) | stratified k-fold, k=5, multiple seeds (DEV-13) | Eq. 1–6 + score-based ROC-AUC + PR-AUC at natural prior (DEV-14/15), mean ± std; additionally with/without `Dst Port`/`Destination Port` (DEV-08) |

**Test-set balance.** `paper_mode`'s test sets are *not* uniformly ~50/50: prevalence is .498 (CSE-CIC-IDS2018), .502 (CIC-IDS2017), **.463 (NSL-KDD), .555 (UNSW-NB15)** `[PAPER-ARITHMETIC]` (DEV-14 amendment). We report our achieved class counts per run and do not assume balance.

Every `make repro` / `make honest` run emits both a table (`results/tables/`) and a sidecar JSON
log (`results/logs/<run_id>.json`) carrying the config hash, seed, dataset version, and achieved
(not assumed) class counts and feature counts — the second generation of the gap DEV-03/DEV-04/
DEV-10 describe the paper as having.

---

## Output contract

```
results/
├── tables/table_{7,8,9,10}_{cse-cic-ids2018,cic-ids2017,nsl-kdd,unsw-nb15}_{paper,honest}.md
├── figures/{confusion,roc,mi,shap}_<dataset>_<model>.png
└── logs/<run_id>.json      # config hash, seed, lib versions, achieved counts, wall-clock
```

Every row in any `results/tables/*.md` has a matching `RESULTS.md` line (`measured`, with
`run_id` pointing at the sidecar) or is explicitly `paper_reported` with `run_id=—`.
