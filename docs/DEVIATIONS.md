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

**Amendment 2 (session 15; `[VERIFIED-DATA]`; sidecar `results/logs/data_cic_ids2017_b13971f0deee8c64.json`;
criteria D0-D3 pre-registered in commit d9a38c0 before the script was run; `[PDF-CHECKED]` Table 4 re-read from
the PDF: 45,461 / 4,621 / 3,179 / 2,561 / 206 / 159 / 118 / 116 / 110 / 39 / 30 / 13 / 1, sum 56,614).**
Table 4 reconciliation; the leading hypothesis of the amendment above is now a measured result for this dataset.
- **D0, the `[RECALLED]` and `[EXTERNAL]` counts are confirmed.** All 46 cells (15 global classes, 8 files' class
  counts, 8 file row counts, the total) equal the data; the recalled global counts are `[VERIFIED-DATA]`, i.e.
  Benign 2,273,097; DoS Hulk 231,073; PortScan 158,930; DDoS 128,027; GoldenEye 10,293; FTP-Patator 7,938;
  SSH-Patator 5,897; slowloris 5,796; Slowhttptest 5,499; Bot 1,966; Brute Force 1,507; XSS 652; Infiltration 36;
  Sql Injection 21; Heartbleed 11 (total 2,830,743). Every attack class sits in exactly one day file.
- **D1, per-file scope EXACT, global scope NOT-EXACT.** At f = 0.02, sum over files of round(0.02 x N_{f,c})
  equals Table 4 in all 13 classes (total 56,614), under half-up and under half-even (no 0.02 x count is on a .5
  tie, so they coincide). Global round(0.02 x N_c) differs in exactly one class: Benign 45,462 against 45,461
  (total 56,615); every attack class agrees between the scopes. Heartbleed (11) and Sql Injection (21) round to
  0 in their files, which is why Table 4 lacks them (a consequence of the rule, not a separate test). The
  pre-registered prediction (components and outcome) held. **Caveat, stated in advance: the two scopes differ in
  ONE integer (the Benign count), so this is moderate, not strong, confirmation** of the per-file rule.
- **D2, informational.** On f in [0.0100, 0.0400] step 0.0001: per-file scope matches Table 4 exactly only at
  f = 0.02 (both roundings); global scope at no f.
- **Ours (replaces the original "best-effort `frac`" design):** S1 for CIC-IDS2017 is
  `stratified_sample(frame, "attack_category", 0.02, seed, within="source_file", rounding="half_up")` on the S0
  of `cic_ids2017.load()`, reproducing Table 4 exactly (a pre-cleaning count); `half_even` gives the same counts.
  `configs/cic_ids2017.yaml` will carry `sample_frac: 0.02` plus the per-file scope. The post-sampling size
  (D3) is *not* explained: see DEV-10 / Q4 (H-ST).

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

**Amendment 2026-10-06 (session 26, M6b, DEV-33).** The ablation path is `bench/ablation.py` (variant `ablation`: the port column removed before SMOTETomek and any selection; arms H0 and L\*; plus a port-alone check), not `bench/harness.py`, and it is run for the two datasets that have a port column (CIC-IDS2017 `Destination Port`, CSE-CIC-IDS2018 `Dst Port`) on the honest-mode frame with fold seeds 0-2; NSL-KDD and UNSW-NB15 have no port-number feature. Measured outcome: DEV-33 Outcome.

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

**Amendment 4 (session 15, CIC-IDS2017 replication of the post-hoc per-file rule; `[VERIFIED-DATA]`; sidecar
`results/logs/data_cic_ids2017_b13971f0deee8c64.json`; see DEV-03 Amendment 2).** The pre-registered
prediction of Amendment 3 was tested on independent data and **held**: on CIC-IDS2017's eight day files, per-file
scope (sum over files of rounded 0.02 x n_{file,c}) reproduces Table 4 exactly under both roundings, and global
scope misses by one row (Benign +1). The prediction's three components (attack classes agree between scopes,
roundings coincide, scopes differ only in Benign) all held. Status of H40-file: **post-hoc in origin, now
supported by a pre-registered test on a second dataset**, with the stated limit that on CIC-IDS2017 the
discrimination between scopes is a single integer. On both datasets the paper's Tables 4 and 5 are therefore
read as pre-cleaning, per-file stratified counts (f = 0.02 and 0.4 respectively). The fractions differ per
dataset and are not predicted by any common rule; the per-dataset values remain an empirical reading of the
tables, not a statement in the paper.

**Amendment 5 (session 17, CSE-CIC-IDS2018; `[VERIFIED-DATA]`; sidecar `results/logs/data_cse_cic_ids2018_7e468b110b270cf6.json`; criteria D0-D3 pre-registered in commit 5834ea8 before the script was run; see DEV-22).** The per-file rule was tested on a third dataset
and **cannot be discriminated from the global rule there**: at f = 0.002 all four rules (global and per-file, half-up
and half-even) reproduce Table 3 exactly (13/13 classes, total 32,464), because every class except Infilteration and
Brute Force-Web lives in one file and those two give the same sum either way; no cell is on a .5 tie. So
CSE-CIC-IDS2018 neither supports nor contradicts H40-file; the evidence for per-file scope stays NSL-KDD (exact, post-hoc)
and CIC-IDS2017 (exact, one discriminating integer). F3a (Table 3 = round(0.002 x class total)) is confirmed on the data
and is also reproduced by the per-file rule. The paper's text ("each CSV file") is consistent with per-file; the data
cannot say. Ours: S1 for CSE-CIC-IDS2018 is per-file, `sample_per_file_streaming(..., 0.002, ...)` (the paper's stated
protocol; it gives the same counts as global).

**Amendment 6 (session 19, pointer only).** The per-file sampling rule of Amendments 3-5 was carried into the H-ST test (DEV-23) as the S1 step of every pipeline; H-ST is **not supported** for any of the three datasets, so the per-file rule explains Tables 3-5 (S1) and nothing downstream of them. For NSL-KDD, `rows.dedupe_key` (features + binary label) finds 629 duplicates in S0 against 610 under the session-9 key (features + raw attack-type); the 19 extra are rows with equal features and equal binary label but different attack types.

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

**Amendment 3 (session 17, planner decisions 2-4 of the M2d prompt; code in `data/sampling.py`; tests
`tests/unit/test_sampling.py`, `test_sampling_streaming.py`).**
- **Shared selection rule.** `select_cell_positions(seed, group, cls, n_cell, k)` returns the sorted positions
  (within the cell, in original row order) of `k` rows chosen without replacement by a numpy `Generator` seeded
  from the SHA-256 of `canonical_json(["apt_ids.select_cell_positions.v1", seed, group-or-None, cls])` (group and
  class as `str`; never Python's `hash()`). `stratified_sample` (with and without `within=`) now draws every cell
  through it, one independent draw per cell. **This changes which rows the `within=`/global path picks, never its
  counts**: the old path drew all cells from one sequential `default_rng(seed)`. Consequences: (a) the Q6
  regression holds (Table 5 counts through `within="source_file"`, the `data`-marked NSL-KDD test, green after
  the change); (b) every seed-dependent figure committed earlier was produced with the old draw (the
  sample-then-clean D3/W2 numbers of sessions 9, 10, 13, 15) and is a record of that run, not a number the
  current code would print; their counts-only verdicts (D1) do not depend on the draw. Do **not** re-run
  `data_cic_ids2017.py --write-sidecar` to "refresh" it: its sidecar file name is fixed by the manifest and the
  script hash, so it would overwrite the committed record with different seed-dependent values.
- **Streaming sampler.** `sample_per_file_streaming(chunk_source, by, frac, seed, rounding)` (and
  `sample_global_streaming`, `sample_streaming_seeds` for several seeds in one read) returns exactly the rows of
  `stratified_sample(within="source_file")` (resp. `within=None`) on the concatenated data, in file order, indexed
  by the row's position in the concatenation, plus a `source_file` category column and the per-cell sizes.
  Pass 1 counts rows per (file, class) reading only the label column; `k` per cell is the Q6 rounding and
  zero-drop rule; pass 2 streams the full chunks with a running per-cell counter and keeps the rows whose cell
  position is selected. Memory: one chunk plus the sample (union of the samples for several seeds). Equivalence is
  property-tested row for row (chunk sizes 1, 2, 3, 5, 7 and larger than the data, cells spanning chunk
  boundaries, sizes not dividing the files, both roundings, both scopes). A source whose two passes disagree
  raises `LoaderError`. `sample_streaming_seeds` is our own addition (decision on my own, recorded in the session
  file): a 20-seed experiment on a 6.9 GB source must not read it 20 times.
- **Dropped cells** (cells that round to 0 rows) are reported by ONE aggregated INFO log message per call (the
  count and the first five), replacing a per-call warning that listed every cell. `StratifiedSample.dropped`
  still lists them all.

---

### DEV-19 · FILL · UNSW-NB15 schema, sources, boundary rule, category normalisation
**Paper:** names the dataset and Table 6 (seven categories, no source files, no loading detail).
**Ours (session 13; `[VERIFIED-DATA]` where marked; code `src/apt_ids/data/unsw_nb15.py`):**
- **Two sources, chosen by the required `DatasetConfig.source`.** `"partition"`: `UNSW_NB15_training-set.csv`
  then `UNSW_NB15_testing-set.csv` (175,341 + 82,332 = 257,673 rows). `"raw"`: `UNSW-NB15_1..4.csv`
  (2,540,047 lines, **2,540,044 rows** after the boundary rule). A missing or unknown `source` raises
  `LoaderError`; there is no default. Which source `paper_mode` uses is **open** (planner decision, see
  PROJECT_STATE). Adding the config field changed every config hash (golden-hash migration 1 in
  `tests/unit/test_serialization.py`; no RESULTS row or log carried a config hash).
- **Encodings** `[VERIFIED-DATA]` (integrity sidecars): partition files have a UTF-8 BOM, a header, CRLF
  and 45 fields; raw file 1 has a BOM, files 2-4 do not, all CRLF, no header, 49 fields, no double quote
  anywhere. The loader reads with `utf-8-sig`. `NUSW-NB15_features.csv` is cp1252 (not valid UTF-8; its
  descriptions contain right single quotes and `?` in place of "fl"), read with the `csv` module.
- **Boundary rule.** The first data line of file k+1 is dropped when it equals the last data line of file k
  (compared without the line terminator and, for file 1, without the BOM). Measured: **3 rows dropped**
  (1->2, 2->3, 3->4), 2,540,047 -> 2,540,044, which equals the official page's total. The count is returned
  by `read_raw()` / `load_raw()` and logged.
- **Raw column names** come from the features file's `Name` column, lower-cased and whitespace-removed
  (that fixes `ct_src_ ltm` -> `ct_src_ltm`, `Sload` -> `sload`, `Stime` -> `stime`, `Label` -> `label`),
  then five aliases to the partition spelling because the same features are named differently in the two
  sources: `smeansz` -> `smean`, `dmeansz` -> `dmean`, `res_bdy_len` -> `response_body_len`, `sintpkt` ->
  `sinpkt`, `dintpkt` -> `dinpkt`. The result must equal the hard-coded 49 canonical names or the loader
  raises. The partition has `id` and `rate`, which the raw files lack; the raw files have the six
  identifier columns the partition lacks (`srcip, sport, dstip, dsport, stime, ltime`). Every partition
  feature other than `id` and `rate` exists in the raw files under the same canonical name
  (unit-tested).
- **Column types.** Numeric columns are parsed from text chunk-wise to float64 (declared-integer columns
  without a blank become int64); whitespace-only numeric cells become NaN (the raw files have blank
  `ct_flw_http_mthd`, `ct_ftp_cmd`, `is_ftp_login` cells). `sport` and `dsport` stay **strings**: the raw
  files hold hex values (`0x000b`, `0x20205321`) and `-`. Converting them would be a modelling decision
  (Q7), not a loading one.
- **Category normalisation** (`attack_type` keeps the file's string untouched; `attack_category` is
  the normalised name, one of Normal, Generic, Exploits, Fuzzers, DoS, Reconnaissance, Analysis,
  Backdoor, Shellcode, Worms): (1) strip whitespace: the raw files write `" Fuzzers"`, `" Fuzzers "`,
  `" Reconnaissance "`, `" Shellcode "` `[VERIFIED-DATA]`; (2) blank -> `Normal` only where `label == 0`,
  else `LoaderError` (blank is the raw files' spelling of normal; the partition writes `Normal`);
  (3) `Backdoors` -> `Backdoor`: raw file 1 writes `Backdoors`, raw files 2-4 and both partition files
  write `Backdoor` `[VERIFIED-DATA]`, and the dataset description PDF and the features file text say
  "Backdoors"; (4) any other value raises. These three are the only mappings needed; no other spelling
  variant occurs in the six data files.
- **Metadata.** `source_file` (file stems) is in `metadata_columns` for both sources; for the partition
  `id` is too (it is a row number, not a feature). `raw_label_column = "attack_type"`.
- **Identifier columns are left in S0** (raw source only): `srcip, sport, dstip, dsport, stime, ltime` may
  act as shortcut features (cf. DEV-08). Whether to drop them is **open question Q7** (planner,
  decision before `preprocess/`). The partition source has none of them.
**Impact on reproduction:** none until the planner picks a source for `paper_mode`; the choice changes the
class mix completely (see the DEV-10 Amendment 3 numbers).

### Amendment to DEV-10 (Amendment 3, session 13; `[VERIFIED-DATA]`; sidecar `results/logs/data_unsw_nb15_87aca3c544ef6aad.json`; criteria D0-D2 pre-registered in commit a5369c9 before the script was run; `[PDF-CHECKED]` Table 6 re-read: 39,496 / 19,488 / 16,187 / 1,791 / 1,731 / 1,703 / 564, sum 80,960)
Table 6 reconciliation and H-nobalance for UNSW-NB15 (the UNSW part of Q4). Machine: Sukhraj.local
(macOS 15.7.1 arm64), Python 3.14.0, pandas 3.0.6, numpy 2.5.3.
- **D0, `[RECALLED]` counts confirmed.** All 30 cells (10 categories x training, testing, raw) equal the
  data, so the recalled partition and raw class counts are now `[VERIFIED-DATA]`: e.g. training Generic
  40,000, testing Normal 37,000, raw Normal 2,218,761 (full list in the script docstring and sidecar). The
  label and the category agree on every row of every candidate (0 rows with label 0 and a non-Normal
  category, 0 rows with label 1 and Normal). Attack share of S0: training .6806, testing .5506, raw .1265.
- **D1, NOT-FOUND.** No pipeline in the pre-registered family (candidates C1-C4 x A0/A1(K)/A2(K) x B with
  f in [0.0100, 0.9900], half-up/half-even, global/per-file scope) reproduces Table 6: 0 hits. The
  integer rounding used for B was checked against `round_count` 1,646,568 times. Closest misses are
  **not evidence** (information only): C1 `B on A0` f = 0.6144 half-up global, max|diff| 14,920; C3
  per-file `B on A0` f = 0.3884, 16,633; C2 `A0` 20,625; C4 `B on A0` f = 0.0549 per-file, 39,083.
  Arithmetic note (not a test): the ratios Table 6 / S0 count per category differ by a factor of 7 to 20
  within every candidate (e.g. training: Normal .35, Generic .99, Fuzzers .10), which is why no uniform
  fraction fits. **Table 6 remains unexplained**; any further hypothesis needs its own pre-registered
  session.
- **D2, H-nobalance REFUTED for UNSW-NB15.** Target n in [42,601, 42,603], share .5547 +- .01; all 24
  pipelines miss (no Pi*, because D1 found none). Partition candidates after cleaning: C1 n = 172,332
  (A0), 99,317-99,663 (dedupe variants, share .478-.479); C2 n = 81,327 (A0, share .545), 53,456-53,475
  (dedupe variants, share .360); C3 n = 253,659 (A0), 151,484-152,141 (dedupe, share .436). Raw C4: the
  pre-registered NaN/inf rule drops **1,452,842 of 2,540,044 rows** (blank `ct_flw_http_mthd` 1,348,143,
  `ct_ftp_cmd` and `is_ftp_login` 1,429,877 each), leaving 1,087,202; its pipelines give n = 1.01-1.09M with
  attack share .011-.020. Like NSL-KDD (DEV-16 Amendment 2/3), the .555 prevalence is **not** explained
  by deduplication of any of these sets, and the n window is not hit. The C4 NaN rule is the planner's
  pre-registered rule, run as written; whether dropping rows for those three sparse columns is a sensible
  reading of the paper's cleaning is an open question (not tested here).


### Amendment to DEV-19 (Amendment 1, session 18; `[VERIFIED-DATA]`; sidecar `results/logs/data_unsw_nb15_raw_blanks_e873389e0b2acfed.json`; R0-R2 pre-registered in commit 72025d3 before the script was run)
Raw-blank addendum (Q9, Q7). Keys were K1-K4 of the M2b script (the prompt's "K5, K6" did not exist; the owner ruled it to mean K1-K4, session file). Machine Sukhraj.local, Python 3.14.0, pandas 3.0.6.
- **R0.** Blank cells occur in exactly `ct_flw_http_mthd` (1,348,143), `ct_ftp_cmd` and `is_ftp_login` (1,429,877 each) and `attack_cat` (2,218,761, the Normal rows); 1,452,842 rows (57.2%) have a blank in a sparse column, none in any other numeric column; no numeric cell is non-numeric or non-finite. Raw file 1 has no blanks, file 2 has 312,799 of 700,000 rows, files 3 and 4 have every row. Identifier columns: `srcip` 43 and `dstip` 47 distinct IPv4 values; `sport`/`dsport` 2,540,036 / 2,539,740 decimal, 6 / 297 hex, 2 / 7 `-`; `stime`/`ltime` finite numeric; none blank. K1/K2 include the six identifier columns, K3/K4 exclude them.
- **R1: Q9 = none.** P_fill0 and P_keep x K1-K4: 8 of 8 cells NOT-EXACT, totals 2.01-2.05 million, max class deviation 1.9 million (Normal). The two policies are numerically identical: the drop rule removes 0 rows under either, because the three sparse columns hold the only NaN/inf. Dropping the 1,452,842 blank rows (the M2b C4 rule) is therefore not what keeps the raw set from Table 6; the keep-everything alternative is no closer.
- **R2.** n 2,014,221-2,046,599 and attack share .038-.042 against the F4 window 42,601-42,603 and .5547: out of both everywhere.
Table 6 is still unexplained. Further hypotheses need their own pre-registered session.

### Amendment to DEV-19 (Amendment 2, session 19, planner decisions Q8 and Q7; docs only, no code changed)
- **Q8 decided: `paper_mode` uses the partition files** (`DatasetConfig.source = "partition"`, `UNSW_NB15_training-set.csv` +
  `UNSW_NB15_testing-set.csv`). The raw source stays selectable as a **sensitivity option only** and is never used for headline
  numbers. Reasons (planner): neither source reproduces Table 6 (D0/D1/D2 of session 13, R1/R2 of session 18); the partition candidates
  are nearest to the paper's n (smallest 53,456 vs the F4 window 42,601-42,603); the raw set is ada-only in practice and does not fit
  the Mac. **Every UNSW result is labelled "Table 6 not reproduced".** This is a choice of the experimental frame, not a claim that
  the partition files are what the paper used.
- **Q7 decided: the six raw identifier columns (`srcip`, `dstip`, `sport`, `dsport`, `stime`, `ltime`) are metadata columns for UNSW**:
  never in the model feature matrix and never in a dedupe key (cf. DEV-08; ARCHITECTURE D6: `metadata_columns` is disjoint from the
  feature matrix). On the partition path this is vacuous (the partition files have none of the six; `id` is already metadata). For the raw
  path, **owed**: `unsw_nb15.load_raw` still returns them as ordinary columns (session 13 contract); moving them into `metadata_columns`
  is a loader change that was outside this session's docs-only Part A, so it must be made, with its test, before any raw-path sensitivity
  run (recorded in PROJECT_STATE, "Carried debt"). Until then no raw-path number may be produced through `preprocess/`.
- **Amendment 3 (session 20): the owed loader change is made.** `unsw_nb15.load_raw` now returns `source_file` and the six identifiers as `metadata_columns` (frame columns and order unchanged; `feature_columns()` has 41 columns, not 47; partition path unchanged; no config field touched, so no golden-hash migration). Consequence for the two frozen evidence scripts (`data_unsw_nb15.py`, `data_unsw_nb15_raw_blanks.py`, hash-matched to their sidecars, not edited): their recorded K1/K2 results were computed with the identifiers inside `feature_columns()`; a re-run would now take the identifiers out of K1/K2, so those sidecars describe the old loader contract and must not be regenerated without a new pre-registration.

---

### DEV-21 · FILL · CIC-IDS2017 schema, header handling, canonical classes, value rules
**Paper:** names the dataset and Table 4 (13 classes, no files, no columns, no label spelling); Figures 8-9 and 26
name features as they appear in the CSV headers.
**Ours (session 15; code `src/apt_ids/data/cic_ids2017.py`; `[VERIFIED-DATA]` where marked = the real files, via the
loader's checks, the integrity script (session 14) and the session-15 sidecar):**
- **Files and order.** `config.raw_dir` is `data/raw/cic_ids2017`; the loader reads `MachineLearningCVE/` below it:
  Monday-WorkingHours, Tuesday-WorkingHours, Wednesday-workingHours, Thursday-WorkingHours-Morning-WebAttacks,
  Thursday-WorkingHours-Afternoon-Infilteration, Friday-WorkingHours-Morning, Friday-WorkingHours-Afternoon-PortScan,
  Friday-WorkingHours-Afternoon-DDos (each `<name>.pcap_ISCX.csv`; the spellings "workingHours" and "Infilteration" are
  as distributed). `source_file` is the file stem (e.g. `Monday-WorkingHours.pcap_ISCX`), category dtype in that
  order, in `metadata_columns`. Row counts 529,918 / 445,909 / 692,703 / 170,366 / 288,602 / 191,033 / 286,467 /
  225,745, total 2,830,743 `[VERIFIED-DATA]`. Loader: UTF-8, no BOM, header = first record, every record checked for 79
  fields (a wrong count raises `LoaderError` naming the line); the 8 headers must be identical or it raises.
- **Header: stripped, nothing else.** All eight files carry the same 79-field header `[VERIFIED-DATA]`. 65 names have
  exactly one leading space and 14 have none `[VERIFIED-DATA]` (integrity script, session 14); none has trailing
  whitespace and none is non-ASCII `[OBSERVED-ADHOC, not in the sidecar]`. The original-to-stripped mapping is `original = " " + stripped` for the 65, identity for
  the 14 names without a space (1-based positions 5, 11, 15, 21, 26, 31, 37, 44, 57, 62, 63, 67, 71, 75). Case and
  internal spaces are untouched, so names match the paper's figures. Final names in order (position name): 1
  Destination Port; 2 Flow Duration; 3 Total Fwd Packets; 4 Total Backward Packets; 5 Total Length of Fwd Packets;
  6 Total Length of Bwd Packets; 7 Fwd Packet Length Max; 8 Fwd Packet Length Min; 9 Fwd Packet Length Mean; 10 Fwd
  Packet Length Std; 11 Bwd Packet Length Max; 12 Bwd Packet Length Min; 13 Bwd Packet Length Mean; 14 Bwd Packet
  Length Std; 15 Flow Bytes/s; 16 Flow Packets/s; 17 Flow IAT Mean; 18 Flow IAT Std; 19 Flow IAT Max; 20 Flow IAT Min;
  21 Fwd IAT Total; 22 Fwd IAT Mean; 23 Fwd IAT Std; 24 Fwd IAT Max; 25 Fwd IAT Min; 26 Bwd IAT Total; 27 Bwd IAT
  Mean; 28 Bwd IAT Std; 29 Bwd IAT Max; 30 Bwd IAT Min; 31 Fwd PSH Flags; 32 Bwd PSH Flags; 33 Fwd URG Flags; 34 Bwd
  URG Flags; 35 Fwd Header Length; 36 Bwd Header Length; 37 Fwd Packets/s; 38 Bwd Packets/s; 39 Min Packet Length; 40
  Max Packet Length; 41 Packet Length Mean; 42 Packet Length Std; 43 Packet Length Variance; 44 FIN Flag Count; 45
  SYN Flag Count; 46 RST Flag Count; 47 PSH Flag Count; 48 ACK Flag Count; 49 URG Flag Count; 50 CWE Flag Count; 51
  ECE Flag Count; 52 Down/Up Ratio; 53 Average Packet Size; 54 Avg Fwd Segment Size; 55 Avg Bwd Segment Size; 56
  **Fwd Header Length.1**; 57 Fwd Avg Bytes/Bulk; 58 Fwd Avg Packets/Bulk; 59 Fwd Avg Bulk Rate; 60 Bwd Avg
  Bytes/Bulk; 61 Bwd Avg Packets/Bulk; 62 Bwd Avg Bulk Rate; 63 Subflow Fwd Packets; 64 Subflow Fwd Bytes; 65 Subflow
  Bwd Packets; 66 Subflow Bwd Bytes; 67 Init_Win_bytes_forward; 68 Init_Win_bytes_backward; 69 act_data_pkt_fwd; 70
  min_seg_size_forward; 71 Active Mean; 72 Active Std; 73 Active Max; 74 Active Min; 75 Idle Mean; 76 Idle Std; 77
  Idle Max; 78 Idle Min; 79 Label (replaced, see below).
- **Name collision found: exactly one.** The file itself repeats ` Fwd Header Length` at 1-based positions 35 and 56
  (a repeat in the stored header, not created by stripping) `[VERIFIED-DATA]`. By pandas' `.1` rule the second becomes
  `Fwd Header Length.1`; both columns are kept (whether the two columns hold identical values was not checked). No
  other name collides before or after stripping. The paper's feature figures use the name "Fwd Header Length"; which
  of the two it refers to is unknown. The deduplication rule is implemented in `mangle_duplicates` (unit-tested:
  `.1`, `.2`, skipping a suffixed name that already exists).
- **Output columns:** the 78 features (positions 1-78 above); `attack_type` = the raw Label, stripped (no raw label has
  surrounding whitespace in these files `[OBSERVED-ADHOC]`; the strip is a no-op here and is unit-tested);
  `attack_category` = canonical class; `label` = 0 for BENIGN, 1 otherwise; `source_file`. The original Label
  column is replaced by `attack_type`. `raw_label_column="attack_type"`, so `feature_columns()` has 78 names.
- **Canonical class mapping** (raw stripped Label -> Table 4 name; 15 distinct raw labels in the data `[VERIFIED-DATA]`;
  anything else raises `LoaderError` with the code points): BENIGN -> `Benign` (Table 4's capitalisation); `DoS Hulk`,
  `PortScan`, `DDoS`, `DoS GoldenEye`, `FTP-Patator`, `SSH-Patator`, `DoS slowloris`, `DoS Slowhttptest`, `Bot`,
  `Infiltration`, `Heartbleed` -> identical (Table 4 spelling, including the lower-case "slowloris" and the
  "Slowhttptest" capitalisation; Heartbleed is not in Table 4). Three web-attack labels carry the replacement
  character: the stored strings are "Web Attack" + U+0020 + **U+FFFD** + U+0020 + "Brute Force" / "XSS" / "Sql
  Injection" (the file is valid UTF-8 and stores U+FFFD, bytes EF BF BD, so the original en dash is unrecoverable;
  no U+2013 or other dash variant occurs in the data, and none is accepted) and map to `Web Attack-Brute Force`,
  `Web Attack-XSS` (Table 4's spelling) and `Web Attack-Sql Injection` (not in Table 4; named by the same pattern,
  our own choice). 15 canonical classes in all; the 13 of Table 4 plus Heartbleed and Web Attack-Sql Injection.
- **Values are not cleaned.** All 78 features are float64 in every file (one dtype across the eight files; the only
  type that holds NaN and inf; parsed with `float_precision="round_trip"`, so every decimal string maps to the nearest
  double, and the integer-valued columns hold their integers exactly, the largest finite magnitude being 3.2e10,
  far below 2^53 `[OBSERVED-ADHOC, not in the sidecar]`). The "Infinity" strings parse to +inf. NaN and inf stay: rows
  with a NaN or +-inf in a feature number 2,867 `[VERIFIED-DATA]` (sidecar D0), all of them in `Flow Bytes/s` and
  `Flow Packets/s` (+inf in both, NaN only in `Flow Bytes/s`; 1,358 NaN and 4,376 +inf cells, no -inf
  `[OBSERVED-ADHOC]`). No row is filtered. Cleaning belongs to `preprocess/` (S2).
- **Sampling is not done by the loader** (`config.sample_frac` is ignored, unit-tested); S1 is DEV-03 Amendment 2.
- **Memory.** `load()` fills one preallocated (2,830,743 x 78) float64 array (1.77 GB) file by file; the checks script
  holds one day file at a time (peak RSS 1.5 GB for the whole run `[VERIFIED-DATA]`, sidecar).
**Impact on reproduction:** none on counts (Table 4 is reproduced, DEV-03 Amendment 2); the feature names the
paper's figures show (`Destination Port`, ...) equal ours. Open for `preprocess/`/`features/`: how the paper handled
the duplicated `Fwd Header Length` and the 2,867 NaN/inf rows is unknown (the paper says only that NaN and inf were
removed).


### Amendment to DEV-21 (Amendment 1, session 18, planner decision on Q10; docs only, no code changed)
Q10 (the repeated ` Fwd Header Length` column of CIC-IDS2017) is decided: **both columns stay in S0**
(`Fwd Header Length` and `Fwd Header Length.1`, and likewise wherever a dataset repeats a column name); the loader does not
drop by value. The redundancy is removed by the paper's own Pearson > 0.90 correlation filter in `preprocess/`, which must
leave **exactly one** of the two. Required `preprocess/` test (M3 checklist, `docs/ROADMAP.md`): "both duplicate columns
survive S0; exactly one survives preprocess; the test asserts it". Not checked yet and not claimed here: whether the two
columns hold identical values (the filter would then drop one at |r| = 1 whichever scan-order convention is used); that is
measured when the M3 test is written. Which of the two the paper's Figures 8/9 call "Fwd Header Length" remains unknown.

---

### DEV-22 · FILL · CSE-CIC-IDS2018 schema, header handling, canonical classes, chunked streaming contract
**Paper:** names ten daily CSVs (Table 2), "79 features and one label", stratified random sampling `frac=0.002`
"for each file" (§3.2), the drop of "Dst IP", "Src Port", "Src IP" and "Flow ID" "from the 02-20-2018.csv file",
and Table 3 (13 class counts). It names no label spelling, no rounding rule and no loader behaviour.
**Ours (session 17; code `src/apt_ids/data/cic_ids2018.py`, `data/sampling.py`; the measured parts below are
added after the pre-registered run, `[VERIFIED-DATA]` only where the script measured them):**
- **Files and order.** `config.raw_dir` is `data/raw/cse_cic_ids2018` (the ten files directly in it). Fixed
  chronological order, the on-disk names including the bucket's own spelling of the Tuesday file:
  `Wednesday-14-02-2018`, `Thursday-15-02-2018`, `Friday-16-02-2018`, `Thuesday-20-02-2018`,
  `Wednesday-21-02-2018`, `Thursday-22-02-2018`, `Friday-23-02-2018`, `Wednesday-28-02-2018`,
  `Thursday-01-03-2018`, `Friday-02-03-2018` (each `<stem>_TrafficForML_CICFlowMeter.csv`; this is Table 2's order).
  `source_file` is the file stem (category dtype in that order), in `metadata_columns`.
- **Chunked streaming contract (planner decision 1).** `iter_source_chunks(config, chunk_rows, *, columns=None,
  stats=None)` yields `(source_file, chunk)` in that order, rows in file order, chunks of at most `chunk_rows`
  rows (the last of a file may be shorter; default 200,000). It reads `chunk_rows` lines at a time from a binary
  file handle: nothing holds a whole file. `columns` restricts the chunk to those S0 names and parses only the file
  columns they need (`["attack_category"]` reads the Label column alone). `chunk_source(config, ...)` wraps it as
  the re-iterable `ChunkSource` the samplers take. `load(config, seed)` is the concatenation of all chunks, GUARDED:
  `estimate_load_bytes` (rows from file sizes and the mean length of each file's first 2,000 data lines, times
  `BYTES_PER_ROW` = 78 x 8 + 8 + 2 + 1 + 80 = 715 B, times 2 for the concatenation's peak) is compared with
  `DatasetConfig.max_memory_gib` (new field, default 6.0; golden config hash migration 2) and `load` raises
  `LoaderError` with the estimate and a pointer to the streaming sampler instead of loading.
  `load` never samples (`sample_frac` ignored, tested).
- **Columns: the common-column rule (planner decision 5).** S0 = the columns present in every file, matched by
  header name stripped of surrounding whitespace (nothing else is changed), in the first file's order: 80 columns
  = 78 features + `Timestamp` + `Label`. A file whose common columns appear in another order is matched by name
  (none does: tested, and `FileHeader.reordered` is False for all ten in the real data). The only columns allowed
  to be left out are the four identifier columns `Flow ID`, `Src IP`, `Src Port`, `Dst IP`, which exist only in
  `Thuesday-20-02-2018_...csv` (84 columns: these four, then the same 80 in the same order) `[VERIFIED-DATA]`
  (acquisition sidecar, session 16); they are not loaded. This is the paper's "02-20-2018.csv only" column drop.
  Any other column that is not in every file, a duplicated name, or a common schema that is not 80 wide raises
  `LoaderError`. The 78 features include `Dst Port` and `Protocol` (cf. DEV-08).
- **Timestamp** is kept as a string exactly as stored (`dd/mm/yyyy hh:mm:ss`, day-first, e.g. `02/03/2018` is 2
  March; not monotonic within a file) and is a metadata column with `source_file`: never a feature, never part of
  a dedupe key. (No parsing, so no day-first/month-first guess is made.)
- **Repeated header lines (planner decision 6).** A line equal to the file's header line inside the data stream
  is a file artifact: dropped before parsing, counted per file in `StreamStats.header_artifacts`. The acquisition
  found 59 (1 in `Friday-16-02`, 33 in `Wednesday-28-02`, 25 in `Thursday-01-03`) `[VERIFIED-DATA]` (session 16).
  Every other record must have exactly the header's field count (a wrong count raises, naming file and line).
  Mixed CRLF/LF line endings (`Thuesday-20-02`) and all-CRLF (`Friday-02-03`) parse identically to LF (tested).
- **Values are not cleaned; dtype rule.** All 78 features are float64 (the only dtype that holds `NaN` and
  +-`inf`; every integer in the files, far below 2^53, is held exactly), parsed with `float_precision="round_trip"`
  (the nearest double); `Infinity` parses to +inf. No downcast to float32/int is made (it would change values).
  NaN and inf stay; no row other than the header artifacts is dropped. Cleaning is `preprocess/` (S2).
- **Labels (planner decision 7).** `attack_type` = the stripped raw `Label`; `attack_category` = canonical class in
  Table 3's naming; `label` = 0 for Benign, 1 otherwise; `raw_label_column="attack_type"`. A raw label not in the
  mapping raises `LoaderError`. The 15 raw labels were read (distinct strings only, no counts, `awk | sort -u`
  over all ten files, `[OBSERVED-ADHOC]`) before the mapping was fixed; they are exactly these 15 plus the
  artifact string `Label`. Mapping (raw -> canonical), sources: Table 3 for the 13 present classes' names,
  Table 2 for the two absent ones:

  | raw label in the files | canonical (Table 3 naming) | note |
  |---|---|---|
  | Benign | Benign | |
  | DDOS attack-HOIC | DDOS attack-HOIC | |
  | DDoS attacks-LOIC-HTTP | DDoS attacks-LOIC-HTTP | |
  | DoS attacks-Hulk | DoS attacks-Hulk | |
  | Bot | Bot | |
  | FTP-BruteForce | FTP-BruteForce | |
  | SSH-Bruteforce | SSH-Bruteforce | |
  | Infilteration | Infilteration | the files' and Table 3's spelling; Table 2 writes "Infiltration" |
  | DoS attacks-SlowHTTPTest | DoS attacks-SlowHTTPTest | |
  | DoS attacks-GoldenEye | DoS attacks-GoldenEye | |
  | DoS attacks-Slowloris | DoS attacks-Slowloris | |
  | DDOS attack-LOIC-UDP | DoS attacks-LOIC-UDP | Table 3 says "DoS attacks-LOIC-UDP", the files and Table 2 "DDOS attack-LOIC-UDP"; Table 3's name is canonical |
  | Brute Force -Web | Brute Force-Web | space before the hyphen removed, as Table 3 |
  | Brute Force -XSS | Brute Force-XSS | not in Table 3 (rounds to 0); Table 2's spelling |
  | SQL Injection | SQL Injection | not in Table 3 (rounds to 0); Table 2's spelling |

  `attack_type` and `attack_category` are category dtypes with these fixed category sets (identical dtype in
  every chunk, so concatenated chunks keep it).
- **Sampling is not done by the loader**; S1 is `sample_per_file_streaming` / `sample_global_streaming` (DEV-18
  Amendment 3), whose rows equal `stratified_sample(within=...)` on the concatenation. Q11's question (do the
  Table 3 class totals include the 59 header lines?) is answered by the pre-registered checks (section below).
**Measured (session 17, `[VERIFIED-DATA]`, sidecar `results/logs/data_cse_cic_ids2018_7e468b110b270cf6.json`; Mac, 218 s, peak RSS 1.16 GiB):**
- **Rows.** Data rows 16,232,943; repeated header lines 59 (Friday-16-02 1, Wednesday-28-02 33, Thursday-01-03 25); data rows + header
  lines = 16,233,002 = the Table 2 sum exactly; the text's 16,228,322 is 4,621 below the data rows. Per file, data rows + header
  lines = Table 2's record count in all ten files. Q11 answered: Table 2's class cells exclude the header lines (its "Label" cells
  1 / 33 / 25 equal them), only its record counts include them; no class absorbs them.
- **D0.** 31/31 cells equal Table 2 (28 class cells and the 3 Label cells); the 15 global class totals equal the sums of Table 2's cells
  (Benign 13,484,708; Infilteration 161,934; Brute Force-Web 611; Brute Force-XSS 230 and SQL Injection 87 equal the docs' totals).
- **D1.** All four rules EXACT, total 32,464; outcome "both": scopes coincide, roundings coincide, no tie, the 59 header lines
  (a pseudo-class of 1, 25, 33, 59) round to 0 under every rule, so Q11 cannot change D1. D2: f = 0.002 is the only exact grid point in every scope x rounding.
- **D3** (seeds 0-19, sampled set identical for all four rules, n = 32,464, attack share .1693): after dropping NaN/inf rows (176-217) and
  duplicates (1,565-1,650): n 30,612-30,698, Benign 26,094-26,193, attack 4,485-4,534, share .1464-.1477. Against Fig 7 (about 26.4k /
  4.6k, read off bars): mean gap Benign -251, attack -92. Against F4 (n in [51,941, 51,943], prevalence .49791): 2 x Benign 52,188-52,386
  (245-445 above the window), cleaned n 21,000+ below it, share about .35 below. Unexplained; carried to M3 (H-ST). No balancing run.
- Loader facts observed: 59 header lines dropped, the 84-column file's four identifier columns not loaded, no reordered columns, no
  unknown label, all 15 raw labels mapped, mixed CRLF/LF parsed.
**Impact on reproduction:** Table 3 is reproduced exactly at S1 (the M2 acceptance test); CSE-CIC-IDS2018's post-cleaning size
(Fig 7) is within a few hundred rows of the reading but the balanced n (F4) is not explained.

---

### DEV-23 · FILL · H-ST: SMOTETomek on the sampled, cleaned data (n_final and class share)
**Paper:** reports a final (post-balancing) size per dataset only indirectly, through the hybrid's test matrices (F4: n_final in [57,771, 57,773] NSL-KDD, [89,051, 89,053] CIC-IDS2017, [51,941, 51,943] CSE-CIC-IDS2018, and CSE's equal 25,971 / 25,971 in Figure 7 reading), with test prevalences .463 / .502 / .498. It names SMOTETomek and a sample -> clean -> balance -> split order (Fig 1) but no sampler arguments, no seed and no cleaning detail.
**Ours (session 19; `[VERIFIED-DATA]`; sidecars `results/logs/data_hst_smotetomek_590ae2c1d6504c28.json` (NSL-KDD, CIC-IDS2017) and `..._e508e1d6117c326b.json` (CSE-CIC-IDS2018); H-ST pre-registered in commit f317215 (session file) and cc64496 (script) before any real count; code `src/apt_ids/{preprocess,balance}`, script `docs/evidence/data_hst_smotetomek.py`).** Pipelines: per-file stratified sample (f = 0.4 / 0.02 / 0.002, half_up) -> `rows.clean_rows` (non-finite, then duplicates on features + binary label) -> `smote_tomek` (imbalanced-learn 0.14.2 defaults, `random_state` = the seed) on the full cleaned data, two feature spaces (FS_unscaled: one-hot categoricals; FS_scaled: plus a StandardScaler fitted on the cleaned frame), seeds 0-4 driving sampling and SMOTETomek together. Machine Sukhraj.local (macOS arm64), Python 3.14.0, pandas 3.0.6, numpy 2.5.3, scikit-learn 1.9.1.

| Dataset | Cleaning variant | Feature space | n_final range | Window | Status | B | L | share |
|---|---|---|---|---|---|---|---|---|
| NSL-KDD | V1 dedupe, then sample | unscaled / scaled | 61,350-61,372 / 61,370-61,400 | 57,771-57,773 | REFUTED / REFUTED | 30,787 | 101-112 / 87-102 | .5000 |
| NSL-KDD | V2 sample, then clean | unscaled / scaled | 61,370-61,388 / 61,426-61,454 | 57,771-57,773 | REFUTED / REFUTED | 30,805-30,814 | 112-129 / 79-99 | .5000 |
| CIC-IDS2017 | D3(a) clean, then sample | unscaled / scaled | 83,416-83,514 / 83,438-83,714 | 89,051-89,053 | REFUTED / REFUTED | 41,901 | 144-193 / 44-182 | .5000 |
| CIC-IDS2017 | D3(b) sample, then clean | unscaled / scaled | 89,108-89,218 / 89,184-89,402 | 89,051-89,053 | **NEAR / NEAR** | 44,730-44,777 | 168-181 / 40-138 | .5000 |
| CSE-CIC-IDS2018 | D3 sample, then clean | unscaled / scaled | 51,472-51,622 / 51,742-51,868 | 51,941-51,943 | **NEAR / NEAR** | 26,115-26,172 | 358-379 / 237-257 | .5000 |

- **No cell is SUPPORTED: H-ST is not supported on any dataset.** The two NEAR datasets miss by 55-349 rows above (CIC-IDS2017 D3(b)) and 73-469 rows below (CSE) the window; no individual seed lands inside a window (the windows are 3 rows wide). NEAR is a 1%-of-window criterion fixed in advance, not an explanation.
- **Class share and test prevalence.** SMOTETomek ends with exactly equal classes in all 50 runs (share .5000; synthetic rows = B minus the attack count before; `n_final = 2B - 2L` verified every run). A stratified 70:30 split of that output has test prevalence .49998-.50003. This is **not** the paper's .463 (NSL-KDD): no SMOTETomek variant can produce a share other than .5, so the NSL-KDD .463 (and UNSW .555, Q4) is not explained by balancing. CIC-IDS2017 (.502) and CSE (.498) sit within .004 of .5 and are compatible, which is no evidence for H-ST (the paper's matrices were not shown to come from a stratified split).
- **CSE-CIC-IDS2018, Q2 answered.** On the cleaned counts (Benign 26,115-26,172, attack 4,466-4,508 before balancing) the default SMOTETomek gives **two equal classes of 25,736-25,811 (FS_unscaled) or 25,871-25,934 (FS_scaled)**, against the paper's 25,971: equal yes; the count is 37-235 below. SMOTE raises the attack class to B and the default TomekLinks("all") removes L = 237-379 links. Scaling before SMOTETomek changes L by about 100 (fewer links) and moves n_final up by about 20-300; it is a sensitivity check and not part of `paper_mode`.
- **NSL-KDD arithmetic (observation, not a tested hypothesis).** F4's window / 2 = 28,886, but Table 5's Normal count (before any cleaning) is 30,821; after cleaning B = 30,787-30,814. SMOTETomek raises the attack class to B and removes only L = 79-129 pairs, so n_final is about 61.4k whatever the order. Reaching 57,772 would need L of about 1,800-1,900 links, against the 79-129 observed.
- **Cleaning counts used (for reference).** NSL-KDD: S0 duplicates 629 (rows.dedupe_key; 610 under the session-9 key), sampled-then-cleaned n 59,295-59,325 (V2), deduped-then-sampled 59,156 (V1). CIC-IDS2017: clean S0 drops 2,867 non-finite and 307,078 duplicates (2,520,798 left), then samples 50,416 (D3(a)); D3(b) samples 56,614 and keeps 54,811-54,851. CSE: sampled 32,464, keeps 30,594-30,677 (drops 167-198 non-finite, 1,600-1,672 duplicates).
- **Interpretations fixed before the run** (session file): dedupe key = features + binary label (not the raw label); NSL-KDD V1/V2 here sample per file (the session-9 V1/V2 sampled globally); one seed drives both sampling and SMOTETomek (5 runs per cell); NSL-KDD `protocol_type`/`service`/`flag` and CSE `Protocol` are one-hot encoded for FS_unscaled.
**Impact on reproduction:** `paper_mode` S3 sizes will not land on the paper's n for NSL-KDD (about 61.4k vs 57.8k) and will be close but not equal for CIC-IDS2017 (D3(b), 55-349 high) and CSE (73-469 low); report achieved vs paper counts (`docs/EXPERIMENTS.md`). The paper's n_final and the NSL-KDD / UNSW prevalence remain unexplained; no further hypothesis is pre-registered.

### DEV-24 · FILL · `paper_mode` split: one shuffled, unstratified 70:30 split (planner decision D-SPLIT-PAPER)
**Paper:** §3.2 says "70:30" (and elsewhere a different ratio, DEV-02) and gives no seed, no `random_state` and no word on stratification. The test-set sizes in the hybrid confusion matrices are consistent with `n_test = ceil(0.3 n)` (DEV-10, `[PAPER-ARITHMETIC]`), which is scikit-learn's `train_test_split(test_size=0.3)` rule; that the paper used `train_test_split` stays an assumption.
**Ours (session 20, planner decision):** the most literal reading. `split.splitters.paper_mode_split(y, seed, test_size=0.3)` makes **a single shuffled, unstratified split** of the S3 (balanced) rows with `train_test_split(shuffle=True, stratify=None, random_state=seed)`; the test set has `ceil(0.3 n)` rows. It returns positional indices and a `SplitResult` (sizes and class counts per side) and does no filtering, balancing or fitting; fitted steps are fitted on the train indices afterwards (DEV-17). Stratification is not used because the paper does not state it.
**Impact on reproduction:** `paper_mode` test sizes follow `ceil(0.3 n)`; test prevalence is a random draw around the S3 class share (about .5 after SMOTETomek). Variance across seeds is reported, not hidden. Not a claim that the paper split this way.

### DEV-25 · ADD · `honest_mode` split: stratified k-fold on the unbalanced cleaned data, fit on the train fold only (planner decision D-SPLIT-HONEST)
**Paper:** one split of data that SMOTETomek had already balanced (DEV-01), no repeats (DEV-13).
**Ours (session 20, planner decision):** `split.splitters.honest_mode_folds(y, seed, k=5)` (k configurable, default 5; shuffled `StratifiedKFold`, deterministic given the seed; repeat over seeds for repeated CV) on the S2 data (stateless row filters applied, **no balancing**). Contract for the caller (`bench/harness.py`): per fold, fit every fitted step (one-hot categories, Pearson filter, MI top-30, scaler) on the **train fold only**; apply SMOTETomek, if used, to the **train fold only**; the **test fold keeps its natural class distribution** and is never resampled. The splitter itself fits and resamples nothing (ARCHITECTURE D1). It raises if a class has fewer than k rows.
**Impact on reproduction:** none on `paper_mode`. `honest_mode` numbers are reported next to `paper_mode`, never merged (DEV-13/14).

### DEV-26 · FILL · Q3 decided: the CNN/ANN/MLP baselines are implemented; architectures under-specified (planner decision D-DL)
**Paper:** Tables 7-10 list CNN, ANN and MLP, byte-identical across all four tables (DEV-06, F2) and internally impossible (DEV-06 Amendment). §5.1 gives only: "200 epochs", and that the 70% training part is split again 80:20 into training and validation "for the model's training and validation into epochs" `[PDF-CHECKED]` (text of §5.1, first bullet). No layer count, unit count, kernel size, activation, optimiser, learning rate, batch size, loss or stopping rule is given anywhere `[PDF-CHECKED]`; the paper names no DL framework.
**Ours (session 21, planner decision):** Q3 is answered **yes**: the three DL baselines are implemented (`models/deep.py`), so the registry holds all 14 paper models. Their numbers are **our own `measured` results, never a reproduction** of the paper's DL rows; every report shows `measured` next to `paper_reported` with the F2 / DEV-06 note. No architecture search and no tuning against the paper's numbers.
Backend (tactical choice): **PyTorch, CPU only**, seeded per model (`torch.manual_seed`, a seeded `torch.Generator` for batch order and the validation split). It is the `dl` optional dependency group in `pyproject.toml` (CLAUDE.md §6: kept apart from the core ML set); `make setup` installs `.[dev,dl]` because the DL tests run in the default `make test`. Torch version is recorded in `constraints.txt`.
Values (one place: the frozen dataclass `DeepConfig` / `DEEP_DEFAULTS` in `models/deep_config.py`, torch-free; the repository has no YAML model config and DEV-05's `configs/model_defaults.yaml` was never built, so the dataclass is the pinned config):

| Value | Source | Value used | One-line justification |
|---|---|---|---|
| epochs | **paper** (§5.1) | 200 | stated |
| validation split | **paper** (§5.1) | 20% of the training rows, seeded, stratified, taken inside `fit` from the matrix `fit` receives | stated 80:20 inside the training part; never touches test rows |
| optimiser, lr | paper under-specifies | Adam, 1e-3 | the most common default |
| batch size | paper under-specifies | 256 | keeps 200 epochs on ~60k rows to minutes on CPU |
| loss / output | paper under-specifies | one logit, sigmoid, binary cross-entropy | binary target (normal 0 / anomaly 1) |
| hidden activation | paper under-specifies | ReLU | standard |
| use of the validation split | paper under-specifies ("regulate the training process, avoid over-fitting") | all 200 epochs run; the weights of the epoch with the lowest validation loss are restored | the least invasive reading of "regulate"; no early stop, so the 200 epochs are really run |
| ANN | paper under-specifies | Dense(32) -> output (one hidden layer) | "shallow" is the only distinction between ANN and MLP the names give |
| MLP | paper under-specifies | Dense(64) -> Dense(32) -> output | multi-layer, still small |
| CNN | paper under-specifies | features as a 1-channel sequence: Conv1d(1,16,3, same padding) -> ReLU -> Conv1d(16,32,3, same padding) -> ReLU -> global max pool -> Dense(32) -> output | smallest 1-D CNN with two conv layers |

Runtime note (session 21): torch runs with **one intra-op thread** (`torch.set_num_threads(1)` in `models/deep.py`). With xgboost imported first, multi-threaded torch segfaults on macOS arm64 (two OpenMP runtimes, xgboost's and torch's `libomp`, in one process; reproduced in isolation, fixed by one thread, `OMP_NUM_THREADS=1` has the same effect); one thread also fixes the float reduction order, so a seeded run repeats exactly.

Identical architecture and hyper-parameters across the four datasets (only the input width differs), as DEV-05 required. **Impact on reproduction:** none claimed; independently trained DL models on four different datasets must give four different metric sets, which is itself the direct test of DEV-06.

### DEV-27 · FILL · Two hybrid variants: `hybrid_combo` (paper-faithful, OR rule) and `hybrid_proba_avg` (honest, soft vote) (planner decision D-HYBRID)
**Paper:** Algorithm 1: `[RandomForestClassifier(), XGBClassifier()]` aggregated by combo's `SimpleClassifierAggregator(classifiers, method='average')`; parameters "100 <- Number of Trees, 1.0 <- Learning rate, 4 <- Max depth" with no statement of which learner each applies to `[PDF-CHECKED]` (`docs/PAPER_NOTES.md` §3.3 [GAP]). DEV-09's Amendment established, from the combo 0.1.3 source, that `predict()` averages the **hard** labels and thresholds at 0.5: an OR for two estimators.
**Ours (session 21):** `models/hybrid.py` registers **two** variants over the same base models, with the one consistent reading of the parameters (the DEV-09 / PAPER_NOTES reading): `RandomForestClassifier(n_estimators=100, max_depth=4)` and `XGBClassifier(n_estimators=100, learning_rate=1.0, max_depth=4)`, both with `random_state` = the seed, all other arguments the library defaults.
- **`hybrid_combo` (paper-faithful; `paper_mode`).** The real `combo.models.classifier_comb.SimpleClassifierAggregator([rf, xgb], method='average')`, default `threshold=0.5`, fitted on the same train matrix. `predict()` = combo's output (hard-label mean >= 0.5). `predict_proba()` = combo's soft average (a separate method in 0.1.3).
- **`hybrid_proba_avg` (honest; `honest_mode` reports both).** Mean of the two models' `predict_proba[:, 1]`, thresholded at 0.5 (`>=`); `predict_proba()` returns the two-column mean.
- **Observed behaviour of combo 0.1.3 on Python 3.14.0 / scikit-learn 1.9.1 / xgboost 3.4.1 (session 21, `[VERIFIED]` by `tests/unit/test_models_hybrid.py`).** On 300 synthetic rows where the two base models disagreed on 34, `predict()` equalled `rf.predict(X) | xgb.predict(X)` on every row (OR rule); `predict_proba()` returned an `(n, 2)` array equal to the mean of the base models' `predict_proba`. The test builds a case (a stub pair of base estimators with fixed hard labels and probabilities) where RF says attack with p = .55 and XGB says benign with p = .10: combo predicts attack (OR), the proba average (0.325) predicts benign.
- **F1 consequence.** The paper's hybrid is not a probability ensemble: for two estimators it flags a flow whenever either base model does, so its recall is at least that of each base model and its false-positive rate at least that of each. Hence `paper_mode` uses `hybrid_combo`, and the hybrid's recall advantage over RF and XGBoost alone (Tables 7-10) is expected from the rule itself, not as evidence of a better learner (weak `[PAPER-ARITHMETIC]` support in DEV-09's Amendment). `honest_mode` reports both so the effect of the OR rule is measured, not assumed. This supersedes the "implemented by us, no `combo`" plan in PROJECT_STATE (session 20) and the `aggregation="soft"` flag in `docs/ALGORITHMS.md`: the variants are two registry entries, not a flag.
**Impact on reproduction:** `paper_mode` hybrid rows come from the paper's own code path; `hybrid_proba_avg` is a named variant and is never put in the paper-mode column.

### DEV-28 · FILL · Q5 closed: combo version pinned at 0.1.3 (planner decision D-COMBO)
**Paper:** names the `combo` package, no version (Q5).
**Ours (session 21):** the F1 / DEV-09 source reading was done on 0.1.3, which is also the **latest release on PyPI** (`pip index versions combo`: 0.1.3 is newest; no later release exists). Pinned `combo==0.1.3` in `pyproject.toml` `dependencies` and in `constraints.txt`, with its dependency `pyod` (3.6.6). Installed by approach (1) of the planned three: `pip install -c constraints.txt combo==0.1.3` into the project venv (Python 3.14.0, macOS arm64) built and imported cleanly; approaches (2) and (3) were not needed. The sdist SHA-256 (from `pip download combo==0.1.3 --no-deps`): `6536d6d2f0a7a3a136c2127ba82c4bd640fc245c282c2d0060ad49070e57f42a`. That the paper used 0.1.3 is **an assumption** (it is the only version a fresh install would get today and the only one read); the OR rule is pinned by test so a different version cannot silently change `paper_mode`.
**Impact on reproduction:** none beyond DEV-27; Q5 is closed as "pinned, assumption stated".

### DEV-29 · FILL · M5 metrics and the two run orders, frozen before the first real number (planner decisions D-METRICS, D-RUN-ORDERS)
**Paper:** reports Accuracy, Precision, Recall, F1, TNR, FPR, FNR (Eq. 1-6) and an "AUC" that is `(TPR+TNR)/2` on hard labels (DEV-15, F1); one split per dataset, no seed, no repeats (DEV-13); the order of operations is Fig. 1's (DEV-01, DEV-17).
**Ours (session 22; implemented in `eval/metrics.py` and `bench/harness.py`, spec frozen in the commit that precedes the first real-data run):**
1. **Metrics (one module, `eval/metrics.py`; positive class = attack = label 1).** Accuracy, precision, recall (TPR), specificity (TNR), F1 (Eq. 4 from the precision and recall), FPR, FNR, the confusion counts (TP, TN, FP, FN), `paper_auc` = `(TPR+TNR)/2` on hard labels, always labelled **"paper_auc (hard-label, F1)"** and never put in one column with `roc_auc`, `roc_auc` (`sklearn` ROC-AUC of `predict_proba[:, 1]`) and `pr_auc` (average precision of `predict_proba[:, 1]`). For `hybrid_combo`, `roc_auc` and `pr_auc` use combo's `predict_proba` and carry the flag **"combo predict/predict_proba disagree by construction (F1/DEV-28)"**. Degenerate cases: a ratio with a zero denominator is `None` (never 0 or NaN), F1 is 0 when TP = 0 and at least one of FP, FN is non-zero and `None` when there is no positive and no predicted positive, `roc_auc` is `None` when `y_true` has one class and `pr_auc` is `None` when it has no positive. Summaries over seeds or folds are mean and **sample** standard deviation (ddof = 1; `None` for one value), over the defined values only, with the count reported.
2. **`paper_mode` run order** (`bench/harness.py` only): S0 -> per-file stratified sample (`stratified_sample(by=attack_category, within=source_file, frac=0.4, rounding="half_up")`, DEV-16) -> `rows.clean_rows` (non-finite drop, then duplicates on features + binary label) -> one-hot of the string feature columns (vocabulary from the cleaned frame) -> `smote_tomek` (imbalanced-learn defaults, `random_state` = seed) on the **full** data -> `paper_mode_split(seed)` (70:30, unstratified, DEV-24) -> on the **train split only**: `PearsonFilter(0.90)`, `MutualInfoSelector(k=30)`, `Standardizer` (DEV-17) -> each model fitted on train, scored on test.
3. **`honest_mode` run order:** the same S0 -> sample -> `clean_rows` -> one-hot, then `honest_mode_folds(seed, k=5)` on the **unbalanced** S2 rows; per fold: `PearsonFilter`, `MutualInfoSelector`, `Standardizer` fitted on the **train fold only**; **arm U** = no balancing, **arm B** = `smote_tomek` on the train fold only (before the Pearson filter, in the paper's relative order, ARCHITECTURE D4). The test fold is only transformed, never resampled. Metrics on the test fold per fold, then mean and std over folds. Departure from ARCHITECTURE D4's text: the one-hot vocabulary is fitted on the full cleaned frame (label-free), not per fold, because the brief places one-hot before the folds.
4. **Cleaning order.** Sample-then-clean, which is DEV-23's **V2** (the brief called it "V1"; DEV-23 defines V1 as dedupe-then-sample; session file, decision 1). Both are REFUTED for the NSL-KDD n window (DEV-23).
5. **Seeds.** `paper_mode` seeds {0, 1, 2}; `honest_mode` seed 0 with 5 folds. One seed drives the sample, SMOTETomek, the split and the model seeds of a run; MI uses the same seed. Mean and std are over seeds (`paper_mode`) or folds (`honest_mode`). No other seed is run.
6. **Models.** All 15 registered (`PAPER_MODEL_NAMES` + `hybrid_proba_avg`) with their registry defaults (DEV-05/26/27), `n_jobs = 1`. `ModelConfig.forbidden_columns` = the dataset's metadata columns, label, raw label and category columns; the harness only ever hands a model the selected, scaled feature columns, and the input guard rejects a forbidden name anyway.
7. **A model that fails is not dropped.** The harness records it as NOT RUN with the exception type and message and logs it at ERROR; it never retries with other settings.
8. **No tuning, no extra arms, no extra seeds, no re-run to improve a number.** This is a measurement, not a hypothesis test.
**Impact on reproduction:** `paper_mode` measured numbers are compared with Table 9 as `measured` next to `paper_reported`; no row is called a reproduction unless the numbers agree under the paper's own definitions (DEV-15 for AUC, DEV-06/F2 for the DL rows). `honest_mode` minus `paper_mode` is an inflation estimate under the same pipeline, with the caveats F1 (AUC definition), F2 (DL rows), F5 (the paper's own balancing is not default SMOTETomek, so `paper_mode`'s test prevalence is about .5, not .463).

### DEV-30 · FILL · M5b: UNSW-NB15 `paper_mode` / `honest_mode` frame, NSL-KDD primary variant, run guard (planner decisions D-NSL-VARIANT, D-UNSW-SPEC, D-GUARD; frozen before the first real UNSW number)
**Paper:** Table 6 (seven categories, 80,960 rows), Fig. 7 / the F4 window (n 42,601-42,603, test prevalence .555), Table 10; no sampling fraction, no source file, no cleaning detail for UNSW-NB15.
**Ours (session 23; code `bench/{study,harness,loaders,guard,cli}.py`, config `configs/unsw_nb15_m5.yaml`):**
1. **NSL-KDD primary variant (record, no re-run).** The NSL-KDD `paper_mode` run (DEV-29) used sample-then-clean, which is DEV-23's **V2**. The "V1" wording in the M5 brief was a planner error (DEV-23 defines V1 as dedupe-then-sample). **V2 is the primary variant for M5.** Nothing is re-run.
2. **UNSW-NB15 `paper_mode` frame.** Source = the partition files (Q8, DEV-19 Am. 2), **restricted to `UNSW_NB15_testing-set.csv`** and to the seven Table 6 classes (Generic, Normal, Exploits, DoS, Fuzzers, Reconnaissance, Analysis; Backdoor, Shellcode, Worms are dropped as in Table 6). This is candidate **C2** of `docs/evidence/data_unsw_nb15.py` (the partition candidate whose cleaned n, 53.5k, is nearest to the F4 window; DEV-10 Am. 3). It is a choice of experimental frame, **not a claim that the paper used that file**; **Table 6 is not reproduced** (D1 NOT-FOUND, DEV-10 Am. 3, DEV-19 Am. 2) and every UNSW number is labelled so.
   - **No sampling step** (`sampling: false`): no rule in the D1 family reproduces Table 6, so sampling a fraction would be invented. **This is a deviation from the NSL-KDD pipeline and from the paper's Fig. 1 sampling stage, recorded here.**
   - Stateless filters: NaN/inf drop, then duplicates on `feature_columns()` + the binary label (`rows.clean_rows`), the same code as NSL-KDD. Expected S2 n = 53,475 (script notation `C2 A2(K2)`; the 53,456 of the brief is the variant `A1(K1)` that dedupes before the class restriction and ignores the label: 19 rows apart; session file, decision 1).
   - One-hot of the string feature columns the loader leaves as strings (`proto`, `service`, `state`); `id` and `source_file` are metadata (DEV-19 Am. 2/3), never features, never in the dedupe key.
   - SMOTETomek with imbalanced-learn defaults on the full data, `paper_mode_split` (one unstratified 70:30), Pearson > 0.90, MI top 30 and StandardScaler fitted on the train split only, all 15 models, seeds {0, 1, 2}: identical to DEV-29.
   - **F5 caveat carried over:** the paper's UNSW test prevalence is .555; default SMOTETomek gives .5 exactly, and the share before balancing is about .36 here, so the `paper_mode` test set is balanced and the `honest_mode` test folds keep the natural share (about .36).
3. **UNSW `honest_mode`:** the same S2 frame, `honest_mode_folds` stratified 5-fold seed 0, arm U (no balancing) and arm B (SMOTETomek on the train fold only), as DEV-29. `metadata_columns` (`id`, `source_file`) plus the label, raw label and category columns are the harness's `forbidden_columns`; tests prove none reaches a model.
4. **Study config generalized, NSL-KDD unchanged.** New optional study keys: `sampling` (default `true`; `false` requires `dataset.sample_frac: null`), `keep_source_files`, `keep_categories` (default unset). `PipelineConfig.sample_frac` is `float | None`; unset restriction keys are left out of the hashed config, so the NSL-KDD config hash is unchanged (tested against the committed run log). `scripts/run_nsl_kdd.py` is byte-identical.
5. **Run guard.** The generalized runner (`bench/cli.py`) refuses to start a model run when `git status --porcelain` is non-empty; `--allow-dirty` exists for plumbing checks only, and `report` tooling refuses to turn any run log with `git.dirty` not `false` into a `RESULTS.md` line. Git state is read once per process, before the first run. `--stages-only` (counts, no model) does not need a clean tree.
6. **Same discipline as DEV-29:** no tuning, no extra arms or seeds, no re-run to improve a number; a failed model is NOT RUN with its reason.
**Impact on reproduction:** UNSW `paper_mode` numbers sit next to Table 10 as `measured` / `paper_reported` with "Table 6 not reproduced"; DEV-07 (LR F1 = recall; KNN Eq. 4) and F2 (identical DL rows) apply to the reported side; the prevalence of each test set is reported next to every comparison.

#### Amendment to DEV-30 (Amendment 1, session 23, planner decision D-SVC-CAP; written and committed before the arm U rerun)
**Incident.** In the first M5b run, `honest-U-s0` (UNSW-NB15, no balancing) never finished its first linear-SVM fit: >2 h on the Mac (killed), >3.9 h on ada (cancelled, job 5474). The other 14 models, arm B and `paper_mode` had finished. The registered design was not changed during the run.
**Diagnosis (replay of arm U fold 0, seed 0, same 42,780 x 30 training matrix built with the harness functions; scratch scripts, not in the repo).**
- plain `SVC(kernel="linear")` converges in **342,293** libsvm iterations, ~10 s (diagnostic note only: it is not an arm and is not used);
- `SVC(kernel="linear", probability=True, random_state=1 / 2)` converges in about 150-160 s;
- `SVC(..., probability=True, random_state=0)` (the harness seed): with `max_iter = 10^7` the solver terminates unconverged after **200 s**, with `max_iter = 10^8` unconverged after **699 s** (>290 x the iterations a converged fit needs); uncapped, a verbose fit showed one of libsvm's five internal Platt-scaling fits finishing (347,963 iterations) and the next passing 3 x 10^7;
- **likely cause: outliers beyond 20 sigma in 9 of 30 standardized columns (max 124 sigma), with nearly all support vectors at the C bound (11,266 of 11,297); not proven.** sklearn 1.9's libsvm uses its own random generator, so the seed-0 subsets should not depend on the platform; both machines stalled.
**Decision (rule: uniform, all arms and modes, general).**
1. `svm` and `kernel_svm` (the two libsvm-based SVC models) run with `max_iter = 10^8` (`models/svc.py`, `LIBSVM_MAX_ITER`). **The cap value was chosen from the arm U seed-0 replay: a round number far above the ~342,000 iterations a converged fit needs and far below the runaway; it was not tuned on any result.** A fit that reaches the cap (sklearn `ConvergenceWarning` or `n_iter_` at the cap) is **NOT RUN for that fold**, reason *"libsvm did not converge within 10^8 iterations (Platt scaling subset, seed S)"*. Mean ± std over converged folds only, always shown as "k/5 folds" (`bench/report.py`).
2. **Unchanged:** seed, `random_state`, `probability=True`, C, kernel, data; no plain-SVC arm. The config hash does not include the cap (the hashed config holds pipeline and `ModelConfig` only), so the hashes of the existing NSL-KDD logs and of the UNSW `paper_mode` logs are unchanged; the cap does not alter any fit that converges below it (tested: identical predictions and probabilities).
3. **The cap does not affect any completed fit in the committed logs.** Slowest completed `svm` / `kernel_svm` fits: NSL-KDD 94.7 s / 46.0 s; UNSW `paper_mode` `svm` 67-79 s, UNSW `kernel_svm` 87.6 s; UNSW `honest-B-s0` `svm` folds 1-4 89-99 s. At the ~50,000-130,000 iterations/s measured, 10^8 iterations take >12 min, so these fits finished far below the cap. **One completed fit took longer than 600 s: UNSW `honest-B-s0` fold 0 `svm`, 3,231.8 s (F1 0.8227, Mac, original run).**
4. **Arm B fold 0 replay (same 48,704 x 30 training matrix, seed 0, `probability=True`, no cap; Mac, verbose iteration counts).** Two of the internal fits finished at 353,423 and 491,899 iterations; the third needed **163,200,801 iterations** (> 10^8, 1.6 x the cap); the other three internal fits 356,304 / 390,371 / 735,058 and the final fit 735,058. **Maximum over the six solves: 163,200,801 iterations; wall time of the whole replay 2,606.8 s (Mac).** (Replay result added after the arm U / arm B reruns were started from commit 01720b0; it does not change them.) Per the planner's rule that cell is **NOT RUN under the uniform cap**; the old F1 0.8227 / 3,232 s is kept only as a diagnostic note here and in the session file, never in a results table. Because `honest-B-s0` must record the NOT RUN in its own log, arm B is rerun in full on ada (the other four folds repeat; the Mac log of the first B run is kept under `results/logs/superseded/` as a diagnostic, with the platform change noted), and arm U is rerun in full on ada.
**Impact:** the SVM row of arm U (and of arm B fold 0) may report fewer than 5 folds; every report shows the converged-fold count and the reason. The paper's SVM claim for UNSW is therefore compared on converged folds only.

**Outcome of the reruns (session 23, commit 01720b0, `git.dirty` false in every UNSW log):** arm U on ada: `svm` converged in folds 1-3 (214-226 s) and was NOT RUN in folds 0 (3,630 s to reach the cap) and 4 (264 s): **3/5 folds**; `kernel_svm` 5/5. Arm B on ada: `svm` converged in folds 0, 2, 4 (345-403 s) and was NOT RUN in folds 1 (9,937 s) and 3 (4,655 s): **3/5 folds**; fold 0 converged on ada although the Mac's first B run needed 3,232 s there, and folds 1 and 3, which converged in 89-99 s on the Mac, hit the cap on ada. **Correction to the diagnosis above:** which folds converge is therefore *not* platform-independent (libsvm's random subsets, and the SMOTETomek rows, differ slightly between macOS arm64 / Python 3.14 and Linux x86 / Python 3.12: arm B train fold 1 has 48,652 rows on ada vs 48,656 on the Mac); the cap rule is what keeps the study well-defined across platforms. For the 12 other models arm B's mean F1 differs between the two platforms by at most 0.0014 (SVM +0.0029, different converged folds). `paper_mode` (seeds 0-2) ran on the Mac, arms U and B on ada; each log records its platform. The Mac `honest-B-s0` log of the first run is `results/logs/superseded/` (diagnostic only).

### DEV-31 · FILL · M5c: CIC-IDS2017 `paper_mode` / `honest_mode` frame (planner decision D-CIC17-SPEC; frozen before the first real CIC-IDS2017 number)
**Paper:** Table 4 (13 classes), Fig. 8 (`Protocol_6` / `Protocol_0` one-hot columns; `Destination Port` first by mutual information), the F4 window (n_final 89,051-89,053; test prevalence .502), Table 8. No sampling fraction, no file scope and no cleaning detail are stated for CIC-IDS2017 (DEV-03).
**Ours (session 24; code `bench/{study,harness,loaders,runlog}.py`, config `configs/cic_ids2017_m5.yaml`, runner `scripts/run_cic_ids2017.py`):**
1. **`paper_mode` frame.** S0 (`cic_ids2017.load`, 2,830,743 rows, 78 float64 features, DEV-21) -> per-file stratified sample (`stratified_sample(by=attack_category, within=source_file, frac=0.02, rounding="half_up")`; Table 4 reproduced exactly by this rule, DEV-16 Am. 3 / DEV-21) -> `rows.clean_rows` (NaN/inf drop, then duplicates on `feature_columns()` + the binary label) i.e. **sample, then clean = DEV-23's D3(b)**, the variant that landed NEAR the F4 window -> one-hot step (**not applicable**, item 3) -> `smote_tomek` (imbalanced-learn defaults, `random_state` = seed) on the FULL data -> `paper_mode_split` (one unstratified 70:30, DEV-24) -> `PearsonFilter(0.90)`, `MutualInfoSelector(30)`, `Standardizer` fitted on the TRAIN split only (DEV-17) -> all 15 models (registry defaults, DEV-05/26/27; libsvm cap DEV-30 Am. 1) -> metrics on the test split. Seeds {0, 1, 2}.
2. **`Destination Port` stays a model feature** (the paper's own protocol, DEV-08). The brief's name `Dst Port` is CSE-CIC-IDS2018's; CIC-IDS2017's column is `Destination Port` (same feature by description, DEV-08). The ablation is a later, separate session; every result of this run is labelled "`Destination Port` still in".
3. **The paper's `Protocol` one-hot (Fig. 8) is NOT APPLICABLE to this S0 (brief deviation, found at the first real-data check).** The brief specified "one-hot of Protocol (paper Fig 8)". The 79-field header of the eight `MachineLearningCVE` files (`[VERIFIED-DATA]`, DEV-21, integrity script; `grep` of the header in this session) has **no `Protocol` column**: the 78 features run from `Destination Port` on and are all float64. The dataset's other CSV distribution (the 85-column labelled-flows variant with `Flow ID`, the IP addresses, `Protocol` and `Timestamp`) is `[RECALLED]`, not verified here, and was not acquired; `docs/PAPER_NOTES.md` [GAP] gives the paper 80 and 84 columns for the two CIC datasets, i.e. a wider table than our 78 features. The paper's Fig. 8 shows `Protocol_6` / `Protocol_0`, so the paper's feature matrix evidently had a `Protocol` column that ours does not: **our model matrix is the 78-feature version, one feature set smaller than the paper's** (a stated difference; its effect on any number is unmeasured). M3 had built `OneHotEncoder` as "Protocol where present" for exactly this case (`skipped_columns_`), and the harness one-hot only encodes non-numeric columns, of which this S0 has none; so the one-hot step is a no-op here and **no column is invented, reconstructed or imputed**. A real-data test (`tests/integration/test_cic_ids2017_s2_real.py`) pins this: no `Protocol*` column in S2, 78 numeric features. Getting `Protocol` would mean acquiring the other CSV variant (a separate gated download, rule 5(c)) and changing the data subset (rule 5(d)): not done, and flagged to the planner in the session report.
4. **Both `Fwd Header Length` columns stay in S0** (Q10, DEV-21 Am. 1); exactly one must survive the Pearson filter (test `test_preprocess_leakage`); which one survives is read from each run log's `pearson_dropped` and reported.
5. **`honest_mode`:** the same S2 frame through the one-hot, `honest_mode_folds` stratified 5-fold, seed 0; per fold Pearson / MI / scaler fitted on the TRAIN fold only; arm U no balancing, arm B `smote_tomek` on the train fold only; the test fold is never resampled (DEV-25, DEV-29). `source_file` (the only metadata column), the label, `attack_type` (raw label) and `attack_category` are the harness's `forbidden_columns`.
6. **Study config.** No new config key is needed. `FeatureReport` gains `mi_ranking` and the run log's `features` block gains `mi_ranking` (every Pearson-kept column with its mutual-information score, best first; logging only: no fitted step and no config hash changes, so every committed NSL-KDD and UNSW config hash is unchanged, tested against all ten logs), so the top-10 MI features of the `paper_mode` train split come from the run's own log. `cic_ids2017` is added to `bench/loaders.py` and to `scripts/report_study.py`.
7. **Same discipline as DEV-29 / DEV-30:** no tuning, no extra arms or seeds, no re-run to improve a number; a model that fails or hits the 10^8 libsvm cap is NOT RUN with its reason; run guard on (dirty tree refused; `--allow-dirty` runs never reach `RESULTS.md`); metrics only through `eval/metrics.py`.
8. **F5 carried over.** The paper's CIC-IDS2017 test prevalence is .502; default SMOTETomek gives exactly .5 before the split, so the `paper_mode` test share is about .5 (compatible, DEV-23) and the `honest_mode` test folds hold the natural share after cleaning (not .5). F1 differences between the modes therefore mix leakage with a prevalence change; `pr_auc` against the natural prior is reported next to them.
**Impact on reproduction:** CIC-IDS2017 `paper_mode` numbers sit next to Table 8 as `measured` / `paper_reported`; Table 4 is reproduced at S1 (DEV-16/21) but the paper's n_final is not (D3(b) NEAR, 55-349 rows high, DEV-23); no row is called a reproduction unless the numbers agree under the paper's definitions (DEV-15, DEV-06/F2).

**Outcome (session 24, frozen commit 2a37f2b, `git.dirty` false in all five logs, all runs on ada):** S1 56,614 (Table 4 sum), S2 54,836 / 54,851 / 54,811, `paper_mode` S3 89,218 / 89,108 / 89,120 (F4 window 89,051-89,053: NEAR, 55-167 rows high), `paper_mode` test attack share .5002 (paper .502), `honest_mode` test share .1834. `Destination Port` ranks 1st by MI on the `paper_mode` train split in all three seeds (1st of 45 / 43 / 44 columns kept by Pearson); it was a feature in every run. **Item 4 (Q10) refined:** `Fwd Header Length` survives the Pearson filter in seeds 0 and 1 (the copy `.1` is dropped); in seed 2 **neither** copy survives (`Fwd Header Length` is itself correlated above 0.90 with an earlier column in that train split), so "exactly one survives" holds for 2 of 3 seeds; the filter behaved as specified. `svm` hit the 10^8 libsvm cap in 7 of 13 runs/folds (`paper_mode` 1/3 converged, arm U 3/5, arm B 2/5); no other model failed. Item 3 stands: no `Protocol` column, one-hot not applicable, our feature set is the 78-feature version. Process: the run guard refused two submissions made from a dirty ada working tree (logs and Slurm output written inside the clone); parallel ada jobs now write to directories outside the clone.

### DEV-32 · FILL · M5d: CSE-CIC-IDS2018 `paper_mode` / `honest_mode` frame, streaming S1 path, `Protocol` one-hot key, disk guard (planner decision D-CSE-SPEC; frozen before the first real CSE-CIC-IDS2018 number)
**Paper:** Table 2/3 (ten daily files, `frac=0.002` per file), Fig. 8 (`Protocol_6` / `Protocol_0` one-hot columns), Fig. 7 and the F4 window (n_final 51,941-51,943; test prevalence .498), Table 7. No cleaning detail, no seed.
**Ours (session 25; code `bench/{study,harness,loaders,streaming,guard,cli}.py`, config `configs/cse_cic_ids2018_m5.yaml`, runner `scripts/run_cse_cic_ids2018.py`; written before any of it):**
1. **`paper_mode` frame.** S0 (the ten files, 16,232,943 data rows, 78 float64 features + `Timestamp`, DEV-22) is **streamed, never held** -> per-file stratified sample (`by=attack_category`, `within=source_file`, `frac=0.002`, `rounding="half_up"`, seed; the DEV-22 two-pass streaming sampler, per-file scope, which equals `stratified_sample(within="source_file")` row for row; Table 3 reproduced exactly at this stage, DEV-16 Am. 5 / DEV-22) -> `rows.clean_rows` (NaN/inf drop, then duplicates on `feature_columns()` + the binary label) i.e. **sample, then clean = DEV-23's D3 for CSE** (the variant that landed NEAR the F4 window, 73-469 rows below) -> **explicit one-hot of `Protocol`** (item 3) -> `smote_tomek` (imbalanced-learn defaults, `random_state` = seed) on the FULL data -> `paper_mode_split` (one unstratified 70:30, DEV-24) -> `PearsonFilter(0.90)`, `MutualInfoSelector(30)`, `Standardizer` fitted on the TRAIN split only (DEV-17) -> all 15 models (registry defaults, DEV-05/26/27; libsvm cap DEV-30 Am. 1) -> metrics on the test split. Seeds {0, 1, 2}. **`Dst Port` stays a model feature** (the paper's own protocol, DEV-08); the ablation is a later session and every result of this run is labelled "`Dst Port` still in".
2. **Streaming S1 path (the only structural code change).** `cic_ids2018.load` refuses above `DatasetConfig.max_memory_gib` (the full set is about 21 GiB) and is not used. A new `bench/streaming.py` builds, for exactly the seeds the selected runs need, `sample_streaming_seeds(chunk_source(config), "attack_category", 0.002, seeds, per_file=True, rounding="half_up")` (one read of the ten files for all seeds) and wraps the result in a `PresampledDataset`: a `LoadedDataset` whose `frame` is an **empty** frame with the S0 columns (S0 is never in memory; `feature_columns()` is therefore the real one), plus the S0 label / category counts taken from the sampler's pass-1 cell sizes and one S1 frame per seed. `harness.prepare_s2` uses those: stage `S0` is built from the stream's counts and stage `S1` from the sampled frame; everything after S1 is the unchanged code. A `PresampledDataset` combined with a `keep_*` restriction, or with a seed it was not built for, or with a different `sample_frac` / `within_column` / `rounding` than the study's, raises. Memory: the loader refuses to start if `chunk_rows x BYTES_PER_ROW x 2` (the chunk, as `cic_ids2018.estimate_load_bytes` counts it) exceeds `max_memory_gib`; the config sets `max_memory_gib: 6.0` explicitly (a Slurm job on ada has 8 GiB) and the peak RSS of the loader is logged.
3. **`Protocol` one-hot (paper Fig. 8; unlike CIC-IDS2017, this S0 has the column, DEV-22 / DEV-31 item 3).** `Protocol` is numeric (float64) in the 78 features, so the harness's "encode the non-numeric columns" rule would leave it as one numeric feature. A new **strict** optional study key `one_hot_columns: [Protocol]` makes the harness encode the named columns **in addition to** the non-numeric ones (vocabulary from the cleaned frame, label-free, DEV-29 decision 3; indicators `Protocol_<code>` as in Fig. 8, `6.0` -> `Protocol_6`). **A named column that is not a feature column raises** (no silent skip; `OneHotEncoder`'s own "skip where absent" behaviour is not used for a named column). The key is hashed only when set, so every existing config hash is unchanged (tested against all fifteen committed NSL-KDD / UNSW / CIC-IDS2017 logs). The codes actually found (per seed, in S2) are written to the run log (`one_hot`, present only when the key is set) and reported in the session file; the codes are not assumed here.
4. **`honest_mode`.** The same S2 frame through the one-hot, `honest_mode_folds` stratified 5-fold, seed 0; per fold Pearson / MI / scaler fitted on the TRAIN fold only; arm U no balancing, arm B `smote_tomek` on the train fold only; the test fold is never resampled (DEV-25, DEV-29). **Metadata columns the loader marks:** `Timestamp` and `source_file` (`cic_ids2018.load`'s `metadata_columns`; the streaming frames carry both). The harness's `forbidden_columns` are those two plus `label`, `attack_type` (raw label) and `attack_category`; none can reach a model (the input guard also rejects them). The sampled frame is the one place a Timestamp string is kept (a string, never parsed, DEV-22), and it is excluded from the dedupe key because `feature_columns()` excludes metadata.
5. **Disk-space guard (carried debt, session 24).** The generalized runner (`bench/cli.py`, `bench/guard.py::require_free_space`) refuses to start a model run when the free space on the volume of `--out-dir` (the nearest existing ancestor) is below `--min-free-gib` (default 2.0), and logs the free space at the start of every invocation, `--stages-only` included (that mode writes nothing and is only informed, not refused). It applies to every dataset that uses the generalized runner on whichever machine it runs; `scripts/run_nsl_kdd.py` stays byte-identical to its M5 freeze (DEV-30) and has no guard.
6. **Same discipline as DEV-29 / DEV-30 / DEV-31:** no tuning, no extra arms or seeds, no re-run to improve a number; a model that fails or hits the 10^8 libsvm cap is NOT RUN with its reason; run guard on (dirty tree refused); metrics only through `eval/metrics.py`; one `--out-dir` and one Slurm output per job, both outside the clone.
7. **F5 carried over.** The paper's CSE-CIC-IDS2018 test prevalence is .498; default SMOTETomek gives exactly .5 before the split, so the `paper_mode` test share is about .5 (compatible, DEV-23), and the `honest_mode` test folds hold the natural post-cleaning share (about .15, DEV-22 D3). F1 differences between the modes therefore mix leakage with a prevalence change; `pr_auc` against the natural prior is reported next to them. Descriptive MI ranking (top 10, `Dst Port`'s rank) is reported, not interpreted.
**Impact on reproduction:** CSE-CIC-IDS2018 `paper_mode` numbers sit next to Table 7 as `measured` / `paper_reported`; Table 3 is reproduced exactly at S1 (DEV-22) but the paper's n_final is not (NEAR, DEV-23); no row is called a reproduction unless the numbers agree under the paper's definitions (DEV-15, DEV-06/F2).

**Outcome (session 25, frozen commit 563557f, `git.dirty` false in all five logs, all runs on ada):** streamed S0 16,232,943 rows (59 header lines dropped), S1 32,464 (Table 3 total), S2 30,677 / 30,609 / 30,623 (seeds 0-2), `paper_mode` S3 51,622 / 51,498 / 51,472 (F4 window 51,941-51,943: NEAR, 319-471 rows **below**), `paper_mode` test attack share .5015 mean (.4999 / .5006 / .5042; paper .498), `honest_mode` test share .1470 (both arms). **`Protocol` codes found in S2: 0, 6, 17** (`Protocol_0`, `Protocol_6`, `Protocol_17`) for every seed; the one-hot was present in the model matrix before selection; the Pearson filter dropped `Protocol_17` in every run, `Protocol_6` is in the MI top 30 in every run and `Protocol_0` in some folds. `Dst Port` ranks 1st by MI on the `paper_mode` train split in all three seeds (1st of 42 / 45 / 46 columns kept by Pearson); it was a feature in every run. Loader metadata columns were `Timestamp` and `source_file` (forbidden model inputs with the label, `attack_type`, `attack_category`). Streaming read: 502 s for three seeds, peak RSS 1.04 GiB (`max_memory_gib` 6.0). `svm` hit the 10^8 libsvm cap in 3 of 3 `paper_mode` runs, 1 of 5 arm U folds and 5 of 5 arm B folds (NOT RUN, reason recorded; arm B's capped fits took 2,248-26,615 s); no other model failed. Process: parallel jobs wrote outside the clone, no guard refused a submission; the account's QoS ran two jobs at a time, so the jobs overlapped less than five-way.

### DEV-33 · ADD · M6b: leakage decomposition, prevalence-matched views, `Dst Port` ablation, hybrid-variant comparison (planner decision D-M6B-DESIGN; frozen before any M6b code or number)
**Paper:** one split of data SMOTETomek had already balanced (DEV-01, DEV-24), no repeats (DEV-13), a test prevalence of about .5 (F5), `Dst Port` / `Destination Port` ranked first by MI (DEV-08), an "AUC" that is hard-label balanced accuracy (DEV-15), a hybrid that is combo's hard-label mean thresholded at 0.5 (DEV-27).
**Problem:** M5-M5d show `honest_mode` F1 below `paper_mode` F1 on all four datasets, but the two modes differ in four things at once: synthetic rows in the test set, SMOTETomek-before-split leakage, whether the training set is balanced, and the test prevalence (`paper_mode` about .50; `honest_mode` .48 NSL-KDD, .36 UNSW-NB15, .18 CIC-IDS2017, .147 CSE-CIC-IDS2018). Their difference is a mix. M6b measures the four parts separately, on the same real rows, and nothing more.
**Ours (session 26; nothing below was fixed after seeing any M6b number):**
1. **Frame.** For each dataset the S2 frame the frozen M5 config produces (`configs/{nsl_kdd,unsw_nb15,cic_ids2017,cse_cic_ids2018}_m5.yaml`; `harness.prepare_s2`): NSL-KDD V2 sample-then-clean (DEV-30), UNSW-NB15 partition C2 testing file, seven classes (DEV-30), CIC-IDS2017 D3(b) (DEV-31), CSE-CIC-IDS2018 D3, `Protocol` one-hot (DEV-32); the one-hot vocabulary is fitted on the cleaned frame as in M5 (DEV-29 item 3). **Brief-versus-record note (decided, not a stop):** the brief calls the UNSW frame "the 53,456-row partition candidate"; DEV-30 item 2 records that the frozen config yields **53,475** rows (53,456 is the variant `A1(K1)`, 19 rows apart, a planner slip noted in session 23). The frozen config is the frame (the brief's own words: "the S2 frame produced by the dataset's frozen `paper_mode` cleaning"); using it also keeps H0/H1 comparable with arms U/B. Fold seed `s` in {0, 1, 2} drives, as `paper_mode`'s seed did (DEV-29 item 5): the sample (NSL-KDD, CIC-IDS2017, CSE), the folds, every SMOTETomek call, the MI selector, every model and the synthetic-row fold assignment. `honest_mode_folds(y_S2, s, k=5)` gives the real-row fold assignment, shared by every arm.
2. **Arms** (fitted steps, in this order, always on that arm's TRAIN rows only: Pearson > 0.90, MI top 30, Standardizer; the SMOTETomek arms balance before them, DEV-29 item 3):
   - **H0**: train on the real train-fold rows, no balancing (arm U's construct); test on the real test-fold rows.
   - **H1**: `smote_tomek` (imbalanced-learn defaults, `random_state` = s) on the real train-fold rows; test on the real test-fold rows (arm B's construct).
   - **L\***: `smote_tomek` (defaults, `random_state` = s) on the FULL S2 frame **before** the folds, which is exactly `paper_mode`'s S3 for seed s (same call, same seed); real rows keep their H0 fold; each synthetic row that survives Tomek gets a fold by seeded round-robin over a seeded permutation (`RandomState(s)`), per class, so folds get equal shares (difference at most one row per class); rows Tomek removed are absent; train on every resampled row outside the test fold (real + synthetic); the test fold's rows are scored in two views: **V_all** (real + synthetic of the test fold, the paper-like balanced composition) and **V_real** (the real test-fold rows that Tomek kept: the H0/H1 test rows minus the Tomek-removed ones; their number per fold is logged).
   - **Marking synthetic rows.** SMOTETomek is called as a single unit (imbalanced-learn 0.14.2) and the synthetic mask is derived, not re-implemented: SMOTE appends its synthetic rows after the n input rows, Tomek removal is an index selection, and `tomek_.sample_indices_` are the kept positions in the SMOTE output; a kept position `>= n` is synthetic, a kept position `< n` is the real row of that index. `balance.smote_tomek.smote_tomek_marked` checks at run time that every kept real row equals the input row at its source index exactly and that the output equals `smote_tomek`'s (same rows, same order); a failed check raises. The "explicit SMOTE + TomekLinks" route was therefore not taken. Real + synthetic counts must equal the earlier `paper_mode` logs for the same seed (S3 size, synthetic count, links); the run log carries them and the report compares them.
3. **Views (no extra training; one fit per arm and fold, predictions subset by row).** *Natural*: the test fold as is. *P* (prevalence-matched): from the real test-fold rows keep every row of the minority class and a uniform sample, without replacement and of the minority's size, of the majority class (`RandomState(1000 s + fold)`; a fold with equal classes is left as is), so the prevalence is exactly .5 and the same row set is used for every model and every arm. L\* in P is **V_real restricted to the P rows** (`V_real_P`; Tomek-removed rows are simply missing, so its prevalence is about .5, not exactly); V_all has no P view. The natural view of H0/H1 is the whole real test fold.
4. **Metrics per (dataset, model, arm, view):** F1, precision, recall (= TPR), specificity (= TNR), balanced accuracy = (TPR + TNR) / 2, `roc_auc`, `pr_auc` from `predict_proba[:, 1]`, all from `eval/metrics.py` (`balanced_accuracy` is added there; `evaluate` is unchanged); the confusion counts are logged so nothing needs recomputing from predictions. `paper_auc (hard-label, F1)` is not reported (it equals balanced accuracy numerically and would invite the DEV-15 confusion); `hybrid_combo`'s `roc_auc` / `pr_auc` keep the DEV-29 / F1 flag. An undefined metric is `None` and the pair it belongs to is skipped (the count of pairs is reported).
5. **Decomposition**, per (dataset, model, metric) over **units = (fold seed, fold)** pairs (15 for the eight models, 5 for `mlp`): `D_synth = m(L*, V_all) - m(L*, V_real)`; `D_leak = m(L*, V_real) - m(H1, natural)`; `D_bal = m(H1, natural) - m(H0, natural)`; `D_prev = m(H0, natural) - m(H0, P)`, for F1, balanced accuracy, `roc_auc`, `pr_auc`. Each is computed per unit (arms share the fold assignment of real rows) and summarized by mean, sample std (ddof 1, `summarize_values`) and the **number of units with a strictly positive difference** out of the defined ones. Units of one fold seed share an S2 sample and are not independent: the std is a description, not an error bar, and no p-value or threshold label is attached. The constructs are those four differences; no causal claim goes beyond them (D_leak is also confounded by L\* training on real rows the test fold shares with the pre-split frame, which is the leak under study, and by the test rows Tomek removed).
6. **Prevalence sanity check.** For H0, H1 and L\*(V_real vs V_real_P), per unit, the absolute difference between the natural and the P value of recall, specificity, balanced accuracy and `roc_auc`; the maximum over units and models is reported per dataset (no threshold). F1, precision and `pr_auc` are the prevalence-sensitive ones.
7. **Models (fixed now).** `knn`, `decision_tree`, `random_forest`, `xgboost`, `logistic_regression`, `naive_bayes`, `hybrid_combo`, `hybrid_proba_avg`, `mlp`, registry defaults, `n_jobs` = 1, fold seeds {0, 1, 2} except `mlp` (fold seed 0). Excluded, reason recorded: `svm`, `kernel_svm` (libsvm cost and the DEV-30 10^8 cap would leave many cells NOT RUN: the M5 outcomes in DEV-30, DEV-31 and DEV-32 record `svm` capped in a large share of runs and folds), `cnn`, `ann` (cost; `mlp` stands for the DL family), `gradient_boosting`, `adaboost` (redundant with `xgboost` / `random_forest` for this question). A model that raises is NOT RUN with its reason in the log, never retried or dropped silently (DEV-29 item 7).
8. **`Dst Port` ablation (CIC-IDS2017 `Destination Port`, CSE `Dst Port`).** The column is removed from the S2 feature matrix **before SMOTETomek and before any selection** (a different feature set from the start: L\*'s SMOTE neighbours and Tomek links change too); the real-row fold assignment is the same (labels only). Arms H0 and L\* (natural views V_all, V_real and H0's natural, plus P; no H1), same models and seeds, then the paired differences **with minus without** per unit for all seven metrics, per model, arm and view, with the counts of units above zero, and the MI top 10 of the no-port H0 train folds (mean MI over units, best first) next to the with-port one. **NSL-KDD and UNSW-NB15 have no port column in the model matrix** (NSL-KDD: `protocol_type`, `service`, `flag` one-hot; UNSW partition files: no `sport` / `dsport`; the runner asserts that the named column exists for the two datasets that have one and logs the S2 columns), so the ablation is not run for them. **Single-feature check (descriptive):** `decision_tree` and `xgboost` trained on the port column ALONE under H0 (no Pearson, MI or scaler), all seven metrics, natural and P, same units. No other ablation.
9. **Hybrid-variant comparison (existing `paper_mode` logs only, seeds 0-2, no new run).** Per dataset the absolute difference between the mean `paper_mode` F1 of `hybrid_combo` / `hybrid_proba_avg` and the paper's hybrid F1 (`paper_reported` `hybrid-rf-xgb` rows of `RESULTS.md`: .9890 CSE, .9991 CIC-IDS2017, .9918 NSL-KDD, .9744 UNSW-NB15), with the number of datasets where each variant is closer; and for the hybrid's precision and recall whether recall exceeds precision (the OR rule of two estimators predicts more positives, hence recall at or above precision, DEV-27), for the paper's row, for ours and for the soft-vote variant. Wording only "consistent with", never "the paper used X".
10. **Run discipline.** One run unit per (dataset, fold seed, variant) and one JSON log per unit (`results/logs/m6b_*.json`: config and hash, git state, environment, S2/S3 counts, per-fold counts incl. synthetic and Tomek-removed rows, fitted-feature reports with the MI ranking, metrics per arm / model / view with confusion counts, NOT RUN reasons, wall times). The runner (`scripts/run_m6b.py`) applies the run guard (dirty tree refused) and the disk guard; logs and Slurm output of each ada job go outside the clone. Cross-check: H0 and H1 per-fold metrics for fold seed 0 are compared with the M5 `honest-U-s0` / `honest-B-s0` logs of the same dataset (largest absolute differences reported, mismatches included; the M5 NSL-KDD runs were on the Mac, the rest on ada).
11. **Harness change.** `bench/harness.py` gains `fit_feature_steps` / `FittedFeatureSteps` (the Pearson -> MI -> scaler sequence extracted from `_fit_features_and_score`, which now calls it): same steps, same order, same arguments, so M5 behaviour and config hashes are unchanged (the M5 spy tests still pass).
**Impact on reproduction:** none on `paper_mode` / `honest_mode` (new, separate result files; the M5 logs are read, never rewritten). The M6b numbers are `measured` with the label "M6b" and sit beside, never in place of, the M5 numbers.

#### Amendment to DEV-33 (Amendment 1, session 26, written after the counts-only plumbing check and before any metric; the design above is unchanged)
**Plumbing check (`scripts/run_m6b.py --counts-only`, ada, commit e8a1f41; stage counts, resample counts and fold sizes only, no model, no metric).**
- **Item 2's equality check ("real + synthetic counts must equal the earlier `paper_mode` logs for the same seed") is exact on the same platform and off by a few rows across platforms.** CIC-IDS2017 and CSE-CIC-IDS2018 (M5c / M5d `paper_mode` ran on ada): S3 size, created synthetic rows and Tomek links equal paper-s0/1/2 in all six cases. NSL-KDD and UNSW-NB15 (M5 / M5b `paper_mode` ran on the Mac): the created synthetic count equals in all six cases, S3 size and links differ by 0-2 links (NSL-KDD seed 1: 61,368 vs 61,370, links 130 vs 129; seeds 0 and 2 equal) and by 2-4 links (UNSW seeds 0-2: S3 60,950 / 60,992 / 60,864 vs 60,954 / 61,000 / 60,872). Re-running the same plan on the Mac gives **exact equality** for NSL-KDD seed 1 (61,370, links 129) and UNSW seed 0 (60,954, links 3,729). The marking is therefore the M5 `smote_tomek` call and the difference is the platform effect DEV-30 Am. 1 already records (SMOTETomek rows differ slightly between macOS arm64 / Python 3.14 and Linux x86 / Python 3.12). The report prints the per-seed comparison (`m6b_resample_vs_m5_paper_mode.csv`) with the platform of each side; a cross-platform difference of this size is not treated as a failure and nothing is re-run to remove it.
- The same applies to the H0 / H1 cross-check of item 10: the M5 NSL-KDD arms U and B were run on the Mac, the UNSW and later ones on ada, and the M6b runs are all on ada.
- **No port-number column in NSL-KDD or UNSW-NB15 (item 8), checked on the S2 matrices (121 and 190 columns):** the only names containing "port" are `dst_host_same_src_port_rate` (NSL-KDD) and `ct_src_dport_ltm`, `ct_dst_sport_ltm`, `is_sm_ips_ports` (UNSW-NB15), all aggregate rates, counts or flags, not a port number; no ablation is defined for them. CIC-IDS2017 has 78 columns (77 without `Destination Port`) and CSE-CIC-IDS2018 80 (79 without `Dst Port`).
- NSL-KDD raw files were copied to ada (`~/apt-ids-data/nsl_kdd/`, four `.txt` files, SHA-256 equal to the Mac files and to `docs/evidence/provenance/nsl_kdd.json`), because the M5 NSL-KDD run had been on the Mac only (tactical, §2b rule 5).

**Outcome (session 26, frozen commit cc56b13, `git.dirty` false in all 18 logs, all runs on ada, 2 h 32 min elapsed, summed unit time 13,869 s; no model NOT RUN):** 4 datasets x fold seeds {0, 1, 2} x main variant (H0, H1, L\*; nine models, `mlp` at seed 0), plus the ablation variant for CIC-IDS2017 and CSE-CIC-IDS2018. Headline, no more, in the DEV-33 constructs (units = fold seed x fold, 15 per model, 5 for `mlp`): `D_prev` (F1, natural minus P) has no unit above zero for any model on any dataset (0 of 15, 0 of 5 for `mlp`), while `roc_auc` D_prev stays within 0.0015 in absolute mean for every model (largest: `naive_bayes` on unsw_nb15); `D_synth` is positive in mean for every model and dataset; `D_leak` (F1) is positive in 15 of 15 units for `random_forest` and `xgboost` on all four datasets (+0.0016 / +0.0016 NSL-KDD, +0.0053 / +0.0038 UNSW-NB15, +0.0028 / +0.0016 CIC-IDS2017, +0.0198 / +0.0149 CSE-CIC-IDS2018; `roc_auc` +0.0172 / +0.0147 on CSE); `D_bal` (F1) is between -0.0074 and +0.0006 for the two tree ensembles and far below zero for `hybrid_combo` (-0.0011 to -0.1357); removing the port column changes `random_forest` / `xgboost` H0 F1 by +0.0019 / +0.0012 (CIC-IDS2017) and +0.0032 / +0.0023 (CSE) and their `roc_auc` by less than 0.001, while `decision_tree` / `xgboost` on the port alone reach recall 0.89 / 0.89 (CIC-IDS2017) and 0.93 / 0.93 (CSE) with specificity 0.87 / 0.87 and 0.88 / 0.89; `hybrid_proba_avg` is closer than `hybrid_combo` to the paper's hybrid F1 on 3 of 4 datasets. H0 and H1 equal the M5 arms U and B to 0.000000 on UNSW-NB15, CIC-IDS2017 and CSE-CIC-IDS2018 (same platform) and to at most 0.0025 on NSL-KDD (M5 on the Mac). Tables: `sessions/2026-10-06-26-m6b-honest-mode-analyses.md` (Findings), data: `results/analysis/m6b_*.csv`, `RESULTS.md` (M6b block).

### DEV-34 · ADD · M7a: Tables 7-11 equivalents, log-derived and curve-based figures, fixed-grid curve logging (planner decision D-M7A-DESIGN; frozen before any M7a code or number)
**Paper:** Tables 7-10 (14 models x 7 metrics, one split, no variance), Table 11 (own accuracy against nine third-party papers), Figs 3-9 (class counts, balancing, MI), 11-14 and 16-24 (confusion matrices and "ROC" curves that are single-vertex polylines, DEV-15), 17 and 27 (performance charts), 25-26 (SHAP).
**Problem:** M5-M6b produced the measurements but no table or figure; the paper's own numbers sit in `RESULTS.md` as `paper_reported` lines, ours in 21 run logs. A table typed by hand would break CLAUDE.md §2 ("never claim a number we did not measure"); the run logs hold no score vectors or curve points, so no ROC / PR curve can be drawn from them.
**Ours (session 27; nothing below was fixed after seeing any M7a number):**
1. **Provenance rule.** Every number in a table or figure is produced by code from (i) `results/logs/run_*.json`, `results/logs/curves_*.json` or (ii) the `paper_reported` rows of `RESULTS.md` (parsed by `bench/report.paper_reported`, the one source of the paper's numbers; figure-number-labelled notes `AUC x (Fig. N)` are mapped to a model through the caption map in item 6). A table cell is a `TableCell` carrying its text, its numeric value, and its sources: the run ids and SHA-256 of each log file (measured) or the `RESULTS.md` line numbers (paper_reported). The builder emits `results/tables/provenance.csv` (one row per cell). `verify_provenance` recomputes the SHA-256 of every cited log and `RESULTS.md` line from disk, re-derives each measured cell from the log by an independent path (mean / sample std, ddof 1, `eval.metrics.summarize_values`) and raises `TraceabilityError` on any mismatch; the CLI calls it before writing and a unit test (and one test over the committed `results/tables/`) fails the build when a cell lacks sources, a hash differs or a value is not reproduced. A cell with no source may only be `n/a` or `NOT RUN`.
2. **Table layout.** Per dataset one table (`table_{7,8,9,10}_<dataset>`): rows in the paper's order (K-Nearest Neighbor, Decision Tree, SVM, Random Forest, XGBoost, Gradient Boosting, Kernel SVM, AdaBoost, Naive Bayes, Logistic Regression, Hybrid (RF+XGB), CNN, ANN, MLP; ours: `knn`, `decision_tree`, `svm`, `random_forest`, `xgboost`, `gradient_boosting`, `kernel_svm`, `adaboost`, `naive_bayes`, `logistic_regression`, `hybrid_combo`, `cnn`, `ann`, `mlp`), columns in the paper's order (Accuracy, Precision, Recall, F1, TNR, FPR, FNR). Four panels with that layout: (a) `paper_reported`, (b) measured `paper_mode` (mean ± sample std over seeds 0-2), (c) measured `honest_mode` arm U, (d) arm B (mean ± std over the 5 folds of seed 0). Percent in the paper, fraction in our logs: panels print percent with two decimals (paper's precision; std in the same unit) and the CSV carries the fractions. The CSV is the side-by-side form: one row per (model, metric) with `paper_reported`, `paper_mode_mean`, `paper_mode_std`, `honest_U_mean`, `honest_U_std`, `honest_B_mean`, `honest_B_std`, `k_of_n_*`, `markers`. A supplementary AUC block per dataset: paper `auc` where the paper gives one (hybrid on all four datasets, RF and KNN on CSE-CIC-IDS2018), shown as `paper_auc (hard-label, F1)`; measured `paper_auc`, `roc_auc`, `pr_auc` (`hybrid_combo`'s two score-based ones carry the F1/DEV-28 flag). The word "AUC" alone never labels a hard-label number. `hybrid_proba_avg` (not a paper row) is listed after the 14 rows as a measured-only line. Formats: Markdown, LaTeX (booktabs-style `tabular`, no external package needed beyond `booktabs`) and CSV; all three are rendered from the same cell list.
3. **Cell marks.** `NOT RUN` when no fold / seed produced metrics (`svm`, DEV-30 Am. 1); a value computed over fewer than all runs carries `(k/n)`; `n/a` where the paper gives no number or a metric is undefined for every run. Footnote markers on rows / cells: **F1** on every AUC cell of the paper (hard-label balanced accuracy, DEV-15); **F2** on the CNN / ANN / MLP rows of all four `paper_reported` panels (byte-identical across Tables 7-10 and internally impossible, DEV-06) and on the measured DL rows (our own measurement, DEV-26); **DEV-07** on the UNSW-NB15 Logistic Regression F1 cell (printed 99.66, Eq. 4 gives about 96.66) and on the UNSW-NB15 KNN F1 cell (the second Eq. 4 violation, DEV-07 / `docs/PAPER_NOTES.md` §4 amendment); **DEV-24/F5** in a "test prevalence" line under every table: the paper's (from its hybrid confusion counts in `RESULTS.md`) next to ours per panel (mean over the runs, from the logged test label counts), because the modes do not test on the same prevalence (DEV-14 amendment, M6b). The paper's hybrid row is compared with `hybrid_combo`; `hybrid_proba_avg` is the measured-only extra.
4. **Table 11.** The paper's own row ("Our proposed method", accuracy per dataset) as `paper_reported` next to our measured `hybrid_combo` accuracy per mode (and `hybrid_proba_avg` for the honest arms) per dataset. The nine third-party rows are not reproduced and no number for third-party work is copied or invented (`docs/EXPERIMENTS.md` already treats Table 11 as context; `docs/PAPER_NOTES.md` §5.2 on why it is not a controlled comparison is cited in the table note).
5. **Figure style.** matplotlib, Agg backend, PNG (dpi 200, single column 3.4 in or double column 7 in wide) and SVG (text kept as text, `svg.hashsalt` fixed so reruns are byte-identical), our own layouts only. Categorical colours are the first three slots of the validated reference palette (`#2a78d6` / `#eb6834` / `#1baf7a`: all-pairs CVD ΔE >= 9.2, normal-vision ΔE >= 24.0; the aqua slot is below 3:1 contrast on white, so the relief rule applies: every mode is also encoded by marker or hatch and named in a legend and in the caption); paper numbers are drawn in ink (near black) with diamond markers. Every figure carries the string "measured (this reproduction)", the mode(s) and the seeds / folds in a subtitle line, and a JSON sidecar (`results/figures/<name>.json`) lists the log ids and values it drew, so a figure is as traceable as a table cell. Deterministic: no random element; sort orders are stated.
6. **Figure classification** (paper figure -> class; captions from the PDF text layer, session 27; Figs 11-14 order **confirmed**: the §3.3 prose and the layout read CM-RF 11, ROC-RF 12, CM-KNN 13, ROC-KNN 14, so the open note in PROJECT_STATE is closed):

| Fig | Content in the paper | Class | Source (ours) | M7a state |
|---|---|---|---|---|
| 1, 10, 15 | pipeline, hybrid architecture, generic confusion matrix | diagram (no data) | none | not built (own drawing would add no measurement) |
| 2 | CSE network topology | none | none | not reproducible, skipped |
| 3-6 | attack-instance summary: CSE, CIC-IDS2017, NSL-KDD, UNSW-NB15 | (a) | `paper-s0` log, stages S1 / S2 `category_counts` | built (S1 and post-cleaning S2 counts per category, log scale) |
| 7 | balance before / after SMOTETomek (CSE) | (a) | `paper-s0` log, stages S2 vs S3 `label_counts` | built for all four datasets (extension, one panel each) |
| 8, 9 | MI ranking CSE, CIC-IDS2017 | (a) | `paper-s{0,1,2}` logs, `folds[0].features.mi_ranking` | built; NSL-KDD and UNSW-NB15 added (DEV-04) |
| 11, 13 | confusion matrix RF, KNN (CSE) | (a) | logged `confusion`, `paper-s0` and `honest-U` fold 0 | built |
| 16, 19, 21, 23 | confusion matrix hybrid: CSE, CIC-IDS2017, NSL-KDD, UNSW-NB15 | (a) | same, model `hybrid_combo` | built |
| 12, 14 | ROC RF, KNN (CSE) | (b) | `curves_*` logs (`paper_mode` seed 0, arm U fold 0) | built |
| 18, 20, 22, 24 | ROC hybrid: CSE, CIC-IDS2017, NSL-KDD, UNSW-NB15 | (b) | same, model `hybrid_combo` (score ROC from `predict_proba`, F1/DEV-28) plus the paper-style 3-point hard-label ROC from the confusion counts | built |
| 17 | model performance summary (CSE) | (a) | metrics in `run_cse*` logs, all models | built |
| 27 | hybrid performance chart across datasets | (a) | metrics in the 20 `run_*` logs, `hybrid_combo` | built |
| 25, 26 | SHAP importance CSE, CIC-IDS2017 (we add NSL-KDD, UNSW-NB15) | (c) | `features/` + a logged refit | **deferred to M7b**, listed only |

   Each ROC figure also carries a precision-recall panel for the same model and arms (measured only, the paper has none).
7. **Curve logging (the one new run).** `eval.metrics` gains `roc_curve_grid`, `pr_curve_grid`, `curve_grids` (no second place may call `sklearn.metrics`, CLAUDE.md §7; the `eval/roc.py` named in earlier docs is therefore a part of `eval/metrics.py`). Definitions, fixed now: **ROC**: the TPR at the fixed FPR grid `g_i = i / 199`, i = 0..199, is the largest TPR among the ROC operating points (`sklearn.metrics.roc_curve`, `drop_intermediate=False`) with FPR <= `g_i` (a realised operating point; no interpolation; non-decreasing in `g`). **PR**: the precision at the fixed recall grid `g_i = i / 199` is the largest precision among the PR operating points (`precision_recall_curve`, the final (precision 1, recall 0) point included) with recall >= `g_i` (the usual interpolated precision; non-increasing in `g`). Each curve record also holds `roc_auc` and `pr_auc` copied from the same `MetricsRow` (`evaluate` is unchanged, so the AUC in the curve record is the logged scalar; the area under the grid is not claimed to equal it and is not stored). A curve is `null` when the metric is undefined (one class), as for the scalars. The curve record is written into a separate log, `results/logs/curves_<dataset>_<mode>_<arm>_seed<s>_<hash16>.json` (the `run_*` file names and the 21 earlier logs are not touched, and the config hash is unchanged because no config field is added: `run_paper_mode` / `run_honest_mode` take two keyword arguments, `curve_points` and `max_folds`, that are not part of the hashed config). The log has the full `run_*` layout (so the report code reads it unchanged) plus `kind: "curves"`, `curve_points`, `fpr_grid_points`, `source_run_id` (the earlier `run_*` log with the same config hash), `max_folds`. Scope of the run: **15 models** x each of the four datasets x (`paper_mode` seed 0, `honest_mode` arm U seed 0 fold 0 only) = 8 logs on ada, nothing else; `svm` stays NOT RUN where the 10^8 cap hits. No step, config, seed, model setting or fold plan changes.
8. **Sanity gate (pre-registered).** Per dataset and run, the new log is compared with the earlier log of equal `config_hash` for the same seed (and fold 0): `n_train`, `n_test`, `train/test_label_counts`, `selected` and `mi_ranking`, and every scalar metric and confusion count of every model. **Same platform (ada vs ada: CIC-IDS2017, CSE-CIC-IDS2018 all runs; UNSW-NB15 honest arm U): exact equality (`==`) is required**; any difference is reported with its model and metric and is not hidden. **Reference made on the Mac (NSL-KDD `paper` and `honest-U`; UNSW-NB15 `paper`; the brief names NSL-KDD, the UNSW-NB15 `paper_mode` M5b logs were made on the Mac as well, DEV-33 Am. 1, `environment.platform` of each log): the cross-platform effect of DEV-30 Am. 1 / DEV-33 Am. 1 (a few Tomek links) is allowed; the observed maximum absolute deviation per dataset and metric is reported, with an a-priori ceiling of 0.01 absolute on any scalar metric and equal `n_train` / `n_test` up to 4 rows; a value above the ceiling is reported as a MISMATCH, not tolerated silently.** The comparison is a function in `bench/tables.py` (`compare_logs`), unit-tested on constructed logs, and its output is a CSV in `results/analysis/`.
9. **Tables and figures use the earlier `run_*` logs, not the curve logs, for every scalar** (the curve logs supply curves only), so a table never depends on the sanity gate. The `paper_mode` seed for count / confusion / MI figures is seed 0 (MI: mean over seeds 0-2); `honest_mode` panels are arm U fold 0 where one split is drawn.
**Impact on reproduction:** none on `paper_mode` / `honest_mode` (no pipeline change, hashes unchanged; the 21 logs are read, not rewritten). New artefacts are `measured` (curve logs) or derived, and `paper_reported` stays labelled as such. One doc finding recorded in the session file: the `RESULTS.md` `kernel-svm` line (Table 7) carries the note "AUC 0.9840 (Fig. 14)", which belongs to KNN (Fig. 14 = ROC of KNN); the file is append-only, so the parser maps notes by figure number rather than by the row they sit on.

#### Amendment to DEV-34 (Amendment 1, session 27, written after the code and before any curve run or table number; items 1-9 are unchanged)
- **Module names.** `compare_logs` and `summary_row` (item 8) live in `bench/curves.py` with the curve runner, not in `bench/tables.py`; `bench/emit.py` is the one orchestrator (`emit_all`: tables, figures, gate CSVs; the `bench/emit.py` name of `docs/ROADMAP.md`) and `scripts/emit_m7a.py` its single command. `scripts/run_curves.py` is the curve runner (`bench/curves_cli.py`: clean-tree guard, disk guard).
- **Gate detail fixed now.** (i) *Same platform* means both logs have an `environment.platform` starting with `Linux` (ada; kernel patch levels 5.15.0-194 and -198 both occur in the M5 logs and are not told apart): exact equality is required; a log made on macOS on either side gets the item-8 allowance. By the logs' `environment.platform` this applies to NSL-KDD `paper-s0` and `honest-U-s0` and to UNSW-NB15 `paper-s0` (all Mac); CIC-IDS2017, CSE-CIC-IDS2018 and UNSW-NB15 `honest-U-s0` are Linux on both sides. (ii) The M5 logs of NSL-KDD and UNSW-NB15 predate `mi_ranking` (DEV-31), so the MI ranking cannot be compared for those two datasets and counts as equal (the `selected` features are still compared; the CSV column `same_mi_ranking` is then not informative and the report says so). (iii) A run is `PASS` only if the config hashes are equal, no scalar differs (exact) or exceeds 0.01 (cross-platform), `n_train` / `n_test` / label counts / `selected` / model statuses agree (exact) or `n_train` / `n_test` differ by at most 4 rows and the model statuses agree (cross-platform); otherwise `MISMATCH`, written to `results/analysis/m7a_curve_sanity_gate.csv` with the worst difference and its model and metric, and listed in the report. A `MISMATCH` is not repaired by re-running until it passes.
- **Figures 8x / 9x (NSL-KDD, UNSW-NB15 MI rankings).** The M5 `paper_mode` logs of these two datasets have no `mi_ranking`; the figure reads the seed-0 `mi_ranking` of the new curve log of the same config hash (one seed, stated in the figure's seed line) and the CSE-CIC-IDS2018 / CIC-IDS2017 figures use seeds 0-2 of the M5 logs (mean, min-max). These two figures are therefore class (a) in method but depend on the curve run in source.
- **Figure 17 and Fig. 27 are dot plots (mean ± sample std per mode, paper value as a diamond, an x for NOT RUN) with a stated axis floor per panel**, not bars: a bar needs a zero baseline and the models differ in the third decimal. The axis floor is printed in each panel title and stored in the sidecar.
- **Compute.** One Slurm job per dataset on partition `u22` (account research, qos low; 2 CPUs / 8 GiB; two jobs run at a time), job script `~/m7a_run.sbatch` outside the clone (data SHA-256 check for the two big datasets, unit tests, `scripts/run_curves.py --dataset DS --data-dir ~/apt-ids-data/DS --out-dir ~/m7a_logs/DS`); logs and Slurm output outside the clone; the clone is updated by `git bundle` to the frozen commit so `git.dirty` is false. Expected wall time from the M5 logs (not a limit): CSE `paper-s0` 7,629 s and arm-U fold 0 about 600 s; CIC-IDS2017 1,085 s and about 3,000 s; UNSW-NB15 523 s (Mac) and about 1,400 s; NSL-KDD about 500 s each.
- **Not decided here, left to the data:** nothing numeric. No threshold other than the ones above exists in the M7a code.

#### Amendment to DEV-34 (Amendment 2, session 27, written after the curve runs; the runs and the frozen spec were not changed)
- **The 0.01 ceiling of the cross-platform allowance applies to the ten metrics of `eval.metrics.METRIC_NAMES`, not to the confusion counts.** The first gate code (commit ae778ca) applied it to the counts too, which reported a spurious `MISMATCH` on NSL-KDD (counts differ by up to 25 / 49 rows with the same rates). Item 8 of DEV-34 reads "0.01 absolute on any scalar metric" and counts are not metrics; the code was corrected to match the text, counts are reported in `max_count_diff` and `n_train` / `n_test` stay gated at 4 rows. Same-platform comparisons (exact) were not affected: they compare every metric and every count.
- **Outcome (curve logs on ada, commit ae778ca, `git.dirty` false in all 8, all jobs exit 0; wall 2 h 49 min CSE, 4 h 04 min CIC-IDS2017, 30 min NSL-KDD, 1 h 22 min UNSW-NB15):** the four same-platform comparisons (CSE-CIC-IDS2018 `paper-s0` and arm-U fold 0, CIC-IDS2017 `paper-s0` and fold 0, UNSW-NB15 arm-U fold 0: 5 comparisons in all) are **exactly equal**: every metric and confusion count of every model, `n_train`, `n_test`, label counts, selected features (and MI ranking where the earlier log had one). Mac-made references: NSL-KDD `paper-s0` and arm-U fold 0 PASS within the allowance (max absolute metric difference 0.0053 `mlp.fnr` and 0.0043 `cnn.precision`; counts differ by up to 49 and 25; `n_train` / `n_test` equal). **UNSW-NB15 `paper-s0` is a MISMATCH under the pre-registered ceiling: max absolute metric difference 0.0469 (`adaboost` fpr / specificity), four models (`hybrid_combo`, `adaboost`, `cnn`, `naive_bayes`) above 0.01, `n_train` / `n_test` 2 rows apart.** Cause (the DEV-30 Am. 1 / DEV-33 Am. 1 platform effect): the full-frame SMOTETomek gives S3 = 60,954 rows with 3,729 Tomek links on macOS (the M5b log) and 60,950 with 3,731 on ada (the curve log), same 14,937 synthetic rows; a different resampled frame moves the 70:30 split and every model by a little, most for `adaboost`. Nothing was re-run to make it pass. Consequence for M7a: the UNSW-NB15 `paper_mode` tables and Fig. 23 (confusion) read the M5b Mac logs; Fig. 24 (ROC / PR) reads the ada curve log, so its `paper_mode` scalars (`roc_auc`, `paper_auc`, hard-label point) differ slightly from the Table 10 panel (b) values of the same run name; its sidecar names the curve log. The UNSW-NB15 arm-U curve log (same platform, exact) has no such gap.

### DEV-35 · ADD · M7a-r: one platform for every headline result; the Mac-made NSL-KDD and UNSW-NB15 `paper_mode` runs are re-run on ada and superseded (planner decision D-ONE-PLATFORM; frozen before any re-run)
**Paper:** none (a protocol-hygiene decision of this reproduction; the paper names no platform).
**Reason.** The Mac (macOS arm64, Python 3.14) and ada (Linux x86, Python 3.12) give slightly different SMOTETomek resamples (DEV-30 Am. 1, DEV-33 Am. 1). The NSL-KDD runs (`paper-s0/1/2`, `honest-U-s0`, `honest-B-s0`; commit e63a400, `git.dirty` true) and the UNSW-NB15 `paper-s0/1/2` runs (commit ec57c31) were made on the Mac, every other headline run on ada. The two sets are not comparable and the DEV-34 sanity gate reported a `MISMATCH` for UNSW-NB15 `paper-s0` (Am. 2, max metric difference 0.0469).
**Decision.** All headline numbers come from ada (Linux x86, Python 3.12.15, the venv of the other datasets). The following **8 runs** are made again on ada with nothing else changed (same code paths, same YAML, same seeds, same `max_iter = 10^8` libsvm cap rule of DEV-30 Am. 1, no tuning, no extra arm, no extra seed, no choosing among results). The ada logs **replace** the Mac logs as the headline numbers **whatever they are**, including a different `svm` converged-fold count or a `NOT RUN`.

| # | Script | Run id | Expected config hash (must equal the Mac log's, and the file name suffix) |
|---|---|---|---|
| 1 | `scripts/run_nsl_kdd.py` (frozen M5 script, byte-identical) | `paper-s0` | `ea6b403ad010844b` |
| 2 | same | `paper-s1` | `e527cb481f0ebbff` |
| 3 | same | `paper-s2` | `a6672e1d5c3d9f32` |
| 4 | same | `honest-U-s0` (5 folds) | `3779ab0808e2283d` |
| 5 | same | `honest-B-s0` (5 folds) | `b2be961758d7c7b9` |
| 6 | `scripts/run_unsw_nb15.py` | `paper-s0` | `ff4692420161e3eb` |
| 7 | same | `paper-s1` | `73820b85da30c1fa` |
| 8 | same | `paper-s2` | `b1c9efe54a3c5721` |

Not re-run: UNSW-NB15 arms U and B (already ada, commit 01720b0), CIC-IDS2017, CSE-CIC-IDS2018, the M6b and M7a curve logs (all ada).
**Rules.** (1) The 8 Mac logs move with `git mv` to `results/logs/superseded/` in the commit that adds the new logs; they are diagnostics, never read by the table / figure builders (their globs are not recursive) and never quoted in a headline line. `RESULTS.md` is append-only: its old `measured` lines for these runs stay and are marked superseded by one appended note; every new line cites the ada log. (2) `scripts/run_nsl_kdd.py` has no run guard and no disk guard (frozen, DEV-30 Am. 1 / session 25); its ada runs are protected instead by a clean clone (`git status` checked in the job script, outputs and Slurm output outside the clone) and a `df` line in the job log. (3) The logs record `git.dirty`; a re-run whose log shows `dirty: true` or a config hash different from the table above is not used and is reported. (4) Nothing is re-run to make the sanity gate or any number come out differently. (5) The M6b analysis (ada) is unchanged; after the re-run the M6b NSL-KDD and UNSW-NB15 resample counts (S3 size, synthetic rows, Tomek links) are compared with the new `paper_mode` logs and are expected to be equal (DEV-33 Am. 1 mismatch closes); a difference is reported, not fixed. (6) The move changes the `paper_mode` and NSL-KDD honest panels of Tables 8 / 10 and Figs 16-24; the movement against the superseded logs is reported as max and mean absolute change in F1 per dataset.
**Impact:** the published headline numbers for NSL-KDD and UNSW-NB15 change by the platform effect (expected small: DEV-30 Am. 1 measured at most 0.0014 on arm B mean F1; DEV-34 Am. 2 up to 0.047 on a single model of one UNSW run). No claim about the paper changes by design; the paper_reported cells are untouched.

#### Amendment to DEV-35 (Amendment 1, session 28, written after the re-runs; the frozen list and rules were not changed)
**Outcome (all 8 runs on ada, commit 1c5ff9f, `git.dirty` false, Linux x86 / Python 3.12.15, every config hash equal to the frozen table, all exit 0, no model NOT RUN in any of them; wall time per run NSL-KDD `paper-s0/1/2` 579 / 539 / 582 s, `honest-U-s0` 3,209 s, `honest-B-s0` 3,395 s, UNSW-NB15 `paper-s0/1/2` 912 / 732 / 730 s; Slurm jobs 10991-10995, 11005, 11007, 11020).** UNSW-NB15 `svm` converged in all three `paper_mode` seeds (as on the Mac); the NSL-KDD honest arms had no non-converged fit. **F1 movement against the superseded Mac logs:** NSL-KDD per run x model (n = 75) max 0.0059 (`paper-s1` naive_bayes), mean 0.0005; per group mean x model (n = 45) max 0.0020, mean 0.0003. UNSW-NB15 per run x model (n = 45) max 0.0265 (`paper-s1` naive_bayes), mean 0.0030; per seed mean x model (n = 15) max 0.0087, mean 0.0011. **Consequences, all by regeneration from logs:** `python scripts/emit_m7a.py` exit 0, all 8 curve-gate comparisons are same-platform and exactly equal (max abs metric difference 0.0, DEV-34 Am. 2's UNSW-NB15 `MISMATCH` and the NSL-KDD tolerance cases are gone; Fig. 24 and Table 10 panel (b) now read the same platform); the M6b full-frame SMOTETomek counts (S3, synthetic rows, Tomek links) equal the new `paper_mode` logs in 12 of 12 (DEV-33 Am. 1 closed) and `m6b_crosscheck_vs_m5.csv` shows H0 / H1 vs arms U / B at 0.0 on all four datasets; `report_m6b.py` (no `--append-results`) was re-run to refresh the three M5-derived CSVs, the M6b unit logs and the other CSVs are unchanged. **Incident (recorded, not fixed here):** in every ada job the pre-run `pytest tests/unit` reported **1 failed, 691 passed**: `test_bench_tables.py::test_committed_tables_trace_to_the_committed_logs` re-derives CIC-IDS2017 honest-U `mlp` `paper_auc` as `(0.96346240976924.., 0.0131173728..)` and compares by exact float equality with the committed cell, which the Mac wrote; the last digits differ across numpy builds. It passes on the Mac (692 passed). The test was not weakened (§2b rule 3); making it platform-robust is a task for its own session.


### DEV-36 · ADD · M7b: SHAP analysis (`features/`), platform-robust table-trace check (planner decisions D-TRACE-PRECISION, D-SHAP-DESIGN; frozen before any M7b code or number)
**Paper:** §5.2 shows SHAP summaries (Figs 25-26) for CSE-CIC-IDS2018 (Fig 25) and CIC-IDS2017 (Fig 26) only, with top-3 lists; it gives no model, sample size, explainer or output space (`docs/PAPER_NOTES.md` §5.2 [GAP]). NSL-KDD and UNSW-NB15 get none (DEV-04).
**1. Table-trace check (D-TRACE-PRECISION).** `bench/tables.verify_provenance` (the build gate and `test_committed_tables_trace_to_the_committed_logs`) re-derived each measured cell's mean and std from the cited logs and compared them with the stored `value` / `std` by exact float equality. The last digits of those means differ across numpy builds (DEV-35 Am. 1: 1 failed / 691 passed on ada). Decision: the re-derived mean and std are rounded to the digits the cell prints (percent with two decimals, i.e. four decimals of the fraction; prevalence with three decimals of the fraction) and compared for equality with the stored value rounded the same way; `k`, `n`, the printed text, every log / RESULTS.md SHA-256 and every `paper_reported` check stay exact. This is the correct statement of what the test guards (a printed value traces to its logs), not a weakening: a cell whose printed digits differ from the re-derived ones still refuses the build. Reason: numpy-build last-digit differences. Tests: a case that fails exact equality and passes at printed precision, a case that fails both (`tests/unit/test_bench_tables.py`).
**2. SHAP design (D-SHAP-DESIGN).**
- *Explainer:* `shap` 0.52.0 `TreeExplainer`, library defaults (no background data, `tree_path_dependent`), class 1 (attack). Trees only: the registry models `random_forest` and `xgboost` (library defaults + seed; the models of the M5 / M7a logs). These are the two model families of the hybrid; they are **not** the depth-4 base estimators inside `hybrid_combo` / `hybrid_proba_avg` (`models/hybrid.py`, Algorithm 1), which are not logged separately and therefore cannot be gated. Explaining those is a possible extension, not part of this session.
- *Re-training and gate:* each unit's model is RE-TRAINED through the frozen pipeline pieces (`prepare_s2`, `smote_tomek`, the splitters, `fit_feature_steps`, `models.create`) with the study's own config; the config hash of the re-implemented run must equal the hash of the committed `run_*` log. A sanity gate per (dataset, mode) compares the re-trained model's ten scalar metrics and confusion counts with that log (same platform, same seed): exact equality required; the selected features, the label counts, `n_train`, `n_test` and (where the log holds one) the MI ranking must be equal. A mismatch is reported in the log, in the tables and in the session file; nothing is re-run to make it pass.
- *Units (16 = 4 datasets x 2 modes x 2 models):* `paper_mode` seed 0 (the test split) and `honest_mode` arm U, fold seed 0, fold 0 (the test fold, natural prevalence), for NSL-KDD, UNSW-NB15, CIC-IDS2017, CSE-CIC-IDS2018. Pipeline order is the harness's (per-unit code in `bench/shap_units.py` restates it with the M6b precedent of `bench/ablation.py`; the gate is what guards it).
- *Explained rows:* a fixed subsample of 2,000 test rows (all rows if fewer): `numpy.random.default_rng(0).choice(n_test, size, replace=False)`, sorted; identical for both models of a unit.
- *Output spaces:* each model in its NATIVE TreeExplainer space: `random_forest` = probability of class 1; `xgboost` = log-odds margin of class 1. The space is stated in every file, table column and figure caption. The two models' SHAP values are never added together; for the hybrid the two are shown side by side and it is stated that the average-of-probabilities hybrid's SHAP is not additive across these spaces. Additivity check per unit: `sum(SHAP) + expected_value` against the model's own native output on the explained rows; tolerance 1e-6 (random_forest, float64 probability) and 1e-4 (xgboost, float32 margin); the largest error is logged and a violation is reported, not hidden.
- *Quantities per (dataset, mode, model):* mean |SHAP| of every model feature (the <= 30 MI-selected columns), top-10 list, the port column's rank and mean |SHAP| where the model matrix has one (CIC-IDS2017 `Destination Port`, CSE-CIC-IDS2018 `Dst Port`), and the Spearman rank correlation (average ranks for ties) between mean |SHAP| and the MI score of the same unit over the model's features (descriptive only). NSL-KDD and UNSW-NB15 have no port-number column in the model matrix; their aggregate columns whose names contain "port" (`dst_host_same_src_port_rate`, `ct_src_dport_ltm`, `ct_dst_sport_ltm`) are rates / counts, not the port, and are ranked as ordinary features. Per dataset and model the top-5 / top-10 overlap between `paper_mode` and honest arm U is tabulated (descriptive).
- *Figures (32 = 16 units x {bar, swarm}):* our own layouts, M7a palette, PNG + SVG + JSON sidecar under `results/figures/`; (i) mean |SHAP| bars, top 15; (ii) a beeswarm summary, top 15. CLAUDE.md §2 forbids committing processed dataset rows, so per-row SHAP values and feature values are not committed: the swarm is drawn from per-feature histograms in the committed log (60 equal-width SHAP bins per feature; dot area = rows in the bin; colour = mean within-feature percentile of the feature value over those rows), and its caption says so. Numbering: CSE-CIC-IDS2018 units = `fig25_shap_{bar,swarm}_*` and CIC-IDS2017 units = `fig26_shap_{bar,swarm}_*` (the paper's datasets; the `paper_mode` units are the direct equivalents, the honest arm U units are the same dataset under the leakage-safe protocol); NSL-KDD = `fig25x_*` and UNSW-NB15 = `fig26x_*`, labelled "extension (DEV-04)". Names: `fig<25|26|25x|26x>_shap_<bar|swarm>_<dataset>_<paper_mode|honest_U>_<random_forest|xgboost>`. Captions carry dataset, mode, seed / fold, model, output space, n explained.
- *Tables:* `results/tables/shap_*.{csv,md,tex}` (per-unit summary, top-10, paper_mode-vs-honest agreement, all-feature mean |SHAP| CSV) plus `shap_provenance.csv`: every number carries the SHA-256 of the unit log it is computed from, and a test re-derives each cell from the committed logs.
- *Logs:* `results/logs/shap_<dataset>_<mode>_<arm>_seed0_<config hash 16>.json`, one per (dataset, mode) with both models (8 files), made on ada (Python 3.12.15) with a clean tree; a job refuses a dirty tree and a full disk.
**3. Scope guard.** SHAP is descriptive. It does not replace the `Dst Port` ablation of M6b (DEV-33), and nothing here is read causally; findings are phrased as "`Dst Port` ranks k-th by mean |SHAP| in ...". No new hypothesis, no tuning, no extra seed, no extra fold.
**Impact:** none on any existing number or table; the new files are additive. The only changed behaviour is the platform-robust check of item 1.

#### Amendment to DEV-36 (Amendment 1, session 29, written after the code and before any SHAP run; the design above is unchanged)
**Module names.** `features/shap_importance.py` (`explain_tree`, `native_output`, `additivity_error` / `additive`, `output_space`, `ADDITIVITY_TOLERANCE`, `HYBRID_NOTE`) and `features/ranking.py` (`rank_features`, `top_k`, `feature_rank`, `spearman` with average ranks, `compare_rankings`, `top_overlap`, `subsample_indices`, `value_percentiles`, `bin_column`); no plotting, no I/O. `bench/shap_units.py` (`run_shap_unit`, `build_unit_matrices`, `gate_unit`), `bench/shap_cli.py` + `scripts/run_shap.py` (the run; exit 5 on a gate failure, the log is written anyway), `bench/shap_tables.py` (tables, provenance, `verify_shap_provenance`), `bench/shap_figures.py` (32 figures), `bench.emit.emit_shap` (called by `emit_all`, so `python scripts/emit_m7a.py` regenerates the SHAP tables and figures too; with no `shap_*` log it skips them). `shap` joins `sklearn` / `imblearn` / `combo` in the mypy missing-stubs override. The `ARCHITECTURE.md` plan of `features/{correlation,mutual_info}.py` stays superseded by `preprocess/features.py` (session 19).
**Run plan.** On ada (Python 3.12.15), one Slurm job per dataset (4 jobs, both units each, `--out-dir` and Slurm output outside the clone, at most 2 running); logs `results/logs/shap_<dataset>_{paper_paper,honest_U}_seed0_<hash16>.json`. The explained-row subsample uses `seed` = the unit seed (0). Where the committed `run_*` log of a unit holds no `mi_ranking` (UNSW-NB15 honest U, DEV-31) the MI-ranking structural check is skipped and says so in the log; the MI scores used for the Spearman comparison are those of the re-fitted selector in every case.
**Tests:** 36 new (728 in all on the Mac), `make lint` clean. **Not changed:** the harness, the models, any committed log, any frozen evidence script.

#### Amendment to DEV-36 (Amendment 2, session 29, written after the runs; the frozen design was not changed)
**Outcome.** 8 unit runs on ada (Linux x86, Python 3.12.15, shap 0.52.0, numpy 2.5.3), clone at `fa40bf6`, `git.dirty` false, Slurm jobs 11487-11490, all exit 0. **Sanity gate: 8 of 8 PASS, exact** (ten metrics and four confusion counts of `random_forest` and `xgboost` equal the committed `run_*` logs; structure equal; the UNSW-NB15 honest-U log has no MI ranking, check skipped). Additivity within tolerance in 16 of 16 model units. The full unit suite on ada: 728 passed in each job, including `test_committed_tables_trace_to_the_committed_logs` (DEV-35 Am. 1 incident closed by item 1). **Outputs:** `results/logs/shap_*.json` (8, 942 KB), `results/tables/shap_{summary,top10,agreement,all_features}.{csv,md,tex}` (no md / tex for the all-feature CSV) and `shap_provenance.csv` (2,200 rows verified), 32 figures (96 files). Findings: session file 29. No decision of the design changed; the swarm remained a binned summary.

### DEV-37 · ADD · M8: write-up skeleton, documentation-only session (planner decisions D-DOCS-SCOPE, D-DOCS-WORDING, D-AUTHORSHIP; frozen before any document)
**Paper:** none departed from; this entry fixes how the project is *described*, so that no document claims more than the committed evidence shows.
**1. Scope (D-DOCS-SCOPE).** The documents (`README.md`, `REPRODUCING.md`, `docs/FINDINGS.md`, `docs/AUTHORSHIP.md`, `docs/OPEN_ITEMS.md`, `docs/report/`) live in the repository only; nothing is pushed or published, no LICENSE is created (owner's decision). No experiment, re-run or new number. Every number in a new document is either (a) inside a generated block (`<!-- GEN ... -->`) written by `scripts/build_docs.py` from a committed CSV / log, and re-derived by `scripts/check_docs.py`, or (b) a hand-typed number quoted next to a file pointer and listed in the claims registry `docs/doc_claims.csv`, which `check_docs.py` re-verifies against the cited file by code where a lookup rule exists (rows without a rule are reported as "not machine-checked", never hidden). Each claim carries an evidence tag as the repo uses them (`[VERIFIED-DATA]`, `[PAPER-ARITHMETIC]`, `[OBSERVED-ADHOC]`, `[SOURCE-READ]`, `[PDF-CHECKED]`, `[FIGURE]`, `measured`, `paper_reported`, ...; CLAUDE.md has no legend, FINDINGS.md writes one from usage) and a pointer to its source file.
**2. Wording (D-DOCS-WORDING).** About the paper: "does not reproduce", "consistent with", "under this construct". Never "the authors did X" and never "the paper is wrong", except for `[PAPER-ARITHMETIC]` facts, each stated with its check (`docs/evidence/paper_arithmetic.py`): the six hard-label "AUC" legends equal (TPR+TNR)/2 (F1); the CNN / ANN / MLP rows are byte-identical across Tables 7-10 and internally impossible (F2); Table 10 Logistic Regression F1 99.66 against 96.66 from Eq. 4, and Table 10 KNN 95.53 against 95.93. Our own results are stated as measured under the named construct (dataset, mode, seeds / folds, platform), never as a property of the paper's pipeline.
**3. Authorship (D-AUTHORSHIP).** `docs/AUTHORSHIP.md` states plainly that the code, documents and analyses were produced by Claude (Anthropic) through Claude Code sessions that executed scoped prompts written in a separate planning chat, and what the owner decided and did as the session files record it. Models are named only as far as the repo records them. The section on what the owner can claim is left for the owner to complete; it states facts and does not embellish or understate either side. No personal data (e-mail, registration details, tokenised URLs, home-directory paths) in any committed document.
**4. Checks.** `scripts/check_docs.py` (logic in `bench/docs_check.py`, unit-tested): generated blocks equal a fresh regeneration; claims-registry rows verify; relative markdown links and `\input` / `\includegraphics` paths resolve; no e-mail address or tokenised URL. Exit 0 only when all pass.
**Impact:** none on any existing number, table, figure or log; documents and tooling are additive.

#### Amendment to DEV-37 (Amendment 1, session 30, written after the documents and checks; the frozen scope and wording were not changed)
**Outcome.** Documents: `README.md`, `REPRODUCING.md`, `docs/FINDINGS.md`, `docs/AUTHORSHIP.md`, `docs/OPEN_ITEMS.md`, `docs/report/` (compiles with tectonic, exit 0, overfull-box warnings only; no TeX Live on the Mac or ada). Tooling: `bench/docs_blocks.py`, `bench/docs_check.py`, `scripts/build_docs.py`, `scripts/check_docs.py`, `make check-docs`, claims registry `docs/doc_claims.csv`, session table source `docs/authorship_sessions.csv`; 27 new unit tests. **Number rule as implemented:** outside generated blocks, fenced code, link targets, code spans naming paths or identifiers, `section N.N` and `session N` references, a number must be an integer of at most 20, a year, one half, or lie inside a registered snippet; leading-dot decimals count. No number was left untraced. **Not machine-checked:** none of the registry rows uses rule `none`; qualitative statements (for example "positive in every unit") are checked by reading the generated tables, not by code. **Found, not fixed (owner's call):** personal identifiers in files committed before M8 (`docs/OPEN_ITEMS.md` H11); the evidence-tag legend is not in CLAUDE.md (D8).

#### Amendment to DEV-37 (Amendment 2, session 32, final consistency pass; the frozen scope and wording were not changed)
**Content.** The documents were brought in line with M9: `README.md` headline 10 (evidence tag `measured`, "under this construct", three numbers registered in `docs/doc_claims.csv` against `results/analysis/m9_gap.csv`), the session 31-32 rows of `docs/AUTHORSHIP.md` (from `docs/authorship_sessions.csv`), `docs/OPEN_ITEMS.md` (M9 outcome, G12-G15, D13, H12), `REPRODUCING.md` (M9 commands, compute, Slurm note), a skeleton section `docs/report/sections/cross_day_generalization.tex` (TODO-owner, no numbers). **Tooling fix (found by reading the generated table against its own total):** `gen_figures` in `bench/docs_blocks.py` matched only `figNN_*` files, so the four `m9_fig*` PNGs counted in the total (59) but in no family row (rows summed to 55); the family pattern now also matches `mN_fig*`, with a test that the rows sum to the total. **Not changed:** any number, table, figure, log, rule of `check_docs`, or frozen script. **Naming:** the session called "M10" in its brief is not the stretch "M10" (offline robustness) of `docs/ROADMAP.md`; both names are kept and the collision is recorded (`docs/OPEN_ITEMS.md` H12).

### DEV-38 · ADD · M9: cross-day generalization and repair study on CIC-IDS2017 (pre-registered; planner decision D-M9-DESIGN; frozen before any M9 code or number)
**Paper:** one random split of one SMOTETomek-balanced, 2%-sampled pool per dataset (DEV-01, DEV-24), so every attack family in the test rows is also in the training rows, and the test traffic comes from the same days as the training traffic. The paper claims detection of unseen threats ("APT") but never tests on a family or a day absent from training (docs/PAPER_NOTES.md §6 flags real APT data as future work, not this).
**Problem:** a random split cannot say whether the hybrid, or its pipeline, carries over to attack families it has not seen. CIC-IDS2017's day structure (Monday benign, one attack family group per later day) gives a fixed, label-free way to hold families out. M9 asks that one question and tests three simple repairs, on CIC-IDS2017 only. **Limitation stated up front: one dataset, one collection week, flows from one testbed; nothing below is a statement about the other three datasets or about real APT traffic.**
**Ours (session 31; nothing below was changed after seeing any M9 number):**
1. **Data.** The full cleaned CIC-IDS2017 frame, no sampling: the eight `MachineLearningCVE` files through `cic_ids2017.load` (S0), then the stateless row filters of `preprocess.rows.clean_rows` (NaN/inf rows dropped, then exact duplicates dropped on the key feature columns + binary label, first occurrence kept in the loader's chronological file order, so a flow repeated on a later day belongs to the earlier day). 2% sampling is not used: it leaves rare families (Heartbleed, Infiltration, SQL injection) with a handful of rows. Per-family labels are the loader's `attack_category` (canonical names, DEV-21); the binary label is `label` (BENIGN = 0). **Naming:** the brief's "Dst Port" is `Destination Port` in this dataset (DEV-21, `configs/m6b_analysis.yaml` `port_column`).
2. **Day = a fixed mapping from the `source_file` stem** (`split/cross_day.py::DAY_OF_STEM`, an explicit dict, tested to have exactly the eight stems of `cic_ids2017.FILES` and no other key): `Monday-WorkingHours.pcap_ISCX` -> Monday; `Tuesday-WorkingHours.pcap_ISCX` -> Tuesday; `Wednesday-workingHours.pcap_ISCX` -> Wednesday; `Thursday-WorkingHours-Morning-WebAttacks.pcap_ISCX` and `Thursday-WorkingHours-Afternoon-Infilteration.pcap_ISCX` -> Thursday; `Friday-WorkingHours-Morning.pcap_ISCX`, `Friday-WorkingHours-Afternoon-PortScan.pcap_ISCX` and `Friday-WorkingHours-Afternoon-DDos.pcap_ISCX` -> Friday (file list: DEV-21).
3. **Splits** (deterministic; only the model seed varies, s in {0, 1, 2}):
   - **X0** (in-distribution reference): one random 70:30 split of the full cleaned frame, stratified by `attack_category`, split seed = s.
   - **X1**: train = Monday + Tuesday + Wednesday, test = Thursday + Friday. **X2**: train = Monday .. Thursday, test = Friday. Identical for every seed.
   - **Stratified partition rule** (one function, `split/cross_day.py::stratified_partition`): within each stratum (sorted by name) a seeded permutation, the first `round_half_up(fraction * n)` rows are selected (a stratum of 1 row selects none: it stays on the train / fit side). Used for the X0 test split (fraction .3, selected = test) and for the fit / validation partition below (fraction .2, selected = validation).
   - **Fit / validation partition:** within the train rows of every split ONE fixed stratified (by `attack_category`) 80:20 partition, partition seed 0 for every split and model seed (so X1 and X2 have the same partition for s = 0, 1, 2; X0's train rows differ by s). Identical for all arms. Every arm trains on the **fit** rows only. The **validation** rows are used only by R2 and R3 (threshold selection). The **test** rows are never used for fitting, selecting a feature, fitting a scaler, or choosing a threshold.
4. **Preprocessing, all fitted on the FIT rows only** (the harness' steps, `bench/crossday.py::fit_m9_features`): Pearson > 0.90 filter (`PearsonFilter`, all fit rows); mutual-information top 30 (`MutualInfoSelector`, `random_state` = s) estimated on a fixed seeded subsample of exactly **200,000** fit rows (stratified by `attack_category`, largest-remainder proportional allocation, subsample seed 0; if there are at most 200,000 fit rows all are used) because MI on the full fit set is too slow; `Standardizer` on all fit rows (post-selection columns). **No SMOTETomek anywhere in M9** (infeasible at this size and not the question; this is a deliberate departure from the paper's Fig. 1 order, recorded here).
5. **Arms** (hybrid base models = Algorithm 1's, `models.hybrid.make_hybrid_base_models`: `RandomForestClassifier(n_estimators=100, max_depth=4)`, `XGBClassifier(n_estimators=100, learning_rate=1.0, max_depth=4)`, `random_state` = s):
   - **A0** `hybrid_combo` as registered (combo `SimpleClassifierAggregator`, OR rule at its default); operating predictions = `predict`; scores for ROC / PR / TPR@FPR = combo's `predict_proba`, flagged as in DEV-28 (predict and predict_proba disagree by construction).
   - **A1** `hybrid_proba_avg` as registered (mean of the two `predict_proba`, threshold .5, predicted positive iff score >= .5).
   - **R1** = A1 with class-weighted base models: `RandomForestClassifier(class_weight="balanced_subsample")`, `XGBClassifier(scale_pos_weight = n_negative / n_positive)` counted on the fit rows; nothing else changed.
   - **R2** = A1's fitted model (same fit, same scores) with a validation-selected threshold: with k = floor(.01 * n_negative_validation) and s_(k+1) the (k+1)-th largest score among the validation negatives, the threshold is `nextafter(s_(k+1), +inf)`, i.e. the lowest threshold such that at most 1% of the validation negatives score `>=` it (predicted positive iff score >= threshold). If n_negative_validation <= k the threshold is 0.
   - **R3** = R1 + R2 (R1's fitted model with its own validation-selected threshold, same rule).
   - **D1** = A1 with `Destination Port` removed from the feature set before any selection (Pearson, MI and the scaler are re-fitted on the reduced set).
   - **References (context only):** `random_forest`, `xgboost`, `logistic_regression`, `decision_tree` at registry defaults on the A1 feature matrix, default threshold (`predict`), scores = `predict_proba[:, 1]`.
   - **Excluded:** `svm`, `kernel_svm`, `knn`, `cnn`, `ann`, `mlp`, `gradient_boosting`, `adaboost`, `naive_bayes`: cost (millions of rows) or not the question. No other arm, no tuning.
6. **Units.** A unit is (split in {X0, X1, X2}) x (seed in {0, 1, 2}): nine fitted units, one JSON log each. **Hypothesis units** = (split in {X1, X2}) x (seed): 6 per paired comparison; X0 gives 3 reference units. Units of one split share their train and test rows and differ only in model randomness (and MI noise): they are not independent; the rules below are counting rules, not significance tests, and no p-value is attached.
7. **Metrics per (arm, split, seed)**, all through `eval/metrics.py` (new there: `tpr_at_fpr`, `per_group_recall`): `roc_auc`, `pr_auc` (from scores); TPR at FPR = 1% and at FPR = .1% (threshold-free, from scores: the largest TPR among the realised ROC operating points with FPR <= the target); F1, precision, recall, realised FPR at the arm's operating threshold (.5 for A1 / D1 / R1 / the references' `predict`; the OR rule for A0; the selected threshold for R2 / R3); test prevalence; per-family recall at the operating threshold for every test attack family, with n_test, n detected, and the flag *seen* (>= 1 fit row of that family) / *unseen*. ROC curves on the fixed 200-point grid (`curve_grids`, DEV-34) for every arm.
8. **Hypotheses (closed set; nothing else is labelled SUPPORTED or NOT SUPPORTED).** Paired difference of a unit = arm value minus A1 value, same split and seed.
   - **H-gap** (descriptive, no test): A1's TPR@1%FPR on X0, X1, X2 (mean over seeds and the three values).
   - **H-port:** D1 beats A1 on TPR@1%FPR. **SUPPORTED iff** the mean paired difference over the 6 units is >= +0.02 absolute **and** the difference is strictly positive in >= 5 of 6 units. The same rule is reported alongside for PR-AUC (it does not change the H-port verdict).
   - **H-weight:** R1 beats A1 on TPR@1%FPR **and** on PR-AUC, each by the rule above; SUPPORTED iff both satisfy it.
   - **H-threshold:** R2's realised test FPR lies within [0.5%, 2%] in >= 5 of the 6 units (does a validation-day threshold transfer across days?). SUPPORTED iff so. Realised FPR and TPR are reported for every unit (and for R3 as context).
   - **H-or** (report only): A0 vs A1 on F1 at the operating point: mean paired difference and the number of units above zero, no verdict.
   - A unit with an undefined value (a metric that is `None`) counts as not positive and is listed; it cannot make a hypothesis SUPPORTED. Any outcome is reported as it is; no variant is added after seeing results; a negative result is a finished study.
9. **Run discipline.** `bench/crossday.py` (+ `crossday_cli.py`, `scripts/run_m9.py`, frozen `configs/m9_crossday.yaml`); one log per unit `results/logs/m9_<split>_seed<s>_<hash16>.json` (config + hash, git state, environment incl. `n_jobs`, counts, the selected features per feature set, every arm's metrics, thresholds, per-family recall, curves, wall times). Run guard (dirty tree refused) and disk guard as in DEV-30 / DEV-32. The config hash covers the frozen design, the split, the seed and the arm list; `n_jobs` is **not** hashed (RandomForest and XGBoost results do not depend on it; it is recorded in the log's environment block). Computation on ada (Python 3.12), logs and Slurm output outside the clone, tree clean (`git.dirty` false). A model that raises is NOT RUN with its error, never retried. A counts-only mode (`--counts-only`) loads, cleans and splits and writes no metric.
10. **Reuse of existing code.** `PearsonFilter`, `MutualInfoSelector`, `Standardizer`, `clean_rows`, `models.hybrid.*`, `models.registry.create`, `eval.metrics.evaluate` / `curve_grids`; the harness is untouched (its M5 hashes and logs do not change).
**Impact on reproduction:** none on `paper_mode` / `honest_mode` (new, separate result files). M9 numbers are `measured` with the label "M9", read only under the construct above (one dataset, no SMOTETomek, full data, day-based splits). They are not a reproduction of anything the paper reports.

#### Amendment to DEV-38 (Amendment 1, session 31, spec freeze: written after the code and the counts-only check, before any metric; the design above is unchanged)
**Naming and counts.** The brief's test count of 728 was the count before M8; the suite had 755 tests at the start of this session (DEV-37 Am. 1) and has 793 now. The brief's "raw label column" is the loader's `attack_category` (canonical class names, DEV-21; `attack_type` is the stripped raw string and maps one-to-one to it). Neither changes any rule above.
**Counts-only plumbing check** (`scripts/run_m9.py --counts-only`, ada, commit `300c26b`, `git.dirty` false, 2 min 10 s, peak RSS 5.9 GiB; `results/logs/m9_counts_check.json`; counts only, no model, no metric). Cleaning: 2,830,743 rows loaded; 2,867 NaN/inf rows dropped (equals the DEV-21 count); 307,078 exact duplicates dropped (key = 78 features + binary label, first occurrence in file order kept); **2,520,798 rows** remain, 425,741 attacks (.1689). Rows per day and family after cleaning:

| family | Monday | Tuesday | Wednesday | Thursday | Friday | total |
|---|---|---|---|---|---|---|
| Benign | 502650 | 412426 | 408522 | 396255 | 375204 | 2095057 |
| Bot |  |  |  |  | 1948 | 1948 |
| DDoS |  |  |  |  | 128014 | 128014 |
| DoS GoldenEye |  |  | 10286 |  |  | 10286 |
| DoS Hulk |  |  | 172846 |  |  | 172846 |
| DoS Slowhttptest |  |  | 5228 |  |  | 5228 |
| DoS slowloris |  |  | 5385 |  |  | 5385 |
| FTP-Patator |  | 5931 |  |  |  | 5931 |
| Heartbleed |  |  | 11 |  |  | 11 |
| Infiltration |  |  |  | 36 |  | 36 |
| PortScan |  |  |  |  | 90694 | 90694 |
| SSH-Patator |  | 3219 |  |  |  | 3219 |
| Web Attack-Brute Force |  |  |  | 1470 |  | 1470 |
| Web Attack-Sql Injection |  |  |  | 21 |  | 21 |
| Web Attack-XSS |  |  |  | 652 |  | 652 |
| **all rows** | 502650 | 421576 | 602278 | 398434 | 595860 | 2520798 |
Split sizes (identical for the three seeds; seed 0 shown):

| split (seed-independent sizes) | fit n (prevalence) | validation n | test n (prevalence) |
|---|---|---|---|
| X0 | 1411647 (0.1689) | 352912 (0.1689) | 756239 (0.1689) |
| X1 | 1221203 (0.1329) | 305301 (0.1329) | 994294 (0.2241) |
| X2 | 1539951 (0.1065) | 384987 (0.1065) | 595860 (0.3703) |
Reading, stated before any result: in X1 and X2 **every attack family of the test rows is absent from the fit rows** (X1 test: the three web attacks, Infiltration, Bot, PortScan, DDoS; X2 test: Bot, PortScan, DDoS), so the training-seen flag is false for every attack family on X1 and X2 and true on X0. The attack families of the X1 fit rows (FTP-Patator, SSH-Patator, the four DoS families, Heartbleed) do not occur in the X1 test rows, so X1 and X2 test generalisation to families with no training example at all, not to new instances of known ones. Heartbleed (11 rows) is Wednesday only; Infiltration (36) and SQL injection (21) have too few test rows for a stable per-family recall and are reported as counts next to it.
**Run list (nine units, the only runs of M9; config hash = SHA-256 of the canonical JSON of the unit configuration, `bench/crossday.py::expected_unit_hash`, listed by `scripts/run_m9.py --list-units`):**

| unit | log id | config hash (SHA-256) |
|---|---|---|
| X0 s0 | `m9_X0_seed0_538251f80f097a7a` | `538251f80f097a7a9463ba3f30858652e299e36d5f97b982d231739a97cb9715` |
| X0 s1 | `m9_X0_seed1_8e861ad8a8ced9f5` | `8e861ad8a8ced9f5df1a8f8375874949b59490c833fb829857c355903e9e441d` |
| X0 s2 | `m9_X0_seed2_fd74a7c0cc2e199d` | `fd74a7c0cc2e199d2d647fd1e965a1afe22dbb42f4ff5c4e41571fcc47164377` |
| X1 s0 | `m9_X1_seed0_26cb764220c8b956` | `26cb764220c8b956a7b3247ac57f14f4fde22a0cd06594ead3ec026fad83d7cb` |
| X1 s1 | `m9_X1_seed1_b06b35d44b340ba4` | `b06b35d44b340ba41d7ae84e4ed2dc09e5d87458088b1709c0e9503a8063c386` |
| X1 s2 | `m9_X1_seed2_d59eb1aa658eb446` | `d59eb1aa658eb4465512a6983f8adc756dad8ebb0a9e7e7b59b74fc49287dcda` |
| X2 s0 | `m9_X2_seed0_63b31e84b385b55a` | `63b31e84b385b55ae0bc2f6e157c9996852ce8c8596571f4132090ee35f10b28` |
| X2 s1 | `m9_X2_seed1_ed9f82fb6577b9ca` | `ed9f82fb6577b9ca5fa015eb9b3036861242dcec0ef0beed1f03446a57f6fed1` |
| X2 s2 | `m9_X2_seed2_0f55d5597b93501e` | `0f55d5597b93501eb1670df2c60aeb960398020276366d2e01c5af7584b52301` |

**Compute plan (tactical, §2b rule 5).** One Slurm job per unit on partition `u22` (account research, qos low), each `--mem=15G` (the partition's `MaxMemPerCPU` of 3000 MB turns that into 5 CPUs; the user limit is 10 CPUs, so two jobs run at a time), `n_jobs` = the job's `SLURM_CPUS_PER_TASK` (5), logs and Slurm output outside the clone, tree clean, data SHA-256 checked at job start against the manifest, disk guard on. `n_jobs` is recorded in each log's environment block and is not part of the config hash (DEV-38 item 9).
**Frozen:** `configs/m9_crossday.yaml`, `src/apt_ids/{split/cross_day,eval/thresholds,bench/crossday,bench/crossday_cli,bench/m9_report}.py`, `scripts/{run_m9,report_m9}.py`, `eval.metrics.{tpr_at_fpr,per_group_recall}`, `models.hybrid.make_weighted_base_models`. Any change to a hashed key after this point is a new design and is recorded as such.

#### Amendment to DEV-38 (Amendment 2, session 31, outcome; the design and its rules were not changed)
**Outcome.** All nine units ran on ada (Linux x86, Python 3.12.15), commit `0af3544`, `git.dirty` false, no NOT RUN, `n_jobs` 5, 12-15 minutes per unit job (peak RSS 5.9 GB), config hashes equal the list in Amendment 1 (the report refuses a log whose hash differs). Verdicts by the item-8 rules: **H-port NOT SUPPORTED**, **H-weight NOT SUPPORTED**, **H-threshold SUPPORTED** (R2's realised test FPR inside [0.5%, 2%] in 6 of 6 units); H-gap and H-or are descriptive. Numbers: `results/analysis/m9_*.csv`, `docs/FINDINGS.md` section (h), `RESULTS.md` M9 block.
**Tactical decisions (no effect on a hashed key).** (1) One Slurm job per unit with `--mem=14G` (the partition turns it into 5 CPUs so two jobs fit the 10-CPU user limit; a first submission with 15G gave 6 CPUs and was cancelled before it fitted anything). (2) The report code was edited after the runs only to rotate the x tick labels of figure 1 (labels overlapped) and to add the FINDINGS block generators; no log, metric or rule changed. (3) `docs/ROADMAP.md`: the old stretch "M9" is now "M12" (two milestones must not share a name); `docs/OPEN_ITEMS.md` D11 / G11 follow.
**Limits restated.** One dataset; X1 / X2 tests have no seen attack family; seeds vary model randomness only.
