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
**Ours:** `balance.smote_tomek.balance(X, y, mode)`. `mode="paper"` reproduces the leaky order
exactly, on purpose, so Tables 7–10's numbers can be matched. `mode="honest"` splits first
(DEV-02's `eval.cv`), then fits `SMOTETomek` on the training fold only; the test fold is never
resampled.
**Impact on reproduction:** `paper_mode` is unaffected — this entry exists precisely so the leaky
number and the leakage-free number can sit side by side, never so one replaces the other.

---

### DEV-02 · FIX · Train/test split ratio — 70:30 vs. Algorithm 1's 80:20
**Paper:** Prose (§3.2) states "70:30 (training and testing) ratio." Algorithm 1's pseudocode
(page 14) states `splitdata(80:20)`. These contradict each other.
**Problem:** Unresolved, every number in Tables 7–10 is ambiguous about which split actually
produced them.
**Ours:** We independently confirm the split empirically: CSE-CIC-IDS2018's balanced dataset is
25,971+25,971=51,942 rows (Figure 7); the hybrid model's confusion matrix (Figure 16) sums to
15,583 test rows; `51,942 × 0.30 = 15,582.6 ≈ 15,583`. The actual split is 70:30. `paper_mode`
uses 70:30 (`eval.cv.paper_mode_split(train_frac=0.70)`); Algorithm 1's "80:20" is documented
here as a transcription error, not implemented. `honest_mode` does not use a single split at all
— see DEV-13.
**Impact on reproduction:** none — 70:30 is the number that actually reproduces the paper's own
reported totals, not an alternative to them.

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

---

### DEV-08 · FIX · `Dst Port`/`Destination Port` as a likely shortcut feature
**Paper:** `Dst Port` (CSE-CIC-IDS2018) and `Destination Port` (CIC-IDS2017) rank first by
mutual information (§3.2, Figures 8–9) and first by SHAP (§5.2, Figures 25–26) in every
feature-importance analysis the paper performs.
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
**Ours:** `honest_mode` runs stratified k-fold CV (`eval.cv.honest_mode_folds()`, default k=5)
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
