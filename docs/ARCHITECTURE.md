# Architecture

How our modules fit together, and the designs we supply where the paper is silent. Every
[GAP] tagged in `docs/PAPER_NOTES.md` gets its design decision here, with rationale.

---

## Dependency direction

`A --> B` means **B may import A** (A is upstream of B).

```
                       util
                         |
     +-----------+-------+--------+------------+
     v           v                v            v
   data      split            preprocess    (everything below)
     |           |                |
     +-----------+----------------+
                 v
              balance --> features --> models --> eval
                                         |          |
                                         |          v
                                         +------> bench, scripts
```

Read as a layering, upstream to downstream:

`util` -> { `data`, `split`, `preprocess` } -> `balance` -> `features` -> `models` -> `eval` -> `bench`/`scripts`

- `split` depends **only on `util`** (it sees row indices and labels, never a fitted object).
- `data`, `split` and `preprocess` do not import one another; `bench` composes them.
- **The rule is unchanged: nothing upstream imports `eval`**, and nothing depends on `bench` or
  `scripts`. `util` has no internal dependencies. `models` never imports `eval` — a classifier
  must not know how it will be scored (this is what let the paper's own F1 arithmetic error,
  DEV-07, slip through: if the metric computation had one call site instead of being re-derived
  near each model, the inconsistency could not exist). Violations of this are architectural bugs —
  fix the direction, don't add a back-import.
- The order in which stages run is **not** the import order. The run order differs between
  `paper_mode` and `honest_mode` (next section) and lives only in `bench/harness.py`; no module
  below `bench` knows which mode it is running in.

---

## Pipeline stages, step kinds, and the two orders of operations

### Decision D1 — splitting is upstream of everything fitted

Splitting lives in `split/splitters.py` (`paper_mode_split`, `honest_mode_folds`), which depends
only on `util`. The earlier design put splitting in `eval/cv.py`; that made `honest_mode`
(split first, then balance) require `balance` to import `eval`, i.e. an upstream module importing
a downstream one. `eval/cv.py` is removed from the design; `eval` keeps `metrics`, `roc` and
`run_classifier`. *(`split/` was built in session 20.)*

### Decision D2 — two kinds of step, one contract

| Kind | Steps | Where | Contract |
|---|---|---|---|
| **Stateless row filter** | drop exact-duplicate rows; drop rows with NaN or ±inf; drop the `Timestamp` column; binary label aggregation | `preprocess/cleaning.py`, `preprocess/labels.py` | `df -> df`. Applied **before the split in both modes**. Duplicates straddling a split are themselves leakage, and dropping rows learns nothing from labels. |
| **Fitted step** | constant-column dropper; `Protocol` one-hot encoder (Fig 8 shows `Protocol_6`/`Protocol_0`); Pearson correlation filter (learns the drop list); mutual-information selector (learns the ranking); scaler (learns mean/std); resampler; classifier | `preprocess/`, `features/`, `balance/`, `models/` | `fit(X_train, y_train)` then `transform(X)`. State is learned from the **training data only** and then applied unchanged to anything else. The resampler is the one exception in shape: it exposes `fit_resample(X, y)` and is applied to **training data only**, never to validation or test rows. |

Open implementation detail (M2/M3, not a decision): a column that is entirely NaN would make the
row-level NaN filter delete every row. Such a column carries no information in any fold and uses
no label, so it is removed structurally *before* the row filter; confirm against the real files.

### Decision D3 — `balance/` has no `mode`

`balance.smote_tomek` exposes `fit_resample` only. Whether it runs on the full data (before the
split) or on a training fold (after it) is decided by the **order of operations**, which lives in
`bench/harness.py` — the place CLAUDE.md §7 already names for the `paper`/`honest` parameter.
`balance` cannot tell which order it is in.

### Decision D5 — count stages (log per-class counts at each)

| Stage | Meaning | Compared against |
|---|---|---|
| **S0** | raw files | Table 2 (CSE-CIC-IDS2018 file rows) |
| **S1** | after stratified sampling | Tables 2–6 are at **this** level. CSE-CIC-IDS2018 must match Table 3 **exactly** (F3a). The other three datasets' S1 targets are hypotheses (DEV-03/10/16). |
| **S2** | after row cleaning (duplicates, NaN, inf) | Fig 7's pre-balancing bars (read from the figure, ≈ 26.4k benign / ≈ 4.6k attack for CSE; approximate) |
| **S3** | after SMOTETomek (`paper_mode` only) | 51,942 for CSE (Fig 7) — **tolerance, not exact**, because the cleaning outcome is unknown |
| **S4** | after the split | the hybrid confusion-matrix test sizes (15,583 / 26,716 / 17,332 / 12,781) — tolerance, not exact |

Tables 2–6 are **pre-cleaning** counts: the paper removes duplicates, NaN and infinities before
balancing (§3.2), so an S1 count and an S2 count are different numbers and must never be compared
to each other's targets. Comparing S3/S4 exactly would test the unknown cleaning outcome, not the
implementation.

### Decision D4 — the two orders of operations

**`paper_mode`** (Figure 1's order; leaks by design, DEV-01):

```
stateless row filters -> SMOTETomek on the FULL data -> split 70:30
  -> fit encoder / constant-drop / corr filter / MI selector / scaler on the TRAIN split
  -> fit model on TRAIN -> evaluate on TEST
```

The paper never says where selection and scaling are fitted. Figure 1 and the §3.2 bullet order
put them after splitting, so we fit them on the train split (DEV-17).

**`honest_mode`** (leakage-safe; DEV-01 amendment, DEV-13):

```
stateless row filters -> split (stratified k-fold, multiple seeds)
  -> PER FOLD, fit on the TRAIN fold only, in the paper's own relative order:
       encoder / constant-drop -> SMOTETomek (train fold only) -> corr filter
         -> MI selector -> scaler -> model
  -> evaluate on the untouched validation fold at its natural prior
```

*Amendment (session 22, DEV-29):* the one-hot vocabulary is learned on the full cleaned frame in both
modes (label-free; the brief places one-hot before the folds), not per fold; Pearson, MI, the scaler
and SMOTETomek are per fold, on the train fold only. There is no constant-column dropper yet.

The paper's relative order (SMOTETomek on unscaled features, before selection and scaling) is kept
**deliberately**: it makes the leakage fix (DEV-01) the *only* difference between the modes, so
any `paper_mode` vs `honest_mode` gap is attributable to it. "SMOTE after scaling" is a candidate
extension (`docs/ROADMAP.md`, stretch), not implemented.

### Decision D6 — leakage invariant tests (specification; written at M3/M4)

1. For every fitted step, the learned state is identical whether or not held-out rows are present
   (perturb the held-out rows; the state must not change).
2. In `honest_mode`, no held-out row index ever reaches the resampler.
3. After row cleaning, zero duplicate rows remain, so none can straddle a split.
4. For the same seed, `paper_mode` and `honest_mode` produce different train/test row sets.
5. `LoadedDataset.metadata_columns` is disjoint from the model's feature matrix, and dedupe keys exclude
   it (DEV-18 Amendment 2, decision 5).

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
| `cic_ids2018.py` | streams the ten CSE-CIC-IDS2018 daily CSVs from `raw_dir` in a fixed chronological order (S0 only): `iter_source_chunks(config, chunk_rows, columns=, stats=)` yields `(source_file, chunk)` and never holds a whole file; `load` is its concatenation, guarded by `DatasetConfig.max_memory_gib` (6.0 GiB; raises `LoaderError` pointing at the streaming sampler). S0 columns = those present in every file by stripped name (78 float64 features, `Timestamp` as a string metadata column); the four identifier columns of the 02-20 file are not loaded; repeated header lines are dropped and counted; `attack_category` has 15 canonical classes in Table 3's naming (DEV-22) |
| `cic_ids2017.py` | loads the eight CIC-IDS2017 day files from `raw_dir/MachineLearningCVE/` in a fixed order (S0 only): 78 float64 features under whitespace-stripped names (`Fwd Header Length` appears twice in the files, the second becomes `Fwd Header Length.1`), `attack_type` (raw Label), `attack_category` (15 canonical classes in Table 4 naming), binary `label`, `source_file`. NaN/inf kept. Table 4 = `stratified_sample(..., 0.02, within="source_file")` (DEV-03 Amendment 2, DEV-21) |
| `nsl_kdd.py` | loads NSL-KDD's standard `KDDTrain+`/`KDDTest+` CSVs (41 features + label; the paper's "42" is read as feature+label, `docs/PAPER_NOTES.md` §3 [GAP]) |
| `unsw_nb15.py` | loads UNSW-NB15 from `DatasetConfig.source` (**required**): `"partition"` = `UNSW_NB15_training-set.csv` then `UNSW_NB15_testing-set.csv` (header, 45 fields, `id` kept as metadata) or `"raw"` = `UNSW-NB15_1..4.csv` (headerless, 49 fields, names from `NUSW-NB15_features.csv`, boundary repeats dropped, identifier columns left as ordinary columns, Q7). `attack_category` is normalised to ten names (DEV-19). S0 only |

**Design decision (fills `docs/PAPER_NOTES.md` §3 [GAP]s on dataset schema ambiguity; Q6 closed, DEV-18 Amendment 2).**
Every loader returns the same contract, the frozen dataclass `data.contract.LoadedDataset(frame,
label_column, category_column, natural_positive_rate, raw_label_column=None, metadata_columns=())`,
and raises `data.contract.LoaderError` on malformed input.
- **S0 only.** `load()` returns the unsampled, unfiltered concatenation in original row order; sampling
  (S1) is never done inside a loader (`DatasetConfig.sample_frac` is ignored by loaders and applied by
  the caller, i.e. `bench`).
- **`source_file`.** Every loader adds a `source_file` column (category dtype; the file stem as on disk,
  e.g. `"KDDTrain+"`, `"KDDTest+"`), listed in `metadata_columns`.
- **Metadata is not data.** `metadata_columns` are never features, never part of a row-dedupe key, never
  seen by any model. `LoadedDataset.feature_columns()` is the **one** way to get the feature list: it
  excludes the binary label, the category, the raw attack-type column and the metadata columns.
  Row filters (dedupe etc.) compute their key from `feature_columns()` plus the binary label only
  (`preprocess/rows.py`, session 19; never the raw attack-type label).
- **Columns.** `label` is the binary target (0 = normal, 1 = any attack), `attack_type` the raw
  attack-type string, `attack_category` the coarse category used only for stratification and reporting.
  `natural_positive_rate` is computed from the loaded data itself, not assumed from the paper (DEV-14).
- **Sampling.** `data.sampling.stratified_sample(frame, by, frac, seed, *, within=None,
  rounding="half_up")`: per-class count `round(frac * n)` on exact decimals, `rounding` in
  {`half_up`, `half_even`}; with `within=col` the count is per `(group, class)` cell and the cells are
  concatenated in original row order. Counts never depend on the seed; zero-rounding cells are dropped
  and reported (one aggregated INFO message per call). For NSL-KDD, S1 = `within="source_file"` (Table 5, DEV-16
  Amendment 3). Every cell is drawn independently by `select_cell_positions(seed, group, cls, n_cell, k)`
  (SHA-256 of a canonical byte string seeds a numpy `Generator`; DEV-18 Amendment 3).
- **Streaming.** A loader that cannot hold S0 exposes a `ChunkSource` (`source(columns)` yields `(source_file,
  chunk)`, re-iterable, same rows each pass); `sample_per_file_streaming` / `sample_global_streaming` /
  `sample_streaming_seeds` read it twice (labels only, then full chunks) and return exactly the rows
  `stratified_sample` would pick on the concatenation, with memory bounded by one chunk plus the sample.
- **`DatasetConfig.source`.** Optional string (default `None`) naming which file set a loader reads when a
  dataset has several; UNSW-NB15 requires `"partition"` or `"raw"` and raises `LoaderError` otherwise
  (DEV-19). Adding the field changed every config hash (golden-hash migration 1, recorded in
  `tests/unit/test_serialization.py`; no RESULTS row carried a config hash).
- **`DatasetConfig.max_memory_gib`.** Float > 0, default 6.0: the in-memory size above which a loader's
  `load()` must refuse and point at the streaming sampler (CSE-CIC-IDS2018, DEV-22). Golden-hash migration 2.

---

## `split/`

| Module | Contents |
|---|---|
| `splitters.py` | `paper_mode_split(y, seed, test_size=0.3)` (one shuffled, unstratified 70:30 split, `n_test = ceil(0.3 n)`, DEV-24) and `honest_mode_folds(y, seed, k=5)` (stratified k-fold on the unbalanced cleaned data, one seed per call, DEV-13/DEV-25). Both take labels only and return **positional row indices** in a `SplitResult` (sizes and class counts per side) — they never touch features, never balance, and hold no fitted state. Depends only on `util` (D1). |

---

## `preprocess/`

Built in session 19 (M3). The module layout below replaces the earlier plan (`cleaning.py`, `labels.py`, `encoding.py`, `scaling.py`, and `features/correlation.py`, `features/mutual_info.py`): the row filters live in `rows.py`, every fitted step in `features.py`. `preprocess` depends on `util` only and takes column names as arguments (never a loader object).

| Module | Kind (D2) | Contents |
|---|---|---|
| `rows.py` | stateless | `drop_nonfinite` (NaN / +-inf in a numeric feature), `drop_duplicates`, `clean_rows` (both, in that order), `dedupe_key(feature_columns, label_column)`. Pure, order- and index-preserving, each returns a `FilterReport` (rows dropped per filter). **Duplicate key = `feature_columns()` + the binary label**; never `source_file`, `Timestamp`, `id`, the category or the raw attack-type label (DEV-18 Am. 2 decision 5). Applied before the split in both modes. Dropping `Timestamp` is the loaders' job (it is a metadata column, never in `feature_columns()`). Binary label aggregation is done by the loaders. |
| `features.py` | fitted | `OneHotEncoder` (Fig 8, `Protocol_6`; unseen -> all zero; absent columns skipped), `PearsonFilter(0.90)` (drops the later column of a pair above the threshold; ARCHITECTURE `features/` convention), `MutualInfoSelector(k=30)` (label-using; `k = min(k, n_features)`), `Standardizer`. Each has `fit(x, y)` / `transform(x)` and learned state as trailing-underscore attributes. Not built: `ConstantColumnDropper` (M4/M5, honest_mode order). |

**Design decision.** The paper gives no threshold for "how much NaN before a column is dropped
vs. a row is dropped." Ours: a row with any NaN or infinite value is dropped (not imputed) — the
paper reports no imputation, and dropping is the safer default for not inventing attack/benign
signal. A constant column is dropped by the fitted `ConstantColumnDropper` (matches "deleting
infinity and constant features," §3.2, unambiguous); a column that is constant in one training
fold but not another is therefore handled per fold in `honest_mode`, which is the point of
fitting it.

---

## `balance/`

| Module | Contents |
|---|---|
| `smote_tomek.py` | `smote_tomek(x, y, seed) -> (x_res, y_res, BalanceReport)` (built session 19; a function, not a class), a thin wrapper over `imblearn`'s `SMOTETomek` (defaults except `random_state`); the report holds n per class before / after SMOTE / after, the synthetic count, and the Tomek links removed (derived: SMOTE raises both classes to the majority count, `TomekLinks("all")` removes one row per class per link). **No `mode` parameter (D3).** It is called on the full data in `paper_mode` and on the training fold only in `honest_mode`; that ordering is `bench/harness.py`'s business (D4). |

**Design decision (DEV-01).** We do not "fix" `paper_mode` — that would make it stop being a
reproduction. `paper_mode`'s leaked numbers are reported, labelled, and sit next to
`honest_mode`'s numbers in every table (`docs/EXPERIMENTS.md`). `SMOTETomek`'s own hyperparameters
(`sampling_strategy`, SMOTE's `k_neighbors`) are not given by the paper either — we use
`imbalanced-learn`'s defaults (`sampling_strategy='auto'`, `k_neighbors=5`) and document this as a
second, lower-impact FILL alongside DEV-01. `[VERIFIED: tests/unit/test_library_assumptions.py, scikit-learn 1.9.1, imbalanced-learn 0.14.2]` The default `TomekLinks` inside
`SMOTETomek` has `sampling_strategy='all'` (it can remove members of either class), and the
resampled classes end exactly equal, which fits CSE-CIC-IDS2018's 25,971 each.
The number of removed pairs is `N_b - 25,971`, where `N_b` is the **post-cleaning** benign count
(S2), and is unknown until cleaning is run.

---

## `features/`

| Module | Contents |
|---|---|
| `shap_importance.py` (M7b, DEV-36) | `explain_tree(estimator, x, names, space) -> TreeExplanation`: `shap.TreeExplainer`, class 1, in the model's native output space (random forest: probability; XGBoost: log-odds); `native_output`, `additivity_error` / `additive` (tolerances per space), `output_space`. Post-hoc only, called from `bench/`, never from `models/` (§Algorithms "Where SHAP fits"); no plotting |
| `ranking.py` (M7b, DEV-36) | `rank_features`, `top_k`, `feature_rank` (absent column -> `None`), `spearman` / `compare_rankings` (average ranks), `top_overlap`, `subsample_indices` (seeded), `value_percentiles`, `bin_column`; pure numerics |

The correlation filter and the mutual-information selector planned here (`correlation.py`,
`mutual_info.py`) live in `preprocess/features.py` (session 19): they are fitted steps. `bench/` owns
the SHAP run (`shap_units.py`, `shap_cli.py`), the tables (`shap_tables.py`) and the figures
(`shap_figures.py`).

**Both selectors are fitted steps (D2).** The drop list and the MI ranking are learned from the
training data only (`fit`), then applied unchanged to held-out rows (`transform`). In
`honest_mode` that means they are re-learned per fold, so the selected feature set can differ
between folds; the per-fold selections are logged. Fitting them on the full data would leak the
held-out labels through the MI ranking, even with a leakage-free resampler.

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
| `base.py` | `Classifier` protocol: `fit(X, y)`, `predict(X)`, `predict_proba(X)` (labels in {0,1}, `(n, 2)` probabilities). `InputGuard` rejects non-numeric columns, columns the caller lists as forbidden (metadata/label), non-finite values, labels other than 0/1 and a `predict` frame whose columns differ from `fit`. `EstimatorClassifier` adapts a scikit-learn-style estimator. Every model below implements it, including the DL ones — this is what lets `eval.run_classifier()` be one function (`docs/ALGORITHMS.md` "Structural duplication") |
| `registry.py` | `REGISTRY` (name -> `ModelSpec`), `PAPER_MODEL_NAMES` (the 14), `create(name, ModelConfig, seed)`; the ten baselines are defined here with library defaults (`svm` = linear kernel, `kernel_svm` = rbf, `naive_bayes` = Gaussian). `ModelConfig` carries `n_jobs`, `forbidden_columns` and the `DeepConfig` |
| `hybrid.py` | `HybridCombo` (`hybrid_combo`, paper-faithful: combo `SimpleClassifierAggregator`, OR rule) and `HybridProbaAvg` (`hybrid_proba_avg`, honest variant) — Algorithm 1, DEV-27/28 |
| `deep.py`, `deep_config.py` | `DeepClassifier` (`cnn`, `ann`, `mlp`; PyTorch, CPU, `dl` extra) and the torch-free `DeepConfig` / `DEEP_DEFAULTS` (DEV-26) |

`models/` imports no `preprocess`, `eval` or `bench` code: models see finished numeric matrices only.

**Design decision (DEV-05 — baseline hyperparameters).** None of the 10 baselines' hyperparameters
are stated (KNN's `k`, DT's `max_depth`, SVM's kernel/`C`, Kernel-SVM's kernel, Gradient
Boosting's `n_estimators`, AdaBoost's `n_estimators`, Naive Bayes' variant, Logistic Regression's
solver). We use `scikit-learn`'s own current defaults for every one of them, and record the exact
defaults in `configs/model_defaults.yaml` so a future `scikit-learn` version bump cannot silently
change our reproduction (sklearn's own defaults have changed across versions before — e.g. SVM's
`gamma`).

**Design decision (DEV-05 — DL architecture).** CNN/ANN/MLP get no layer counts, units,
activation, optimizer, or learning rate — only "200 epochs" is given. We design a small, fixed
architecture per model type (documented in `models/deep_config.py`, DEV-26) with the same architecture reused unchanged across all
four datasets — which is itself a implicit test of DEV-06's finding: if our own from-scratch
CNN/ANN/MLP produce four genuinely different sets of numbers across the four datasets (as they
must, being independently trained), that is direct evidence the paper's identical rows were not.

---

## `eval/`

| Module | Contents |
|---|---|
| `metrics.py` | `ConfusionCounts`, `evaluate(y_true, y_pred, y_score) -> MetricsRow` — Eq. 1–6, `paper_auc` (hard-label, F1), `roc_auc`, PR-AUC (DEV-14, DEV-29), the **only** place any of these is computed; undefined ratios are `None`; `summarize` gives mean / sample std over seeds or folds (built session 22) |
| `roc.py` | ROC curve points + AUC |
| `run_classifier.py` | `run_classifier(clf, x_train, y_train, x_test, y_test, notes) -> ClassifierRun` (metrics + fit/predict seconds) — the one loop body for all models × datasets × modes; never branches on the model name (built session 22). `roc.py` (curve points) is not built yet |

`eval` does no splitting (D1) and nothing upstream of it imports it.

---

## `bench/`

| Module | Contents |
|---|---|
| `harness.py` | `run(dataset_config, mode) -> RunResult` — owns the order of operations (D4): in `paper_mode` it runs the stateless filters, `balance`, `split`, then fits every fitted step on the train split; in `honest_mode` it runs the stateless filters, `split`, then per fold fits the encoder, `balance`, the selectors, the scaler and the model on the train fold only. One parametrized function, called 4×2 times (4 datasets × {paper,honest}) from `scripts/`; logs per-class counts at stages S0–S4 (D5) |
| `study.py`, `runlog.py`, `report.py` (built session 22, DEV-29) | `study.py` loads a frozen study YAML (`configs/nsl_kdd_m5.yaml`) and runs the named runs (`paper-sN`, `honest-U-sN`, `honest-B-sN`) through the harness; `runlog.py` writes one JSON per run to `results/logs/` (config hash, seed, `environment_info()`, git commit, timings, stage counts, per-model metrics, summary); `report.py` turns logs into `RESULTS.md` lines and the gap table (no metric is recomputed). *Session 23 (DEV-30):* `loaders.py` (dataset name -> loader), `guard.py` (`require_clean_tree`: a model run refuses a dirty git tree) and `cli.py` (the generalized runner behind `scripts/run_<dataset>.py`) were added; the study YAML gained `sampling`, `keep_source_files`, `keep_categories` (omitted from the config hash when unset), and `preprocess/rows.restrict_rows` implements the restriction. `scripts/report_study.py` refuses logs whose `git.dirty` is not false. The harness itself is `run_paper_mode(ds, cfg, seed)` / `run_honest_mode(ds, cfg, seed, arm)`, which take an already loaded `LoadedDataset` |
| `emit.py` | writes `results/tables/table_{7,8,9,10,11}_<dataset>.md`, `results/figures/*.png` (confusion matrix, ROC curve, MI/SHAP bar charts — reproducing Figures 3–27's content, not their exact styling), and appends `RESULTS.md` rows |

**Rule:** `bench/` is the only place that knows about *all* of `data/`, `split/`, `preprocess/`,
`balance/`, `features/`, `models/`, and `eval/` at once. No other module imports more than one
of its siblings' outputs without going through `bench/`.

---

## Safety-relevant design boundary (CLAUDE.md §2)

There is no module in this tree that constructs or sends network traffic. `data/` reads static,
pre-labeled CSVs; nothing in `models/` or `features/` has a code path that could be pointed at a
live interface. The adversarial-robustness stretch milestone (DEV-11, `docs/ROADMAP.md` M10) is
scoped to perturbing already-loaded feature vectors in memory and re-scoring them — it never
constructs a packet, a flow, or anything that leaves the process.
