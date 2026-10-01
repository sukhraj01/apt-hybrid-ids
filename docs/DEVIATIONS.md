# Deviations from the Paper

Every place our implementation departs from Saini et al. (2023) as published. **Add the entry
before the code lands, not after.** An undocumented deviation is a bug.

Categories:
- **FILL** — the paper leaves it unspecified; we designed something.
- **FIX** — the paper specifies something broken; we do it correctly *in addition to*
  reproducing the original.
- **POLICY** — we decline to implement something on safety or legal grounds.
- **ADD** — an extension beyond the paper's scope.

Reproduction targets are never affected by FILL or ADD entries. A FIX entry always produces two
result sets: `paper_mode` and `honest_mode`.

---

### DEV-01 · FIX · SMOTETomek balancing happens before the train/test split
**Paper:** Figure 1's pipeline runs "Data Sampling Using SMOTETomek" before "Data Splitting
(Train and Test)." §3.2 confirms the order narratively.
**Problem:** Fitting a resampler (SMOTE's synthetic interpolation + Tomek's neighbour-pair
removal) on the full dataset before splitting lets information about what will become the test
set influence what training data looks like. The test set stops being independent of the
training process — a textbook leakage pattern (`docs/PAPER_NOTES.md` §3.2 [FLAW]).
**Ours:** `balance.smote_tomek.SMOTETomekBalancer.fit_resample(X, y)`, with no `mode` parameter.
`paper_mode` (run by `bench/harness.py`) reproduces the leaky order exactly, on purpose, so
Tables 7–10's numbers can be matched. `honest_mode` splits first (DEV-02's `split.splitters`), then
fits `SMOTETomek` on the training fold only; the test fold is never resampled.
**Impact on reproduction:** `paper_mode` is unaffected — this entry exists precisely so the leaky
number and the leakage-free number can sit side by side, never so one replaces the other.

**Amendment 2026-10-01 (session 4)** *(original text above stays as written; its
`balance(X, y, mode)` signature is superseded by `fit_resample` only, `docs/ARCHITECTURE.md` D3)*
- Leakage is not only the resampler. A Pearson drop list, an MI ranking and a scaler's mean/std
  each learn from whatever rows they are fitted on; fitted on the full data they leak the
  held-out rows into the training features even when the resampler is clean. `honest_mode` fits
  **every** fitted step on the training fold only (`docs/ARCHITECTURE.md` D2).
- **`honest_mode` order, per fold, training fold only:** encoder / constant-column drop ->
  SMOTETomek -> correlation filter -> MI selector -> scaler -> model; then evaluate on the
  untouched validation fold at its natural prior. Stateless row filters (duplicates, NaN/inf,
  `Timestamp`) run once before the split in both modes (a duplicate straddling a split is itself
  leakage).
- **The paper's relative order is kept on purpose** (SMOTETomek on unscaled features, before
  selection and scaling), so the leakage fix is the *only* change between `paper_mode` and
  `honest_mode` and any gap between them is attributable to it. "SMOTE after scaling" is a
  candidate extension (ROADMAP stretch), not implemented.

---

### DEV-02 · FIX · Train/test split ratio — 70:30 vs. Algorithm 1's 80:20
**Paper:** Prose (§3.2) states "70:30 (training and testing) ratio." Algorithm 1's pseudocode
(page 14) states `splitdata(80:20)`. These contradict each other.
**Problem:** Unresolved, every number in Tables 7–10 is ambiguous about which split actually
produced them.
**Ours:** We independently confirm the split empirically: CSE-CIC-IDS2018's balanced dataset is
25,971+25,971=51,942 rows (Figure 7); the hybrid model's confusion matrix (Figure 16) sums to
15,583 test rows; `51,942 × 0.30 = 15,582.6 ≈ 15,583`. The actual split is 70:30. `paper_mode`
uses 70:30 (`split.splitters.paper_mode_split(train_frac=0.70)`); Algorithm 1's "80:20" is documented
here as a transcription error, not implemented. `honest_mode` does not use a single split at all
— see DEV-13.
**Impact on reproduction:** none — 70:30 is the number that actually reproduces the paper's own
reported totals, not an alternative to them.

**Amendment 2026-10-01** *(original text above stays as written)*
- The "≈" in the check above can be made exact. Under the **assumption** that the split was
  `sklearn.model_selection.train_test_split(test_size=0.3)` — so `n_test = ceil(0.3·n)`
  `[VERIFIED: tests/unit/test_library_assumptions.py, scikit-learn 1.9.1]` (the library rule is
  `n_test = ceil(0.3n)`; that the paper used `train_test_split` remains an assumption) —
  `n = 51,942` gives `ceil(15,582.6) = 15,583`, exactly Figure 16's total
  `[PAPER-ARITHMETIC]`. (`round()` gives the same value for this one dataset, so CSE alone cannot
  discriminate ceil from round; the other three datasets' ranges are in DEV-10.)
- `paper_mode` split stays 70:30. Nothing in the original decision changes.

---

### DEV-03 · FILL · CIC-IDS2017 subsampling method is unstated
**Paper:** §3.2's "stratified random sampling, frac=0.002" paragraph names only
CSE-CIC-IDS2018. CIC-IDS2017's raw size (~2.83M rows) is never restated, and Table 4's
post-processing total (56,614 rows) has no documented path from the raw files to that count.
**Problem:** The second-largest dataset in the paper has an unreproducible subsampling step.
**Ours:** `data.cic_ids2017.load(frac=...)` applies the identical stratified-sampling protocol
documented for CSE-CIC-IDS2018, with `frac` chosen (and recorded in
`configs/cic_ids2017.yaml`) to land our per-class counts as close as achievable to Table 4's.
Achieved vs. paper counts are reported side by side in `docs/EXPERIMENTS.md`, not silently
presented as a match.
**Impact on reproduction:** CIC-IDS2017 rows in `RESULTS.md` measured under our own subsampling
are not guaranteed to land on Table 8's exact numbers even with an otherwise faithful
`paper_mode` pipeline — this is inherent to the paper's gap, not a bug in ours.

**Amendment 2026-10-01** *(original text above stays as written)*
- **Leading hypothesis (not yet a fact): CIC-IDS2017's Table 4 is `round(0.02 × full-class-count)`,
  i.e. `frac = 0.02`, not CSE-CIC-IDS2018's 0.002.**
  - `[EXTERNAL]` (class counts from
    <https://deapsecure.gitlab.io/deapsecure-lesson02-bd/x30-case-network-flow/30-intrusion-analytics/index.html>;
    the `×0.02` arithmetic is `[PAPER-ARITHMETIC]`): DDoS 128,027 → 2,561 · DoS Hulk 231,073 →
    4,621 · slowloris 5,796 → 116 · Slowhttptest 5,499 → 110 · GoldenEye 10,293 → 206 ·
    Heartbleed 11 → 0 (absent from Table 4). All six match Table 4.
  - `[RECALLED, unverified]`: BENIGN 2,273,097 → 45,461 · PortScan 158,930 → 3,179 · FTP-Patator
    7,938 → 159 · SSH-Patator 5,897 → 118 · Bot 1,966 → 39 · Web BF 1,507 → 30 · XSS 652 → 13 ·
    Infiltration 36 → 1 · SQL Injection 21 → 0.
- **Confirm at M2** against the real CIC-IDS2017 files before `configs/cic_ids2017.yaml` pins
  `frac`. Until then this entry's "Ours" (search for the `frac` that best matches) stands, with
  0.02 as the first candidate. Tracked as `PROJECT_STATE.md` Q1.

---

### DEV-04 · FILL · Feature selection extended to NSL-KDD and UNSW-NB15
**Paper:** Pearson correlation (>90% drop) + mutual-information top-30 selection (§3.2, Figures
8–9) is documented and illustrated only for CSE-CIC-IDS2018 and CIC-IDS2017. NSL-KDD and
UNSW-NB15 get no stated feature-selection step at all.
**Ours:** `features.correlation.drop_correlated()` and `features.mutual_info.select_top_n()` are
applied to all four datasets with the same 0.90 threshold, `N = min(30, n_features_after_corr)`
for NSL-KDD/UNSW-NB15 (`docs/ARCHITECTURE.md` §features). We report the resulting feature counts
and MI rankings for NSL-KDD/UNSW-NB15 that the paper omits.
**Impact on reproduction:** `paper_mode` for NSL-KDD/UNSW-NB15 is therefore *our* best-effort
reconstruction of a step the paper never actually describes performing — flagged as such
everywhere these two datasets' `paper_mode` numbers appear.

---

### DEV-05 · FILL · Hyperparameters for the 10 baseline models and 3 DL models
**Paper:** No hyperparameters are given for KNN, Decision Tree, SVM, Gradient Boosting, Kernel
SVM, AdaBoost, Naive Bayes, or Logistic Regression (`docs/PAPER_NOTES.md` §3.3 [GAP]). CNN/ANN/MLP
get only "200 epochs" (§5.1); no layer count, unit count, activation, optimizer, or learning rate.
**Ours:** `scikit-learn`'s current defaults for every baseline, pinned and recorded in
`configs/model_defaults.yaml` (so a dependency upgrade cannot silently change a result). A small,
fixed CNN/ANN/MLP architecture (documented in `models/deep.py` once built), identical across all
four datasets, trained for 200 epochs as stated.
**Impact on reproduction:** every baseline/DL number we report is only as comparable to Tables
7–10 as "same algorithm family, unknown whether same configuration" allows — this is inherent to
the paper's gap.

---

### DEV-06 · FIX · CNN/ANN/MLP rows are identical across all four result tables
**Paper:** Tables 7, 8, 9, and 10 each report CNN=98.22/98.25/98.21/98.22/99.51/0.49/1.79,
ANN=97.73/97.79/97.72/97.73/99.49/0.51/2.28, MLP=97.98/98.03/97.98/97.98/99.42/0.58/2.02 —
byte-identical across all four datasets, which differ in size, class balance, and selected
features. §5.1's prose additionally gives a *third*, different set of CIC-IDS2017 DL numbers
(99.71/98.51/99.29 accuracy) that matches neither Table 8 nor any other table
(`docs/PAPER_NOTES.md` §5.1 [FLAW]).
**Problem:** Independently trained deep models cannot plausibly produce identical metrics to two
decimal places across structurally different datasets. This reads as one results block reused
across tables.
**Ours:** We train CNN/ANN/MLP separately per dataset (DEV-05's architecture) and report our own
`measured` numbers. All three of the paper's conflicting number sets are preserved in
`RESULTS.md` as `paper_reported`, each flagged with this entry's ID, rather than silently picking
one.
**Impact on reproduction:** our own DL numbers are expected to differ from all three paper-stated
versions, and across our own four datasets from each other — that divergence is the finding, not
a failure to reproduce.

**Amendment 2026-10-01** *(original text above stays as written)*
- Beyond "identical across tables is implausible", each of the three rows is **internally
  impossible** `[PAPER-ARITHMETIC]`. For any class prevalence `p`: `Acc = p·TPR + (1−p)·TNR` and
  `Prec = p·TPR / (p·TPR + (1−p)·FPR)`. Solving each for `p` from the printed row:

  | Row | `p` implied by Accuracy | `p` implied by Precision |
  |---|---|---|
  | CNN | 0.992 | 0.219 |
  | ANN | 0.994 | 0.188 |
  | MLP | 1.000 | 0.228 |

  No single prevalence satisfies both, so these rows cannot be the output of any one confusion
  matrix, independent of the cross-table duplication. (Rows are 4-decimal roundings; the gaps are
  far larger than rounding error.)
- Our own DL numbers (M6) are therefore not compared to these rows as targets; they are quoted as
  `paper_reported`, flagged "internally inconsistent".

---

### DEV-07 · FIX · Table 10 Logistic Regression F1-score arithmetic error
**Paper:** Table 10 (UNSW-NB15), Logistic Regression row: Precision=93.84%, Recall=99.66%,
F1-score=99.66%.
**Problem:** By Eq. 4, `F1 = 2·P·R/(P+R) = 2(93.84)(99.66)/(93.84+99.66) ≈ 96.66%`, not 99.66%.
The listed F1 is identical to Recall digit-for-digit — a copy-paste/fill-down error, not a
different (if unusual) F1 definition.
**Ours:** `eval.metrics.f1()` always computes Eq. 4 from precision and recall directly, so this
class of error cannot occur in our own output by construction (`docs/ARCHITECTURE.md` §eval).
The paper's erroneous 99.66% is recorded in `RESULTS.md` as `paper_reported`, annotated with the
corrected value.
**Impact on reproduction:** none on our own numbers; flagged so a reader comparing our
Logistic Regression F1 against Table 10 does not assume we made the error.

**Amendment 2026-10-01** *(original text above stays as written)*
- **Second instance** `[PAPER-ARITHMETIC]`: Table 10 **KNN** row, `P = .9630`, `R = .9556` →
  Eq. 4 gives `F1 = .9593`; the paper prints `.9553`. (Unlike the LR row, this is not a
  fill-down from Recall; cause unknown, possibly a digit transposition.)
- Re-checked all 56 `paper_reported` table rows (14 models × 4 datasets, tolerance 0.0015): these
  two are the **only** Eq. 4 violations. `RESULTS.md` carries the KNN flag as a new appended line.

---

### DEV-08 · FIX · `Dst Port`/`Destination Port` as a likely shortcut feature
**Paper:** `Dst Port` (CSE-CIC-IDS2018) and `Destination Port` (CIC-IDS2017) rank first by
mutual information (§3.2, Figures 8–9); by SHAP (§5.2, Figures 25–26) `Destination Port` is
first on CIC-IDS2017 but `Dst Port` is **second** on CSE-CIC-IDS2018, behind `Fwd Pkt Len Max`
`[PDF-CHECKED p24]` `[FIGURE]`. It is in the top two of every ranking the paper produces.
*(Session 3 replaced the original wording "first by SHAP in every feature-importance analysis",
which the PDF does not support.)*
**Problem:** In the CIC-family testbeds, destination port is a documented artifact of how attack
tools were launched (fixed target ports per attack script), not necessarily attacker behaviour a
real adversary cannot trivially vary. A model leaning on it may be partly fitting the testbed,
not APT behaviour, and would not generalize to attackers who randomize target ports.
**Ours:** `honest_mode` reports every dataset's metrics twice — with and without the
dataset-specific port-number feature — via a dedicated ablation path in `bench/harness.py`, to
quantify how much of the reported accuracy depends on it.
**Impact on reproduction:** `paper_mode` keeps the feature, unablated, to match Tables 7–10
exactly; the ablation is an `honest_mode`-only addition.

---

### DEV-09 · FILL · Semantics of `combo`'s `SimpleClassifierAggregator(method='average')`
**Paper:** Algorithm 1 names the class and method but gives no implementation detail.
**Ours:** Implemented as soft-voting: average the `predict_proba` output of
`RandomForestClassifier` and `XGBClassifier`, each independently fit on the training fold. This
is the only reading consistent with the paper's own AUC-ROC curves for the hybrid model (an AUC
needs a continuous score, not a hard vote) — `docs/NOTATION.md`.
**Impact on reproduction:** low — soft-voting over two tree-ensemble probability outputs is the
standard meaning of "average aggregation" for this kind of combiner; an alternative reading (hard
majority vote) is inconsistent with the ROC figures and was not implemented.

**Amendment 2026-10-01** *(original text above stays as written and is now known to be wrong
in its rationale and its choice; it is kept visible on purpose)*
- `[SOURCE-READ]` combo 0.1.3 (`combo/models/classifier_comb.py`, fetched with
  `pip download combo==0.1.3 --no-deps --no-binary :all:` on 2026-10-01),
  `SimpleClassifierAggregator.predict()`: fills `all_scores[:, i] = clf.predict(X)` (**hard 0/1
  labels**), applies `average(...)` across estimators, and returns
  `(agg_score >= self.threshold).astype('int')` with default `threshold=0.5`. With exactly two
  estimators and `method='average'` this is an **OR rule**: attack iff RF *or* XGB says attack
  (mean ∈ {0, 0.5, 1}, `>= 0.5`). `predict_proba()` is a separate method that averages
  `predict_proba` (soft).
- `[PAPER-ARITHMETIC]` The paper's hybrid "AUC" legend equals `(TPR+TNR)/2` of the hard-label
  confusion matrix to 6 digits in all six cases tested (hybrid ×4, RF and KNN on CSE-CIC-IDS2018;
  Figs 11–24). So the paper's AUC is **balanced accuracy on hard predictions**, not ranking
  quality; this also matches the ROC figures being single-vertex polylines (Figs 12, 14, 18, 20,
  22, 24). `[FIGURE]` confirmed in session 3 by inspecting each figure (pp. 15, 19, 20, 22, 23):
  every curve is (0,0) -> one interior point -> (1,1). Legend digits and matrices `[PDF-CHECKED]`.
  See DEV-15.
- Consequence: the original rationale ("an AUC needs a continuous score") is **false**, and soft
  voting is **not** what combo's `predict()` does.
- `[PAPER-ARITHMETIC]`, weaker support only: hybrid recall exceeds both standalone RF and
  standalone XGB recall on all four datasets (Tables 7–10), which an OR rule produces and soft
  voting does not guarantee. Not proof: the standalone baselines' hyperparameters are unknown.
- **Decision now in force.** `paper_mode` default = **combo behaviour**: hard-label mean of the two
  estimators, thresholded at 0.5 (= OR for two estimators). **Soft voting (average of
  `predict_proba`) is a documented *variant*** (`aggregation="soft"`), reported alongside. Comparing
  the two is recorded as a **candidate contribution** (ROADMAP, not yet scheduled).
- **Open question (Q5):** which combo version the paper used is unknown. Re-verify against the
  pinned version at M5 (the hybrid implementation milestone).

---

### DEV-10 · FILL · Post-SMOTETomek balanced counts for CIC-IDS2017/NSL-KDD/UNSW-NB15
**Paper:** Exact balanced class counts after SMOTETomek are stated only for CSE-CIC-IDS2018
(25,971/25,971, Figure 7). The other three datasets' balanced totals are never given directly.
**Ours:** Back-calculated approximate *test-set* totals from the hybrid model's confusion
matrices (Figures 19/21/23): CIC-IDS2017 ≈ 26,716; NSL-KDD ≈ 17,332; UNSW-NB15 ≈ 12,781. Our own
pipeline reports its actual achieved balanced counts for all four datasets in
`docs/EXPERIMENTS.md`, compared against these back-calculated figures where no better paper
number exists.
**Impact on reproduction:** these three datasets' exact pre-split balanced sizes are a best-effort
reconstruction, not a paper-stated target — treated as such everywhere they're cited.

**Amendment 2026-10-01** *(original text above stays as written)*
- Assumption **A** (stated, not verified): the split was `train_test_split(test_size=0.3)`, so
  `n_test = ceil(0.3·n)` (see DEV-02). Then the balanced pre-split size `n` lies in
  `[PAPER-ARITHMETIC]`:

  | Dataset | Test rows | `n` range |
  |---|---|---|
  | CSE-CIC-IDS2018 | 15,583 | 51,941 – 51,943 (paper states 51,942: consistent) |
  | CIC-IDS2017 | 26,716 | 89,051 – 89,053 |
  | NSL-KDD | 17,332 | 57,771 – 57,773 |
  | UNSW-NB15 | 12,781 | 42,601 – 42,603 |

  This tightens "cannot derive exactly" to a 3-row window per dataset *if A holds*.
- **[Superseded by Amendment 2 below: the size argument rests on a false premise; the
  prevalence anomaly stands.]** **UNSW-NB15 does not reconcile (OPEN QUESTION, Q4)** `[PAPER-ARITHMETIC]`: Table 6 lists
  61,472 attack + 19,488 normal = 80,960. The hybrid test matrix has 7,090 positives, implying
  ≈ 23.6k positives after balancing (7,090 / 0.3). SMOTETomek cannot shrink the 61,472 majority
  to ≈ 23.6k, so Table 6 is probably not the data that was split. No explanation is offered here.

**Amendment 2 2026-10-01 (session 4)** *(supersedes the UNSW bullet above; it stays visible)*
- **The false premise.** That bullet treated Table 6 as the input to SMOTETomek. Tables 2–6 are
  **pre-cleaning** counts (stage S1, `docs/ARCHITECTURE.md` D5): the paper removes duplicates, NaN
  and infinities *before* balancing (§3.2). Deduplication alone could shrink UNSW's 80,960 rows to
  about 42.6k, so no "SMOTETomek cannot shrink 61,472" conclusion follows, and nothing is implied
  about "the data that was split".
- **What survives untouched:** the **prevalence anomaly** (DEV-14 amendment): test positives .463
  (NSL-KDD) and .555 (UNSW-NB15) against ≈ .50 expected after a default `SMOTETomek`.
- **`[HYPOTHESIS]` H-nobalance:** for NSL-KDD and UNSW-NB15 the paper's final `n` is just the
  **deduplicated** size, with no class-balancing effect.
- **Test (M2/M3), falsifiable:** apply the paper's cleaning to the real data and **do not
  resample**. If the row count lands in NSL-KDD `n ∈ [57,771, 57,773]` and UNSW-NB15
  `n ∈ [42,601, 42,603]` (the Amendment-1 windows, assumption A), H-nobalance is **supported**. If
  not, it is **rejected**. A hit is supporting evidence only for the size; it does not by itself
  explain why the prevalence is off. Tracked as `PROJECT_STATE.md` Q4.

---

### DEV-11 · POLICY · No operational adversarial-evasion tooling
**Paper:** Not addressed by the paper (no adversarial-robustness section).
**Ours:** Any adversarial-robustness extension (`docs/ROADMAP.md` M10, stretch) is restricted to
offline feature-vector perturbation and re-scoring, in-process, never traffic generation against
any real or simulated target. See CLAUDE.md §2.
**Impact on reproduction:** none — this is a scope boundary on an extension, not a deviation in
any reproduced number.

---

### DEV-12 · POLICY · No new "real APT" data acquisition
**Paper:** §6 names the absence of "real latest APT attack samples" as a limitation and states an
intent to build an updated dataset as future work.
**Ours:** We do not acquire, scrape, or synthesize new malicious traffic/malware samples of any
kind. This project stays within the four named public benchmark datasets. See CLAUDE.md §2.
**Impact on reproduction:** none — the paper's own four datasets are what Tables 7–10 are built
from; this entry only forecloses one direction of future work the paper itself flags.

---

### DEV-13 · ADD · Stratified k-fold cross-validation with multiple seeds
**Paper:** Every number in Tables 7–10 comes from a single train/test split, no repeated runs, no
reported variance (`docs/PAPER_NOTES.md` §5 [FLAW]).
**Ours:** `honest_mode` runs stratified k-fold CV (`split.splitters.honest_mode_folds()`, default k=5)
across multiple seeds, reporting mean ± std per metric.
**Impact on reproduction:** `paper_mode`'s single-split numbers are unaffected and remain the
primary reproduction target; `honest_mode`'s CV numbers are reported alongside, never merged into
the same column.

---

### DEV-14 · ADD · PR-AUC under the natural (unbalanced) class prior
**Paper:** Every evaluation happens on a SMOTETomek-balanced ~50/50 test set; no result anywhere
reflects any dataset's true class prior (CSE-CIC-IDS2018's is ≈83:17 benign:attack per Table 3;
`docs/PAPER_NOTES.md` §5 [FLAW]).
**Ours:** `honest_mode` additionally reports PR-AUC evaluated with the test fold's natural,
un-resampled class prior (`eval.metrics.pr_auc()`, `docs/NOTATION.md`), alongside — never instead
of — the paper-faithful balanced-test-set metrics.
**Impact on reproduction:** none on `paper_mode`; this is a new metric, not a replacement for any
existing one.

**Amendment 2026-10-01** *(original text above stays as written)*
- The blanket "balanced ~50/50 test set" is **wrong for two of four datasets**
  `[PAPER-ARITHMETIC]`. Test prevalence (positives / n) from the hybrid confusion matrices:
  CSE-CIC-IDS2018 .498 · CIC-IDS2017 .502 · **NSL-KDD .463 · UNSW-NB15 .555**. With
  σ ≈ √(0.25/n) ≈ 0.4%, NSL-KDD and UNSW-NB15 sit ≥ 9σ from 0.5 (|z| = 9.6 and 12.4); the other
  two are within 1σ.
- `[VERIFIED: tests/unit/test_library_assumptions.py, scikit-learn 1.9.1, imbalanced-learn 0.14.2]` imbalanced-learn's default `SMOTETomek` ends exactly balanced (CSE shows
  25,971/25,971, consistent). If so, NSL-KDD and UNSW-NB15 were **not processed as the paper
  describes** (Q4). Hence the paper's evaluation is "balanced" only for CSE-CIC-IDS2018 and
  CIC-IDS2017; for the other two it is a different, unstated class mix.

---

### DEV-15 · FIX · Paper's "AUC" is hard-label balanced accuracy
**Paper:** §4 describes AUC-ROC as threshold-swept TPR vs FPR; §5.1 and Figures 12/14/18/20/22/24
quote AUC values (e.g. 98.91% for the CSE-CIC-IDS2018 hybrid).
**Problem:** Every one of the six legends equals `(TPR+TNR)/2` of the hard-label confusion matrix
to 6 digits `[PAPER-ARITHMETIC]` (legend digits and matrices `[PDF-CHECKED]`; all six curves are
single-vertex polylines `[FIGURE]`, pp. 15, 19, 20, 22, 23) — balanced accuracy on 0/1 predictions,
not a ranking metric
(see DEV-09's amendment). It cannot be compared with a score-based ROC-AUC.
**Ours:** `paper_mode` reports it exactly that way, labelled **"AUC (paper definition)"**, computed
in `eval.metrics` from the hard-label confusion matrix. `honest_mode` additionally reports
score-based **ROC-AUC** and **PR-AUC** (DEV-14) from `predict_proba`. The three are never put in
one column.
**Impact on reproduction:** the paper's six AUC numbers are reproduced under the paper's own
definition; any "AUC" in our honest tables is a different, named quantity.

---

### DEV-16 · FILL · NSL-KDD sampling protocol
**Paper:** Table 5 gives post-processing class counts (59,406 rows total); no source files or
sampling method are stated (`docs/PAPER_NOTES.md` §3 [GAP]).
**Ours (hypothesis, `[RECALLED]`, unverified):** Table 5 ≈ 40% of `KDDTrain+ ∪ KDDTest+`.
Recalled counts (normal/DoS/probe/R2L/U2R): Train+ 67,343/45,927/11,656/995/52, Test+
9,711/7,458/2,421/2,754/200, combined 77,054/53,385/14,077/3,749/252. `0.4×` combined =
30,821.6/21,354.0/5,630.8/1,499.6/100.8 vs Table 5's 30,821/21,354/5,630/1,500/101: every class
within 1 row, but the rounding is **not uniform** (floor, floor, floor, ceil, ceil), so this is a
hypothesis, not a rule. Total: 59,406 vs `0.4 × 148,517 = 59,406.8`. The arithmetic on the recalled
numbers is checked by `docs/evidence/paper_arithmetic.py`; the numbers themselves are not.
`data.nsl_kdd.load()` will take both files and a `frac` parameter, and report achieved vs Table 5
counts. **Confirm against the real files at M2.**
**Impact on reproduction:** NSL-KDD `paper_mode` counts are a best-effort reconstruction (cf. DEV-04,
DEV-10); see also Q4 (NSL-KDD's test prevalence .463 is not what imblearn's default balancing
produces).
**Amendment (session 08, `[VERIFIED-DATA]`):** the files were obtained from a byte-identical mirror
set, not from the withdrawn official download (provenance and `origin_status` in
`docs/evidence/provenance/nsl_kdd.json`, `CLAUDE.md` §2b rule 6). Measured line counts equal the
recalled totals: KDDTrain+ 125,973 and KDDTest+ 22,544 (sum 148,517); class counts are still
unmeasured (M2a).

**Amendment 2 (session 09, `[VERIFIED-DATA]`; sidecar `results/logs/data_nsl_kdd_9a5aae96ebc45771.json`,
criteria pre-registered in commit 14cffb7 before any count was computed; `[PDF-CHECKED]` Table 5 =
30,821 / 21,354 / 5,630 / 1,500 / 101, identical to the values quoted above):**
- **D0, recall confirmed.** All 10 recalled cells equal the data (Train+ 67,343 / 45,927 / 11,656 /
  995 / 52; Test+ 9,711 / 7,458 / 2,421 / 2,754 / 200 for normal/DoS/Probe/R2L/U2R), so the combined
  `[RECALLED]` counts 77,054 / 53,385 / 14,077 / 3,749 / 252 are now `[VERIFIED-DATA]`. This
  also audits the label mapping of DEV-18 (see the disputed labels there).
- **D1, NOT-EXACT.** With round-half-up, `round(0.4 N_c)` = 30,822 / 21,354 / 5,631 / 1,500 / 101,
  i.e. normal +1 and Probe +1 against Table 5. The "rounding is not uniform" remark above is
  confirmed: truncation would hit normal, DoS and Probe, but would give R2L 1,499 and U2R 100.
- **D2, H40 SUPPORTED, but narrowly.** On the grid f in [0.30, 0.50] step 0.0001, F (every class
  within 1 row of Table 5) is the single point {0.4}; no f gives an exact match.
- **D3, H-nobalance REFUTED for both variants (Q4, NSL-KDD part).** Deduplicating S0 on the 41
  features plus the label removes 610 rows (148,517 to 147,907). V1 (dedupe, then sample at 0.4)
  gives n = 59,164 for all 20 seeds, share .4796; V2 (sample, then dedupe) gives n = 59,303 to
  59,326, share .4805 to .4806. The target was n in [57,771, 57,773] and share .4634 +- .01:
  0/20 hits each. The prevalence anomaly (.463) is therefore **not** explained by this cleaning.
  No other variant was tried (pre-registered rule).

**Amendment 3 (session 10, POST-HOC; sidecar `results/logs/data_nsl_kdd_perfile_ed44a12351a2742b.json`,
criteria E1-E3 pre-registered in commit 7cedbdf before the script ran; `[PDF-CHECKED]` Table 5 re-read
from the PDF):** the hypothesis H40-file (Table 5 = sum over `KDDTrain+` and `KDDTest+` of
round-half-up(0.4 x n_{file,c})) was derived by hand after D1 came back NOT-EXACT, so it is
**exploratory** until it is confirmed on independent data. Its pre-registered confirmation is a
prediction for CIC-IDS2017's per-day files at M2c, where scope = per file must beat scope = global.
- **E1, EXACT `[VERIFIED-DATA]`.** Per file, round-half-up(0.4 n): Train+ 26,937 / 18,371 / 4,662 /
  398 / 21; Test+ 3,884 / 2,983 / 968 / 1,102 / 80 (normal/DoS/Probe/R2L/U2R). Sums 30,821 / 21,354 /
  5,630 / 1,500 / 101 = Table 5 in all five categories (diff 0), total 59,406 = Table 5's total.
- **E2, informational `[VERIFIED-DATA]`.** On f in [0.30, 0.50] step 0.0001, scope global matches
  Table 5 exactly for no f under any of half-up, half-even, floor, ceil. Scope per-file matches
  only at f = 0.4, under half-up and under half-even (floor and ceil: none). So (per-file, half-up,
  0.4) is **not** the only exact match in scope per-file: half-even coincides with it because
  4n/10 can never be an exact .5 tie, so the two rules cannot differ at f = 0.4. The data cannot
  tell half-up from half-even.
- **E3, informational `[VERIFIED-DATA]`.** Neither file contains an internal duplicate under the D3
  key (41 features + raw label): dedupe removes 0 rows from Train+ (125,973) and 0 from Test+
  (22,544); the 610 duplicates of D3 are all cross-file. W1 (per-file dedupe, then per-file 0.4)
  therefore gives n = 59,406 for every seed, attack share .4812. W2 (per-file 0.4 per seed, then
  dedupe over the concatenation) gives n = 59,292 to 59,330, share .4804 to .4807. Against the
  n window of PAPER_NOTES §3.2 (n in [57,771, 57,773], share .4634): residual n = +1,633 rows (W1) and +1,519 to
  +1,557 rows (W2); residual share +.0178 (W1) and +.0170 to +.0173 (W2). **This gap is
  unexplained and is carried to M3** as hypothesis H-ST (SMOTETomek, run on the sampled set,
  accounts for it); it is not tested here (SMOTETomek was deliberately not run).
- Consequence: Table 5 is the output of per-file stratified sampling at 0.4 with no further
  cleaning, so it is a stage-S1 count (D5), not post-balancing. See the DEV-18 amendment for
  the loader consequence.

---

### DEV-17 · FILL · Where `paper_mode` fits selection and scaling
**Paper:** Figure 1 orders the stages: preprocessing -> SMOTETomek -> train/test split -> feature
extraction and standardization -> classifier. §3.2's bullet order agrees. The paper never states
*on which rows* the correlation filter, the MI ranking and the scaler are fitted (also
`docs/PAPER_NOTES.md` §3 [GAP]: no code, no seeds).
**Ours:** `paper_mode` follows the stage order literally and fits the constant-column dropper,
`Protocol` encoder, correlation filter, MI selector and scaler on the **train split** (post
SMOTETomek, post 70:30 split), then applies them unchanged to the test split. The leak in
`paper_mode` is therefore exactly the pre-split SMOTETomek (DEV-01) and nothing more. The stage
order is in `docs/ARCHITECTURE.md` D4.
**Impact on reproduction:** if the paper actually fitted selection or scaling on the full data,
our `paper_mode` is slightly *less* leaky than the original, and feature rankings (Target 5) may
shift a little; this is unknowable from the paper and is stated as such wherever those rankings
are compared.

---

### DEV-18 · FILL · NSL-KDD schema, category mapping, rounding rule, concatenation
**Paper:** says only that NSL-KDD has "42 features ... with a class label" and gives Table 5 class
counts (`docs/PAPER_NOTES.md` §3 [GAP]); it names no files, no category mapping, no sampler.
**Ours (`src/apt_ids/data/nsl_kdd.py`, `sampling.py`):**
- **Schema.** Each file line has exactly 43 comma-separated fields: the 41 standard KDD feature
  names, `label`, `difficulty`. `difficulty` is dropped on load (it is an annotation by the
  dataset authors, not a flow feature). The raw `label` string is kept as `attack_type`;
  `attack_category` in {normal, DoS, Probe, R2L, U2R} is added; the binary `label` (0 = normal,
  1 = any attack) is the paper's label. The category is used only for stratification and
  reporting, never as the label. So "42" in the paper is read as 41 features + label.
- **Concatenation.** `KDDTrain+` then `KDDTest+`, plain concatenation with a fresh index: no
  set-union; a `source_file` metadata column was added in session 12 (Amendment 2). (Duplicates between and within the files are left in at
  S0; removing them is a cleaning step, S2.)
- **Rounding rule.** `stratified_sample` takes exactly `round_half_up(frac, N_c)` rows per class,
  computed in exact decimal arithmetic (`floor(frac * N_c + 1/2)`, `frac` read as its shortest
  decimal), not Python's round-half-to-even. Counts depend only on `frac` and `N_c`, never on the
  seed. Classes rounding to 0 are dropped and reported. Whether the paper rounded, floored or
  did something else is unknown (see the DEV-16 amendment, D1).
- **Mapping (`[RECALLED]`, built from public documentation, fixed before any count was seen).**
  Label set actually present: 22 labels in Train+ (21 attacks), 38 in Test+ (37 attacks), 40 in
  the union (39 attacks). Sources: **A** = github.com/thinline72/nsl-kdd README; **B** = the text of
  arXiv:2112.02080 ("Improving the Reliability of Network Intrusion
  Detection Systems through Dataset Integration"), R2L/U2R lists; **C** = the `attack_types`
  dict in github.com/kahramankostas/Multi-class-attack-detection-on-NSL-KDD-dataset-using-TabTransformer.
  The 21 Train+ attacks are categorised identically in A and C (and are the standard KDD Cup 99
  list). The 17 Test+-only labels:

  | Category | Test+-only labels | Sources |
  |---|---|---|
  | DoS | apache2, mailbomb, processtable, udpstorm | A, C |
  | Probe | mscan, saint | A, C |
  | R2L | named, sendmail, snmpguess, xlock, xsnoop | A, B, C |
  | R2L (disputed) | snmpgetattack, worm | A, B say R2L; C says DoS |
  | U2R | ps, sqlattack, xterm, httptunnel | A, B, C (a web search snippet from another paper also lists httptunnel under R2L; ignored) |

  Decision: A and B (two sources) over C, fixed before the data were counted. **Post-hoc audit
  (D0):** the data have snmpgetattack = 178 and worm = 2 in Test+; our mapping reproduces the
  recalled Test+ R2L = 2,754 and DoS = 7,458, whereas C's mapping would give R2L 2,574 and DoS
  7,638. This is consistent with A/B but is not independent proof, since the recalled counts
  are themselves a recollection of published tallies.
**Impact on reproduction:** the category enters only stratified sampling at S1 and reporting. The
binary label is unaffected by any of the mapping choices above (all are attacks).

**Amendment (session 10, POST-HOC, conditional on DEV-16 Amendment 3 E1 = EXACT, which it is):**
if H40-file holds, S1 for NSL-KDD must sample `KDDTrain+` and `KDDTest+` **separately** (per file,
stratified by category, f = 0.4, half-up) and concatenate; sampling the concatenation S0 as
`nsl_kdd.load()` does today gives 30,822 / 21,354 / 5,631 / 1,500 / 101 (DEV-16 D1) and does not
reproduce Table 5. `nsl_kdd.load()` returns S0 with **no source-file marker**, so the per-file rule
cannot be applied to its output. **Open design item for the planner** (the loader was deliberately
not changed in session 10): options include a provenance column, a `load` that returns the two
frames, or per-file sampling inside the loader. The choice touches the `LoadedDataset` contract
(`docs/ARCHITECTURE.md` `data/`), so it should be settled before the second loader fixes the shape.
Since H40-file is POST-HOC, nothing should be built on it as settled until M2c tests the same
scope-per-file prediction on CIC-IDS2017.

**Amendment 2 (session 12, planner decisions; closes Q6; code in `data/contract.py`, `sampling.py`,
`nsl_kdd.py`).** Decisions 1-5, verbatim from the planner, each with its rationale:
1. *Every dataset loader returns S0 with a `source_file` column (category dtype; value = the file stem as
   it exists on disk, e.g. "KDDTrain+", "KDDTest+"), in original concatenation order.* Rationale: the
   per-file rule needs the file of origin on every row, and one frame keeps the single-frame contract.
2. *`LoadedDataset` gains `metadata_columns: tuple[str, ...]` (default `()`), which for NSL-KDD is
   `("source_file",)`. Metadata columns are never features, never part of a dedupe key, never seen by any
   model. `LoadedDataset` exposes ONE way to get the feature list (`feature_columns()`) that excludes
   label, category, raw-label (attack_type) and metadata columns. Downstream code must use it.*
   Rationale: a provenance column that can leak into X or a dedupe key would silently change results.
   (Own naming: the raw-label column is carried as `raw_label_column`, default `None`.)
3. *`stratified_sample(frame, by, frac, seed, *, within=None, rounding="half_up")`; `rounding` is
   "half_up" or "half_even", both on exact decimal arithmetic. With `within=col`, the per-class count is
   round(frac * n) computed separately for each (group, class) cell, results concatenated in original row
   order. Counts never depend on the seed. Cells that round to 0 are dropped and reported at (group,
   class) granularity. A missing `within` column, or NaN in it, raises `LoaderError`.* Rationale: the
   paper's rounding rule is unknown; pandas `DataFrame.sample(frac=)` rounds with Python `round()`
   (half-even on floats); E2 showed the two rules coincide at 0.4 on NSL-KDD (4n/10 cannot be an exact
   tie); ties ARE possible at 0.02 and 0.002 (CIC-IDS2017, CSE-CIC-IDS2018), so M2c/M2d pre-register both.
4. *`load()` stays S0-only. Sampling (S1) is never done inside a loader.* Rationale: keeps S0 and S1 as
   separate, separately-countable stages (D5). Consequence: `nsl_kdd.load()` no longer samples; it
   ignores `config.sample_frac` (documented and tested); the caller applies `stratified_sample`.
5. *Row filters (dedupe etc.) compute their key from feature + label columns only, never metadata
   columns.* Rationale: `source_file` differs between otherwise identical cross-file duplicates (610 in
   NSL-KDD, D3), so including it would hide exactly the duplicates cleaning must remove. Code lands with
   `preprocess/`; the rule is in `docs/ARCHITECTURE.md` and D6 item 5.

Rejected alternatives: **returning a dict of parts** (one frame per file) breaks the single-frame
contract every downstream stage relies on; **sampling inside `load()`** blurs S0 and S1 and makes the
pre-cleaning counts unobservable.
Verification: with `within="source_file"`, `half_up`, f = 0.4, `load()` output reproduces Table 5
(30,821 / 21,354 / 5,630 / 1,500 / 101) in a `data`-marked test; the frozen scripts' numerical
content is unchanged (session 12 file).
