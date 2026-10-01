# Architecture

How our modules fit together, and the designs we supply where the paper is silent. Every
[GAP] tagged in `docs/PAPER_NOTES.md` gets its design decision here, with rationale.

---

## Dependency direction

```
util
  ^
  |
data ---------> preprocess ---------> balance ---------> features ---------> models ---------> eval
                                                                                 ^                |
                                                                                 |                v
                                                                            (no eval import)   bench, scripts
```

Nothing depends on `bench` or `scripts`. `util` has no internal dependencies. `models` never
imports `eval` — a classifier must not know how it will be scored (this is what let the paper's
own F1 arithmetic error, DEV-07, slip through: if the metric computation had one call site
instead of being re-derived near each model, the inconsistency could not exist). Violations of
this are architectural bugs — fix the direction, don't add a back-import.

---

## `util/`

| Module | Contents |
|---|---|
| `config.py` | `DatasetConfig`, `RunConfig` dataclasses loaded from `configs/*.yaml`; `mode: Literal["paper","honest"]` lives here |
| `logging.py` | the one logging entry point — no `print` anywhere else (CLAUDE.md §7) |
| `seeding.py` | `set_seed(seed: int)` — touches `numpy`, `random`, and whichever DL backend M6 adds; paper gives no seed (`docs/PAPER_NOTES.md` §3 [GAP]), so ours is the only one that exists and must be recorded in every run log |
| `serialization.py` | canonical `config_hash()` for `RESULTS.md` run provenance |

---

## `data/`

| Module | Contents |
|---|---|
| `cic_ids2018.py` | loads the 10 CSE-CIC-IDS2018 CSVs (Table 2), `frac=0.002` chunked stratified sampling, drops `Dst IP/Src Port/Src IP/Flow ID` from `02-20-2018.csv` only (§3.2) |
| `cic_ids2017.py` | loads CIC-IDS2017. **Subsampling method is undocumented in the paper** (`docs/PAPER_NOTES.md` §3 [GAP], DEV-03) — our design: stratified sampling at a fraction chosen so our per-class counts land close to Table 4's, documented achieved-vs-paper counts in `docs/EXPERIMENTS.md` |
| `nsl_kdd.py` | loads NSL-KDD's standard `KDDTrain+`/`KDDTest+` CSVs (41 features + label; the paper's "42" is read as feature+label, `docs/PAPER_NOTES.md` §3 [GAP]) |
| `unsw_nb15.py` | loads UNSW-NB15's standard `UNSW_NB15_training-set.csv`/`UNSW_NB15_testing-set.csv` (49 columns incl. `id`/`label`/`attack_cat`) |

**Design decision (fills `docs/PAPER_NOTES.md` §3 [GAP]s on dataset schema ambiguity).** Every
loader returns the same contract: `(DataFrame, label_column: str, natural_positive_rate: float)`.
`natural_positive_rate` is computed from the loaded data itself, not assumed from the paper —
this is what `honest_mode`'s PR-AUC (DEV-14) is evaluated against.

---

## `preprocess/`

| Module | Contents |
|---|---|
| `cleaning.py` | drop `Timestamp`; drop constant columns; drop/impute NaN and infinite values; drop exact-duplicate rows (§3.2) |
| `labels.py` | `aggregate_to_binary(df, label_col) -> Series` — every non-benign class folded into one `anomalous` label (§3.2); this is also where a **multiclass** label is preserved alongside, for the M11 stretch extension (`docs/ROADMAP.md`) without re-reading raw data |
| `scaling.py` | standard scaling, applied after feature selection per Figure 1's stage order |

**Design decision.** The paper gives no threshold for "how much NaN before a column is dropped
vs. a row is dropped." Ours: a column with any constant or all-NaN values is dropped outright
(matches "deleting infinity and constant features," §3.2, unambiguous); a row with any remaining
NaN after column cleanup is dropped (not imputed) — the paper reports no imputation, and dropping
is the safer default for not inventing attack/benign signal.

---

## `balance/`

| Module | Contents |
|---|---|
| `smote_tomek.py` | `balance(X, y, mode) -> (X_bal, y_bal)`. `mode="paper"`: `SMOTETomek` fit on the full dataset before any split (reproduces Figure 1's stage order and DEV-01's leakage, faithfully, on purpose). `mode="honest"`: split happens first (`eval.cv`), and `SMOTETomek` is fit **only on the training fold**; the test fold is never touched by any resampler. |

**Design decision (DEV-01).** We do not "fix" `paper_mode` — that would make it stop being a
reproduction. `paper_mode`'s leaked numbers are reported, labelled, and sit next to
`honest_mode`'s numbers in every table (`docs/EXPERIMENTS.md`). `SMOTETomek`'s own hyperparameters
(`sampling_strategy`, SMOTE's `k_neighbors`) are not given by the paper either — we use
`imbalanced-learn`'s defaults (`sampling_strategy='auto'`, `k_neighbors=5`) and document this as a
second, lower-impact FILL alongside DEV-01.

---

## `features/`

| Module | Contents |
|---|---|
| `correlation.py` | `drop_correlated(X, threshold=0.90) -> X_reduced` — Pearson correlation, upper-triangular scan, first-encountered-column-of-a-pair dropped (design decision below) |
| `mutual_info.py` | `select_top_n(X, y, n=30) -> X_selected` — `sklearn.feature_selection.mutual_info_classif`, applied to **all four datasets** (DEV-04 extends the paper's CSE-CIC-IDS2018/CIC-IDS2017-only protocol) |
| `shap_importance.py` | `explain(trained_model, X_sample) -> shap.Explanation` — post-hoc only, called from `bench/`, never from `models/` (§Algorithms "Where SHAP fits") |

**Design decision (fills the Pearson-correlation scan-order [GAP]).** "The first feature that is
correlated with any other feature more than 90% will be removed" does not pin a scan order. We
use the standard convention: compute the absolute Pearson correlation matrix, take its
upper triangle, and for every pair exceeding the threshold, mark the column with the **higher
column index** for removal (equivalent to "keep the first occurrence, drop the later one" in
column order) — the same convention most published feature-selection tutorials this paper's
citations draw from use, and the only one fully determined by "the dataset's own column order"
without introducing an unstated secondary criterion (e.g. variance-based tie-breaking, which the
paper never mentions).

**Design decision (DEV-04 — extending feature selection to NSL-KDD/UNSW-NB15).** Same threshold
(0.90) and same top-N-by-mutual-information approach, with `N` chosen as `min(30, n_features)` for
these two smaller-feature datasets rather than inventing a different constant — the paper's own
"30" was itself just "most of the ~36–40 that remained after correlation filtering" for the two
datasets it covers, not a universal constant.

---

## `models/`

| Module | Contents |
|---|---|
| `base.py` | `Classifier` protocol: `fit(X, y)`, `predict(X)`, `predict_proba(X)`. Every model below implements it, including the DL ones — this is what lets `eval.run_classifier()` be one function (`docs/ALGORITHMS.md` "Structural duplication") |
| `baselines.py` | the 10 non-hybrid, non-DL comparison models: KNN, Decision Tree, SVM, Random Forest (alone), XGBoost (alone), Gradient Boosting, Kernel SVM, AdaBoost, Naive Bayes, Logistic Regression |
| `hybrid.py` | `HybridRFXGB` — Algorithm 1 |
| `deep.py` | `CNN`, `ANN`, `MLP` — the three deep-learning baselines (§5.1, "200 epochs," no other architecture detail given) |

**Design decision (DEV-05 — baseline hyperparameters).** None of the 10 baselines' hyperparameters
are stated (KNN's `k`, DT's `max_depth`, SVM's kernel/`C`, Kernel-SVM's kernel, Gradient
Boosting's `n_estimators`, AdaBoost's `n_estimators`, Naive Bayes' variant, Logistic Regression's
solver). We use `scikit-learn`'s own current defaults for every one of them, and record the exact
defaults in `configs/model_defaults.yaml` so a future `scikit-learn` version bump cannot silently
change our reproduction (sklearn's own defaults have changed across versions before — e.g. SVM's
`gamma`).

**Design decision (DEV-05 — DL architecture).** CNN/ANN/MLP get no layer counts, units,
activation, optimizer, or learning rate — only "200 epochs" is given. We design a small, fixed
architecture per model type (documented in `models/deep.py`'s module docstring once built) sized
to the smallest dataset's feature count, with the same architecture reused unchanged across all
four datasets — which is itself a implicit test of DEV-06's finding: if our own from-scratch
CNN/ANN/MLP produce four genuinely different sets of numbers across the four datasets (as they
must, being independently trained), that is direct evidence the paper's identical rows were not.

---

## `eval/`

| Module | Contents |
|---|---|
| `metrics.py` | `ConfusionCounts`, `evaluate(y_true, y_pred, y_score) -> MetricsRow` — Eq. 1–6 plus PR-AUC (DEV-14), the **only** place any of these is computed |
| `roc.py` | ROC curve points + AUC |
| `cv.py` | `paper_mode_split()` (70:30, DEV-02), `honest_mode_folds()` (stratified k-fold, DEV-13) |
| `run_classifier.py` | `run_classifier(clf, X_train, y_train, X_test, y_test) -> MetricsRow` — the one loop body for all 14 models × 4 datasets × 2 modes |

---

## `bench/`

| Module | Contents |
|---|---|
| `harness.py` | `run(dataset_config, mode) -> RunResult` — orchestrates `data → preprocess → balance → eval.cv → features → models → eval`, once, parametrized; called 4×2 times (4 datasets × {paper,honest}) from `scripts/` |
| `emit.py` | writes `results/tables/table_{7,8,9,10,11}_<dataset>.md`, `results/figures/*.png` (confusion matrix, ROC curve, MI/SHAP bar charts — reproducing Figures 3–27's content, not their exact styling), and appends `RESULTS.md` rows |

**Rule:** `bench/` is the only place that knows about *all* of `data/`, `preprocess/`,
`balance/`, `features/`, `models/`, and `eval/` at once. No other module imports more than one
of its siblings' outputs without going through `bench/`.

---

## Safety-relevant design boundary (CLAUDE.md §2)

There is no module in this tree that constructs or sends network traffic. `data/` reads static,
pre-labeled CSVs; nothing in `models/` or `features/` has a code path that could be pointed at a
live interface. The adversarial-robustness stretch milestone (DEV-11, `docs/ROADMAP.md` M10) is
scoped to perturbing already-loaded feature vectors in memory and re-scoring them — it never
constructs a packet, a flow, or anything that leaves the process.
