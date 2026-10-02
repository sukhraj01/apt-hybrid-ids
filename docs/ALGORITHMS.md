# Algorithms → Code Mapping

The paper contains exactly one formally numbered algorithm (Algorithm 1, page 14 — the hybrid
ensemble). Everything else the model depends on is described only as prose + Figure 1's pipeline
diagram. We treat Figure 1's seven stages as an implicit algorithm with the same rigor, because
the hybrid model cannot be evaluated without them.

Every module that implements a paper step carries a docstring reference. Keep this file in sync.

---

## Algorithm 1 — Hybrid Ensemble Machine Learning (page 14)

**Output:** trained `Hyb_model`, predictions, and Eq. 1–6 metrics on the test split.
**Module:** `models/hybrid.py`

| Lines | Step | Implementation |
|---|---|---|
| 1–2 | Initialize `classifiers = [RandomForestClassifier(), XGBClassifier()]` | `models.hybrid.make_hybrid_base_models()` constructs both base estimators with the hyperparameters below |
| — | `Hyb_model = SimpleClassifierAggregator(classifiers, method='average')` | `HybridCombo` (`hybrid_combo`) wraps the real combo 0.1.3 `SimpleClassifierAggregator`. **`paper_mode` = combo's `predict()` behaviour:** hard-label mean of the two estimators thresholded at 0.5, i.e. an OR for two estimators `[SOURCE-READ combo 0.1.3]`, pinned by test (DEV-09 amendment, DEV-27/28). Soft voting is the separate registry entry `hybrid_proba_avg` (`HybridProbaAvg`), not a flag |
| — | `100 ← Number of Trees`, `1.0 ← Learning rate`, `4 ← Max depth` | `HYBRID_N_ESTIMATORS=100`, `HYBRID_XGB_LEARNING_RATE=1.0`, `HYBRID_MAX_DEPTH=4` module constants |
| Input | `(traindata, testdata) ← splitdata(80:20)` | **contradicts prose's 70:30; we use 70:30** — `docs/DEVIATIONS.md` DEV-02 |
| Input | `split ← BaggingBoosting(traindata)` | not a distinct call — `HybridCombo.fit()` fits both base learners on the same `traindata`, no further splitting |
| Input | `Hyb_model.fit(traindata)` | `HybridCombo.fit(X_train, y_train)` |
| Output | `test_predicted ← Hyb_model.predict(testdata)` | `HybridCombo.predict(X_test)` for hard labels (the paper's "AUC" is computed from these, DEV-15); `.predict_proba(X_test)` for the score-based ROC-AUC/PR-AUC reported in `honest_mode` only |
| Output | `Score`, `confusion_matrix`, `precision`, `Recall`, `F1_score`, `Support` (`average='binary'`) | `eval.metrics.evaluate(y_test, y_pred, y_score) -> MetricsRow` — single call site, see `docs/NOTATION.md` |

**Structural note.** Algorithm 1 is the only one of the "14 models" in Tables 7–10 that gets a
numbered algorithm. The other 13 (KNN, DT, SVM, RF alone, XGBoost alone, Gradient Boosting,
Kernel SVM, AdaBoost, Naive Bayes, Logistic Regression, CNN, ANN, MLP) are described only by name
in §3.3/§5 with no pseudocode and, for most, no hyperparameters (`docs/PAPER_NOTES.md` §3.3
[GAP], DEV-05). We still give every one of them the exact same fit/predict/evaluate contract as
`HybridCombo`, via `models/base.py`'s `Classifier` protocol, so `eval.run_classifier()` is the
one and only loop that produces every row of Tables 7–10 — see "Structural duplication" below.

---

## The implicit pipeline — Figure 1 (page 6)

**Output:** `(X_train, y_train, X_test, y_test)` per dataset, ready for Algorithm 1 and the 13
baselines. **Module:** `bench/harness.py` orchestrates; each stage below is its own module so no
stage is duplicated per-dataset.

| Figure 1 stage | Paper detail | Implementation |
|---|---|---|
| 1. Load raw CSVs | Table 2 (CSE-CIC-IDS2018, 10 files); CIC-IDS2017 (no file list given, DEV-03); NSL-KDD; UNSW-NB15 | `data.cic_ids2018.load()`, `data.cic_ids2017.load()`, `data.nsl_kdd.load()`, `data.unsw_nb15.load()` — one loader per dataset, same return contract (`pandas.DataFrame`, label column name) |
| 2. Stratified sampling | `frac=0.002` per CSV, CSE-CIC-IDS2018 only (§3.2) | `data.cic_ids2018.load(frac=0.002)`, chunked read (CLAUDE.md §4b memory discipline) |
| 3. Concatenate + drop extra columns | drop `Dst IP, Src Port, Src IP, Flow ID` from `02-20-2018.csv` only (§3.2) | `data.cic_ids2018._drop_extra_columns()` |
| 4. Preprocessing / cleaning | drop `Timestamp`; remove NaN/inf/constant/duplicate; **one-hot (dummy variables) for `Protocol`; binary 0/1 target** (normal=0, anomaly=1); aggregate all attack classes into one `anomalous` class (§3.2). `[PDF-CHECKED]` Fig 8 (p11) names `Protocol_6` and `Protocol_0`. Fig 8 lists **40** features and the 40 **includes** those two dummies; Fig 9 (CIC-IDS2017, 36 features) has no `Protocol` dummy | `preprocess.cleaning.clean()`, `preprocess.labels.aggregate_to_binary()` |
| 5. SMOTETomek balancing | `imbalanced-learn`'s `SMOTETomek`, applied **before** the split in `paper_mode`, **after** the split (train fold only) in `honest_mode` | `balance.smote_tomek.SMOTETomekBalancer.fit_resample(X, y)` — no `mode` parameter; the paper/honest order lives in `bench.harness` (ARCHITECTURE D3/D4), one pipeline, not two (CLAUDE.md §7) |
| 6. Train/test split | 70:30 (`paper_mode`, DEV-02); stratified k-fold (`honest_mode`, DEV-13) | `split.splitters.paper_mode_split()`, `split.splitters.honest_mode_folds()` |
| 7. Feature extraction + standardization | Pearson correlation >90% drop, then mutual-information top-30 (CSE-CIC-IDS2018, CIC-IDS2017 only per paper; extended to all four per DEV-04); standard scaling | `features.correlation.drop_correlated()`, `features.mutual_info.select_top_n()`, `preprocess.scaling.standardize()` |
| 8. Build classifiers | 10 sklearn baselines + hybrid + 3 DL baselines | `models.registry.REGISTRY` (`create(name, config, seed)`; DEV-26, DEV-27) |
| 9. Evaluation | Eq. 1–6, confusion matrix, ROC/AUC; SHAP post-hoc (§5.2) | `eval.metrics.evaluate()`, `eval.roc.roc_curve_and_auc()`, `features.shap_importance.explain()` |

**Structural duplication — factor once.** Stages 1–9 above are run **four times**, once per
dataset, with only stage-specific parameters differing (sampling fraction, column drop list,
feature count, class prior). The paper's own description reads as four separate narratives
(§5.1's four bullet points) but the procedure is identical. `bench/harness.py` takes a
`DatasetConfig` (one per dataset, in `configs/`) and runs the *same* function; there must never be
four copy-pasted `run_cse_cic_ids2018()`-style functions. This mirrors the duplication the paper
itself has across Tables 7–10 and Figures 11–24 (same 14-model, same 7-metric, same
confusion-matrix-plus-ROC presentation, repeated four times) — the repetition is in the paper's
*reporting*, not in anything that should be in our *code*.

**Second duplication — the 14-model evaluation loop.** Within one dataset, Tables 7–10 each run
the same fit → predict → score → record sequence for 14 different classifier objects. This is
`eval.run_classifier(clf, X_train, y_train, X_test, y_test) -> MetricsRow`, called once per
classifier name in `models.registry.PAPER_MODEL_NAMES` (`create(name, ...)`). No
classifier-specific branch belongs in the evaluation loop; anything classifier-specific
(hyperparameters, DEV-05's filled-in defaults) lives in `models/`, not `eval/`.

---

## Where SHAP fits (§5.2, not inside Algorithm 1)

SHAP-based feature importance is explicitly **post-hoc** — computed on the already-trained
model, not part of the training pipeline proper. `features.shap_importance.explain(trained_model,
X_sample)` takes any fitted `Classifier`-protocol model (not just the hybrid) and is called once
per dataset after stage 8/9 above, never inside `models/`.

---

## Summary — one module, not fourteen

| Avoid | Use instead |
|---|---|
| `run_cse_cic_ids2018_pipeline()`, `run_cic_ids2017_pipeline()`, ... × 4 | `bench.harness.run(dataset_config: DatasetConfig, mode: Literal["paper","honest"])` |
| `evaluate_knn()`, `evaluate_random_forest()`, ... × 14 | `eval.run_classifier(clf, ...)` called in a loop over `models.ALL` |
| per-dataset SMOTE-before-split vs. SMOTE-after-split as separate files | `bench.harness.run(..., mode)` fixes the order; `balance.smote_tomek` only resamples what it is handed |
