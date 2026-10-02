# Paper Notes

Section-by-section reading of Saini, Bhat Kasaragod, Prakasha & Das, "A hybrid ensemble machine
learning model for detecting APT attacks based on network behavior anomaly detection,"
*Concurrency and Computation: Practice and Experience* 35(28):e7865, 2023.

Tags:
- **[GAP]** — something unspecified that we must design (resolved in `docs/ARCHITECTURE.md`,
  entry in `docs/DEVIATIONS.md` as FILL).
- **[FLAW]** — a methodological problem we must reproduce *and* correct (entry in
  `docs/DEVIATIONS.md` as FIX).
- **[FINDING]** — something we verified independently. Filled in once code exists; placeholders
  below show what each finding must check.

---

## Abstract / §1 Introduction

No tags — scene-setting. One fact worth carrying forward: the paper's own framing is that prior
work either (a) uses outdated datasets, (b) evaluates too few metrics, or (c) uses a single
classifier. The paper's contribution claim rests entirely on Table 11's cross-paper accuracy
comparison — see §5's notes below on why that comparison is weaker than it looks.

## §2 Related Work, Table 1

No tags on the survey itself. **[FINDING-placeholder]** Table 1's own critique of other papers
("no description for data preprocessing," "missing feature selection techniques," "not fully
described the preprocessing steps") applies back onto this paper's own method section — see the
[GAP] entries under §3.2 below. Worth stating explicitly once the gap inventory is complete,
since it is the paper grading itself on criteria it does not fully meet either.

## §3 Proposed Methodology — overview, Figure 1

- **[GAP]** No software/hardware environment is ever stated — no `scikit-learn`/`xgboost`
  version, no OS, no CPU/RAM, no `random_state` for *any* step (split, SMOTE, classifier init).
  Contrast with papers that include a "§VII Experimental Setup" table; this paper has none. We
  cannot match their environment even approximately; we can only pin and document our own.
- **[GAP]** Figure 1's pipeline order is: raw CSVs → preprocessing → **SMOTETomek balancing** →
  **train/test split** → feature extraction/standardization → build classifier → evaluation.
  Balancing happens *before* splitting. This is the precondition for the FLAW below.

### §3 dataset descriptions (CSE-CIC-IDS2018, CIC-IDS2017, NSL-KDD, UNSW-NB15)

- **[FINDING]** *(amended 2026-10-01; original sentence said the Table 2 total was 16,228,322
  and that `0.002 ×` it was "close enough" to 32,464 — that total was wrong, see below.)*
  CSE-CIC-IDS2018 Table 2 lists 10 per-day CSVs; the row counts sum to **16,233,002**, not
  16,228,322 `[PAPER-ARITHMETIC]`. Table 3's counts sum to 32,464, and
  **`round(0.002 × per-class total across the 10 files)` reproduces all 13 Table 3 rows exactly**
  (`floor()` misses 5), with the same result per file or per class where per-file counts are
  printed (Infiltration, Web BF, XSS, SQL) `[PAPER-ARITHMETIC]`. Web-Attack XSS (230) and
  SQL-Injection (87) round to 0, which is why Table 3 omits them. The class totals sum to
  16,232,943; the 59-row gap equals the `Label: 1 / 33 / 25` stray header rows embedded in
  02-16, 02-28 and 03-01, which the loader must drop `[PAPER-ARITHMETIC]` (the identification of
  those 59 rows as header rows is inferred from the match, not read from the files — confirm at M2). **Confirmed `[VERIFIED-DATA]` (session 17, DEV-22): the 59 are repeated header lines, Table 2's class cells match the data in all 31 cells, and Table 3 is reproduced exactly by all four rules.**
  Tables 2–6 are **pre-cleaning** counts (stage S1, `docs/ARCHITECTURE.md` D5); the paper removes
  duplicates, NaN and infinities before balancing, and Fig 7's pre-balancing bars read ≈ 26.4k
  benign / ≈ 4.6k attack, not Table 3's 26,969 / 5,495. *(Amended 2026-10-01, session 4: the
  earlier per-class Tomek-pair derivation from Table 3's benign count is withdrawn — SMOTE
  equalises to the post-cleaning benign count `N_b`, so the pair count is `N_b − 25,971`, unknown
  until cleaning is run, and bounded only by Fig 7's ≈ 26.4k.)* What survives: both balanced
  classes are equal (25,971 each), which fits imbalanced-learn's default
  `TomekLinks(sampling_strategy='all')`
  `[VERIFIED: tests/unit/test_library_assumptions.py, scikit-learn 1.9.1, imbalanced-learn 0.14.2]`. **M2 acceptance test: reproduce Table 3 exactly at stage S1**
  (`docs/EXPERIMENTS.md` Target 1).
  Evidence: `docs/evidence/paper_arithmetic.py`.
- **[GAP]** CIC-IDS2017's raw size is commonly cited at ~2.83M rows (not restated in this paper).
  Table 4's post-processing total is 56,614 rows. **No subsampling method or fraction is given
  anywhere in §3.2 for this dataset** — only CSE-CIC-IDS2018 gets an explicit "stratified random
  sampling, frac=0.002" paragraph. We cannot know whether CIC-IDS2017 was subsampled the same way
  (at a different fraction), taken from a specific day's file only, or filtered some other way.
  This is the single biggest reproducibility gap in §3 (DEV-03).
  *Amended 2026-10-02 (session 15, `[VERIFIED-DATA]`):* closed for the counts: Table 4 is reproduced exactly by
  the sum over the eight day files of round(0.02 x class count in that file) (DEV-03 Amendment 2); the
  per-file vs global distinction rests on one Benign row.
  *Amended 2026-10-01 — leading hypothesis:* Table 4 = `round(0.02 × full class count)`, i.e.
  `frac = 0.02`. Six classes match using externally published counts `[EXTERNAL]` (DDoS, DoS Hulk,
  slowloris, Slowhttptest, GoldenEye, Heartbleed→0); the other nine classes' counts are
  `[RECALLED]`, unverified. Confirm against the real files at M2 (Q1).
- **[GAP]** NSL-KDD: "A total of 42 features were extracted with a class label." Standard
  NSL-KDD has 41 features + 1 label column (42 total including label) in most published
  distributions, and a separate `difficulty` column some versions include/exclude. The phrasing
  "42 features ... with a class label" is ambiguous about whether 42 already includes the label.
  We must pin the exact column schema against whichever NSL-KDD CSV we source.
- **[GAP]** UNSW-NB15: "forty-nine features with the class label." The commonly distributed
  UNSW-NB15 training/testing CSVs have 49 columns total (including `id`, `label`, and `attack_cat`
  categorical columns depending on release); which exact release/file the paper used is not
  stated.
- **[GAP]** Neither NSL-KDD nor UNSW-NB15's table (Table 5, Table 6) states which *split file(s)*
  were loaded (NSL-KDD ships `KDDTrain+`/`KDDTest+`/`KDDTrain+_20Percent`; UNSW-NB15 ships
  `UNSW_NB15_training-set.csv`/`UNSW_NB15_testing-set.csv` plus four raw CSVs). Table 6's total
  (80,960) is close to the commonly used UNSW-NB15 combined train+test CSVs (175,341+82,332 is
  too large; 82,332 alone is close but not exact) — we cannot pin this without re-deriving it
  ourselves (DEV-10).
  *Amended 2026-10-01 (session 10, POST-HOC):* NSL-KDD's Table 5 is reproduced **exactly**
  (all five categories, total 59,406) by round-half-up(0.4 × n) applied to `KDDTrain+` and
  `KDDTest+` **separately** and summed; applied to their concatenation it is off by 1 in normal and
  Probe `[VERIFIED-DATA]` (DEV-16 Amendments 2-3, DEV-18 Amendment). The rule was derived after the
  global test failed; its pre-registered test on CIC-IDS2017's per-day files (session 15) held (per-file exact,
  global off by one Benign row), so it is now supported, not proven (DEV-16 Amendment 4).
  Table 5 is therefore a pre-cleaning, pre-balancing S1 count; the n window below is not
  explained by it (hypothesis H-ST, M3). Earlier text: NSL-KDD's Table 5 ≈ 40% of
  `KDDTrain+ ∪ KDDTest+` was a `[RECALLED]` hypothesis (DEV-16). UNSW-NB15's Table 6 (61,472 attack + 19,488 normal) is **inconsistent with
  the hybrid test matrix**: ≈ 23.6k positives are implied post-balancing `[PAPER-ARITHMETIC]`.
  *(Amended 2026-10-01, session 4: the earlier clause saying SMOTETomek cannot produce that from
  a 61,472-row majority is withdrawn — Table 6 is a pre-cleaning count, and deduplication could
  shrink 80,960 rows to ≈ 42.6k.)* What stands is the prevalence anomaly (test positives .463 NSL,
  .555 UNSW vs ≈ .50) and `[HYPOTHESIS]` H-nobalance, with its M2/M3 test (DEV-10 Amendment 2, Q4).

## §3.1 Network Behavior Anomaly Detection (NBAD)

No tags — background paragraph, no new technical claims to reproduce.

## §3.2 Preprocessing

- **[GAP]** "Stratified random sampling... frac=0.002 for each file" — stated only for
  CSE-CIC-IDS2018. See the CIC-IDS2017 gap above.
- **[GAP]** "Dropped extra features, that is, 'Dst IP,' 'Src Port,' 'Src IP,' and 'Flow ID'
  columns, from the '02-20-2018.csv' file" — stated only for that one CSV (which has 84 columns
  vs. the other nine files' 80). Whether these four columns exist/are dropped in the other nine
  CSE-CIC-IDS2018 files too is not stated (they likely don't have them, since those files report
  80 features already).
- **[GAP]** "Removing NaN/missing values, labeling target column values, deleting infinity and
  constant features, removing duplicate data, creating dummy variables" — no thresholds given
  (e.g., what fraction of NaN in a row/column triggers removal; which categorical columns, if
  any, get dummy-encoded vs. label-encoded). We must design concrete rules (DEV-not-yet-numbered,
  low-impact FILL).
- **[FLAW]** **SMOTETomek is applied to the full dataset before the train/test split** (Figure 1
  order; §3.2's "Dataset Splitting" step is listed *after* "SMOTE with Tomek"). This is a
  textbook train/test leakage pattern: SMOTE's synthetic minority points are interpolated between
  a real minority sample and its nearest minority neighbours, and Tomek's under-sampling removes
  borderline pairs — both computed using information from what will become the test set. The
  resulting test set is not independent of the training process. This is the paper's most
  consequential methodological flaw and the primary subject of `honest_mode` (DEV-01).
- **[FLAW]** The 70:30 split stated in prose ("For splitting in python, we utilized the split
  function... with a 70:30 (training and testing) ratio") directly **contradicts Algorithm 1**
  (page 14), whose pseudocode reads `(traindata,testdata) ← splitdata(80:20)`. We can
  independently confirm which one the reported numbers actually use: Figure 16's confusion
  matrix for CSE-CIC-IDS2018 sums to 15,583 test rows; the paper states the SMOTETomek-balanced
  dataset has 25,971+25,971 = 51,942 rows; `51,942 × 0.30 = 15,582.6 ≈ 15,583`. The empirical
  split is 70:30. Algorithm 1's "80:20" is a transcription error (DEV-02).
- **[GAP]** Exact post-SMOTETomek balanced counts are given only for CSE-CIC-IDS2018
  (25,971/25,971, Figure 7). For the other three datasets we can only back-calculate approximate
  *test-set* totals from the hybrid-model confusion matrices: CIC-IDS2017 — Figure 19 sums to
  26,716; NSL-KDD — Figure 21 sums to 17,332; UNSW-NB15 — Figure 23 sums to 12,781. None of these
  divide cleanly by 0.3, which is expected (Tomek's under-sampling does not preserve exact 50/50
  balance the way the prose implies) but means we cannot derive the pre-split balanced total
  exactly for these three (DEV-10).
  *Amended 2026-10-01:* assuming `n_test = ceil(0.3·n)` (stated assumption), `n` is pinned to a
  3-row window per dataset (CSE 51,941–51,943; CIC-IDS2017 89,051–89,053; NSL-KDD
  57,771–57,773; UNSW-NB15 42,601–42,603) `[PAPER-ARITHMETIC]`. Test prevalence is .498 / .502 /
  **.463 / .555** — NSL-KDD and UNSW-NB15 are ≥ 9σ from 0.5, so default SMOTETomek (which ends
  exactly balanced, `[VERIFIED: tests/unit/test_library_assumptions.py, scikit-learn 1.9.1, imbalanced-learn 0.14.2]`) was not what produced them (Q4, DEV-14).
- **[FINDING]** *(F5, added 2026-10-02, session 20)* **With imbalanced-learn defaults, SMOTETomek on the full cleaned data always ends with exactly equal classes: share .5000 in all 50 real runs** `[VERIFIED-DATA]` (sidecars `results/logs/data_hst_smotetomek_590ae2c1d6504c28.json` (NSL-KDD, CIC-IDS2017) and `results/logs/data_hst_smotetomek_e508e1d6117c326b.json` (CSE-CIC-IDS2018); DEV-23), while the paper's hybrid test matrices imply test prevalence **.463 (NSL-KDD) and .555 (UNSW-NB15)**, >= 9 sigma from .5 `[PAPER-ARITHMETIC]` (check F4 in `docs/evidence/paper_arithmetic.py`, `f4_prevalence_and_n`). Conclusion, and no more than this: **the paper's balancing step for those two datasets is not default SMOTETomek (imblearn defaults) on the full data; its exact balancing procedure is under-specified.** Scope of the evidence: the 50 runs cover NSL-KDD, CIC-IDS2017 and CSE-CIC-IDS2018; UNSW-NB15 was not run through SMOTETomek, its case rests on the library property (always exactly balanced, `tests/unit/test_library_assumptions.py`) plus the paper's own .555.
- **[GAP]** Feature selection (Pearson correlation > 90% drop, then mutual-information top-30) is
  described and *illustrated with figures* (Figures 8–9) only for CSE-CIC-IDS2018 and
  CIC-IDS2017. **Section 3.2 never states what feature selection, if any, was applied to NSL-KDD
  or UNSW-NB15** before training. Given NSL-KDD and UNSW-NB15 already have far fewer raw features
  (42, 49) than the CIC-family datasets (80, 84), it's plausible all features were kept — but this
  is not stated, and the "40 features" / "36 features" intermediate counts for the other two
  datasets are never given an equivalent (DEV-04).
- **[GAP]** The Pearson-correlation drop rule — "the first feature that is correlated with any
  other feature more than 90% will be removed" — does not specify the scan order of the
  correlation matrix, which determines *which* of a correlated pair survives. We adopt the
  standard upper-triangular-scan convention (`docs/ARCHITECTURE.md` §features) since nothing else
  in the paper constrains it.

## §3.3 Proposed Model — Algorithm 1 (hybrid ensemble)

- **[GAP]** Algorithm 1's hyperparameter block ("100 ← Number of Trees, 1.0 ← Learning rate,
  4 ← Max depth") does not say which of these apply to which base learner. `n_estimators=100` and
  `max_depth=4` plausibly apply to both `RandomForestClassifier` and `XGBClassifier`;
  `learning_rate=1.0` only has meaning for `XGBClassifier` (RF has no learning rate). We set
  `XGBClassifier(n_estimators=100, learning_rate=1.0, max_depth=4)` and
  `RandomForestClassifier(n_estimators=100, max_depth=4)`, the only internally consistent reading.
- **[GAP]** The `python "combo" package`'s `SimpleClassifierAggregator(classifiers,
  method='average')` is named but never explained at the implementation level: does "average"
  mean averaging `predict_proba` outputs (soft voting), averaging binary predictions, or
  something else `combo` defines internally? We implement it as soft-voting over
  `predict_proba` — the standard reading of "average aggregation" for probabilistic classifiers,
  and the only one consistent with the AUC-ROC curves the paper reports for the hybrid model
  (an AUC requires a continuous score, not a hard vote) (DEV-09).
  **Superseded 2026-10-01 — the paragraph above is wrong and is kept only so the diff is
  readable.** `[SOURCE-READ]` combo 0.1.3's `SimpleClassifierAggregator.predict()` averages the
  estimators' **hard** `predict()` labels and thresholds at 0.5 (default), i.e. an **OR** for two
  estimators; only `predict_proba()` is soft. `[PAPER-ARITHMETIC]` the paper's "AUC" legends equal
  `(TPR+TNR)/2` on the hard-label matrix to 6 digits in all six cases, so the AUC does not require a
  continuous score (DEV-15). `paper_mode` therefore defaults to combo's behaviour; soft voting is a
  variant (DEV-09 amendment). The combo version the paper used is unknown (Q5).
- **[GAP]** "`BaggingBoosting(traindata)`" in Algorithm 1's pseudocode is not defined anywhere
  else in the paper — it reads as a label for "fit the bagging model (RF) and the boosting model
  (XGBoost) on traindata," not a distinct function. Treated as pseudocode shorthand, not a missing
  procedure.

## §3.3 bullet descriptions — RF / KNN / XGBoost

No new tags — standard textbook descriptions of the three named algorithms. Note that **KNN is
described here as part of "the proposed model" narrative** (Figures 13/14 give it its own
confusion matrix and ROC curve) even though it is not one of the two base learners in the hybrid
aggregator (RF + XGBoost only, per Algorithm 1) — KNN is one of the 10 baseline *comparison*
models in Tables 7–10, not a hybrid component. The prose groups it with RF/XGBoost descriptively;
the tables and Algorithm 1 are unambiguous about which three models get dedicated figures
(RF, KNN, Hybrid — not XGBoost, despite XGBoost being a hybrid component) vs. which two are
"the" hybrid (RF, XGBoost). This is a presentation inconsistency, not a numerical one — worth a
one-line mention in `docs/ARCHITECTURE.md`, not a DEV entry.

## §4 Method Evaluation — Equations 1–6

- **[FINDING-placeholder]** Equations 1–6 (Accuracy, Precision, Recall, F1, TNR = 1−FPR,
  TPR = 1−FNR) are standard and internally consistent as *formulas*. The paper's own reported
  numbers are not always consistent with them — see DEV-07 below, found by applying Eq. 4 to
  Table 10's Logistic Regression row.
  *Amended 2026-10-01, now a [FINDING]:* there is a **second** Eq. 4 violation, Table 10 KNN
  (P .9630, R .9556 → F1 .9593; printed .9553), and across all 56 table rows these two are the only
  ones at tolerance 0.0015 `[PAPER-ARITHMETIC]`. Separately, the CNN/ANN/MLP rows violate the
  Eq. 1/3/5/6 *relationships*: no class prevalence reconciles their printed Accuracy with their
  printed Precision (DEV-06 amendment).

## §5 Experimental Results — Tables 7–10

- **[FLAW]** **The CNN/ANN/MLP rows are byte-identical across all four of Tables 7, 8, 9, and
  10** — every one of CNN's 7 metrics (98.22/98.25/98.21/98.22/99.51/0.49/1.79), ANN's 7 metrics
  (97.73/97.79/97.72/97.73/99.49/0.51/2.28), and MLP's 7 metrics
  (97.98/98.03/97.98/97.98/99.42/0.58/2.02) repeat exactly across datasets with different sizes,
  class balance, and feature counts after §3.2's dataset-specific feature selection. Independently
  trained deep models on four structurally different datasets producing identical metrics to two
  decimal places is not plausible; the far more likely explanation is that one results block was
  reused across tables (copy-paste) rather than each deep model being retrained per dataset. This
  is the most serious data-integrity problem in the paper's results section (DEV-06).
  *Amended 2026-10-01:* the rows are also internally impossible on their own terms — accuracy
  implies prevalence p ≈ 0.992 / 0.994 / 1.000 (CNN/ANN/MLP) but precision implies
  p ≈ 0.219 / 0.188 / 0.228 `[PAPER-ARITHMETIC]`.
- **[FLAW]** **Table 10 (UNSW-NB15), Logistic Regression row: F1-score = 99.66%, identical to
  Recall = 99.66%.** Given Precision = 93.84% and Recall = 99.66%, Eq. 4 gives
  `F1 = 2·P·R/(P+R) = 2(93.84)(99.66)/(93.84+99.66) ≈ 96.66%`, not 99.66%. The listed value
  matches Recall digit-for-digit, which is the classic signature of a copy-paste/fill-down error
  across adjacent table cells rather than a computed value (DEV-07).
- **[GAP]** Section 5.1's narrative AUC figures (e.g. "AUC score for the hybrid model (98.91%)")
  are quoted from ROC-curve figure legends (Figures 18, 12, 14, 20, 22, 24), not from a table —
  there is no single table collecting AUC across all models and datasets. We collect them into
  `RESULTS.md` ourselves (hybrid model, all four datasets; RF and KNN additionally for
  CSE-CIC-IDS2018, the only dataset where their ROC curves are also shown).
- **[FLAW]** **Every evaluation in Tables 7–10 is a single train/test split — no cross-validation,
  no repeated runs, no reported variance.** Combined with DEV-01's leakage, this means every
  number in these tables is one point estimate on an already-compromised split, with no sense of
  how stable it is. `honest_mode`'s stratified k-fold with multiple seeds (DEV-13) directly
  addresses this.
- **[FLAW]** **The balanced 50/50 test set (via SMOTETomek) does not reflect any dataset's
  natural class prior**, and no result anywhere reports performance under the natural prior. From
  Table 3, CSE-CIC-IDS2018's natural ratio is approximately 83:17 (benign:attack); evaluating on
  an artificially rebalanced 50/50 test set can make FPR and accuracy look much better than they
  would at the true, heavily benign-skewed operating point. This is a standard and well-known
  pitfall of "balance-then-report-accuracy" IDS papers. `honest_mode` reports PR-AUC under the
  natural prior for exactly this reason (DEV-14).
  *Amended 2026-10-01:* the test sets are not all ~50/50 — prevalence is .498 (CSE), .502
  (CIC-IDS2017), **.463 (NSL-KDD), .555 (UNSW-NB15)** `[PAPER-ARITHMETIC]` (DEV-14 amendment).
- **[FINDING]** *(added 2026-10-01)* **The paper's "AUC" is balanced accuracy on hard labels.**
  The six legend values (Figs 12, 14, 18, 20, 22, 24) equal `(TPR+TNR)/2` from the matching
  confusion matrices to 6 digits `[PAPER-ARITHMETIC]` (DEV-15). `[PDF-CHECKED]` legend digits and
  all six matrices re-read from the PDF in session 3 (pp. 14-15, 18-20, 22-23). `[FIGURE]` all six
  ROC curves are single-vertex polylines (0,0) -> (FPR,TPR) -> (1,1): Figs 12, 14, 18, 20, 22, 24. §4's description of a
  threshold-swept ROC does not describe what was plotted. Hybrid recall exceeding both standalone
  RF and XGB recall on all four datasets is weakly consistent with the OR rule of DEV-09.

## §5.1 Per-dataset discussion

- **[FINDING-placeholder]** The prose for CIC-IDS2017 states deep-learning accuracies
  "99.71%, 98.51%, and 99.29%" for CNN/ANN/MLP "for 200 epochs" — **these numbers do not match
  Table 8's own CNN/ANN/MLP rows** (98.22/97.73/97.98), which instead match Table 7's
  CSE-CIC-IDS2018 numbers exactly (see DEV-06). So the paper contains *three* different
  CNN/ANN/MLP figures for CIC-IDS2017 alone: the prose figures (99.71/98.51/99.29), Table 8's
  figures (98.22/97.73/97.98, identical to every other table), and nothing resembling either in
  Table 11's third-party-only comparison. We treat the prose figures as a second,
  separately-inconsistent `paper_reported` data point and flag both in `RESULTS.md`.

## §5.2 Feature Importance (SHAP)

- **[GAP]** SHAP-based feature importance (Figures 25–26, top-3 lists) is produced only for
  CSE-CIC-IDS2018 and CIC-IDS2017 — the same two datasets that got Pearson/MI feature selection
  in §3.2. NSL-KDD and UNSW-NB15 get neither. We extend SHAP analysis to all four datasets
  (DEV-04's extension, repairing the asymmetry).
- **[FLAW]** **`Dst Port` / `Destination Port` is in the top two of every feature-importance
  ranking the paper produces:** first by mutual information on both datasets (Figs 8, 9) and by
  SHAP on CIC-IDS2017 (Fig 26), but **second** by SHAP on CSE-CIC-IDS2018, behind `Fwd Pkt Len
  Max` (Fig 25) `[PDF-CHECKED p24]` `[FIGURE]`. (Session 3 corrected an earlier "first by SHAP in
  every analysis".) In the CIC-IDS family of datasets, destination port is a well-documented artifact
  of how the attack testbed was built — attack tools were launched against fixed, known ports,
  so the port number is closer to a label for "which attack-generation script produced this flow"
  than to attacker behaviour a real adversary could not trivially randomize. A model that leans
  heavily on this feature will not generalize to attackers who vary their target ports, and its
  reported accuracy is partly measuring the testbed's artifacts rather than APT detection ability.
  `honest_mode` reports model performance with and without `Dst Port`/`Destination Port` to
  quantify this (DEV-08).
- **[GAP]** The §3.2 mutual-information top-3 for CSE-CIC-IDS2018 ("Dst Port," "Init Fwd Win
  Byts," "Fwd Pkt Len Max") and the §5.2 SHAP top-3 for the same dataset ("Fwd Pkt Len Max,"
  "Dst Port," "Init Fwd Win Byts") name the same three features in a different order — consistent
  enough to not flag as a FLAW. For CIC-IDS2017, however, the §5.2 SHAP top-3 ("Destination
  Port," "Bwd Packet Length Min," "Fwd Packet Length Max") does **not** match Figure 9's
  mutual-information ranking, whose top three by the figure's own printed values are
  "Destination Port," "Bwd Packet Length Max," "Total Length of Fwd Packets" — two of three names
  differ (`Min` vs `Max`, `Fwd Packet Length Max` vs `Total Length of Fwd Packets`). Possibly a
  second transcription slip, possibly MI and SHAP genuinely disagree on ranks 2–3; we report both
  rankings ourselves rather than assume which the paper intended.

## §5.2 cont'd, Table 11 — comparison with prior work

- **[FINDING-placeholder]** Table 11 compares this paper's hybrid-model accuracy against nine
  prior papers' *best reported accuracy*, often on different dataset subsets, different class
  granularity (binary vs. multiclass), and different preprocessing — e.g. Vinayakumar et al.'s
  94.1%/93.4%/90.3% for IDS2017/NSL-KDD/UNSW-NB15 are multiclass numbers in the source paper,
  compared here against this paper's binary-anomaly numbers. This is an apples-to-oranges
  comparison dressed as a leaderboard; it does not invalidate the paper's own measured numbers,
  but it should not be read as evidence the hybrid model is "better" in any controlled sense.
  Not reproducible by us (we do not have access to retrain the nine cited papers' exact
  pipelines) — kept as context only in `docs/EXPERIMENTS.md`, not as a reproduction target.

## §6 Conclusion and Future Work

- **[FINDING-placeholder]** The paper's own stated future work — "develop more hybrid models,"
  "other deep learning approaches... LSTM, GANs, RNN," and especially "creating an updated
  dataset with the latest attack scenarios" — is the paper's own acknowledgment of the dataset
  staleness gap. Per CLAUDE.md §2, we explicitly decline the "create an updated dataset of real
  attacks" direction (DEV-12); we treat the rest as legitimate stretch milestones only if time
  allows (`docs/ROADMAP.md` M10+).

---

## Summary table

Recounted from the section bodies in session 3 (bullets starting `- **[GAP]**`, `- **[FLAW]**`,
`- **[FINDING`; the tag legend and this table excluded; the unbulleted [FINDING-placeholder]
paragraph in §2 is not counted).

| Tag | Count | Where |
|---|---|---|
| [GAP] | 18 | §3 overview (2), §3 dataset descriptions (4), §3.2 (6), §3.3 (3), §5 (1), §5.2 (2) |
| [FLAW] | 7 | §3.2 (2: leakage, split-ratio contradiction), §5 (4: duplicated DL rows, F1 error, no CV, no natural prior), §5.2 (1: Dst Port shortcut) |
| [FINDING*] | 7 | §3 dataset descriptions (1, Table 3 sampling), §3.2 (1, F5 balancing share), §5 (1, hard-label AUC) — all three resolved `[FINDING]`; §4, §5.1, §5.2 cont'd/Table 11, §6 (4) — `[FINDING-placeholder]` |

Every [GAP] gets a design decision in `docs/ARCHITECTURE.md`. Every [FLAW] gets a `docs/DEVIATIONS.md`
FIX entry producing both a `paper_mode` and an `honest_mode` result.
