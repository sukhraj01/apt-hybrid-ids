# Notation

Every symbol, equation term, and Algorithm 1 identifier in the paper, mapped to a code
identifier. The paper is light on formal notation (no Table-of-Symbols figure like a crypto
paper) — most "symbols" here are confusion-matrix terms, metric names, and Algorithm 1's
pseudocode identifiers.

**Rule:** if you introduce a new protocol/pipeline-stage identifier, add it here before using it
in code.

## Confusion matrix (§4, Figure 15)

| Symbol | Meaning | Code |
|---|---|---|
| `TP` | true positive — APT attack correctly alerted | `eval.metrics.ConfusionCounts.tp` |
| `TN` | true negative — no attack, no alert | `eval.metrics.ConfusionCounts.tn` |
| `FP` | false positive — alert raised, no attack | `eval.metrics.ConfusionCounts.fp` |
| `FN` | false negative — attack occurred, no alert | `eval.metrics.ConfusionCounts.fn` |

## Metrics — Equations 1–6 (§4)

| Symbol | Equation | Meaning | Code |
|---|---|---|---|
| `Accuracy` | Eq. 1: `(TN+TP)/(TN+FN+FP+TP)` | overall correctness | `eval.metrics.accuracy()` |
| `Precision` / `PPV` | Eq. 2: `TP/(TP+FP)` | positive predictive value | `eval.metrics.precision()` |
| `Recall` / `Sensitivity` / `TPR` | Eq. 3: `TP/(TP+FN)` | true positive rate | `eval.metrics.recall()` |
| `F1-score` | Eq. 4: `2·Recall·Precision/(Recall+Precision)` | harmonic mean of P, R | `eval.metrics.f1()` |
| `TNR` | Eq. 5: `1 − FPR` | true negative rate / specificity | `eval.metrics.tnr()` |
| `FPR` | derived: `FP/(FP+TN)` | false positive rate | `eval.metrics.fpr()` |
| `FNR` | derived: `FN/(FN+TP)`, also `1 − TPR` via Eq. 6 | false negative rate | `eval.metrics.fnr()` |
| `AUC` / `ROC` | area under the ROC curve | threshold-free ranking quality | `eval.roc.auc_score()` |

**Rule for `eval.metrics`:** every one of the above is computed from one shared
`ConfusionCounts`/`y_true, y_score` pair, via this module only. Two call sites computing F1
differently is how the paper produced DEV-07's own arithmetic error (`docs/PAPER_NOTES.md` §5) —
do not repeat it here.

**Honest-mode addition (not in the paper, DEV-14):**

| Symbol | Meaning | Code |
|---|---|---|
| `PR-AUC` | area under the precision-recall curve, evaluated at the dataset's *natural* class prior, not the SMOTETomek-balanced prior | `eval.metrics.pr_auc()` |

## Algorithm 1 pseudocode identifiers (page 14)

| Paper identifier | Meaning | Code |
|---|---|---|
| `Hyb_model` | the hybrid aggregator instance | `models.hybrid.HybridRFXGB` |
| `RF_XGBoost()` | constructor label in the pseudocode comment | `models.hybrid.HybridRFXGB.__init__` |
| `classifiers = [RandomForestClassifier(), XGBClassifier()]` | the two base learners | `models.hybrid.HybridRFXGB.base_estimators` |
| `SimpleClassifierAggregator(classifiers, method='average')` | `combo` package's aggregator. `predict()` averages hard labels and thresholds at 0.5 (= OR for two estimators) `[SOURCE-READ combo 0.1.3]`; `predict_proba()` averages probabilities — DEV-09 amendment (supersedes the earlier soft-vote reading in `docs/PAPER_NOTES.md` §3.3) | `models.hybrid.HybridRFXGB.predict()` = combo hard-label mean ≥ 0.5 in `paper_mode`; `.predict_proba()` (soft average) is the variant and feeds `honest_mode`'s score-based metrics |
| `100 ← Number of Trees` | `n_estimators` for both base learners | `models.hybrid.HYBRID_N_ESTIMATORS = 100` |
| `1.0 ← Learning rate` | `learning_rate`, meaningful for `XGBClassifier` only | `models.hybrid.HYBRID_XGB_LEARNING_RATE = 1.0` |
| `4 ← Max depth` | `max_depth` for both base learners | `models.hybrid.HYBRID_MAX_DEPTH = 4` |
| `splitdata(traindata, testdata)` | train/test split — **ratio contradicted between prose (70:30) and this pseudocode (80:20)**, see DEV-02 | `split.splitters.paper_mode_split()`, default `train_frac=0.70` |
| `BaggingBoosting(traindata)` | not a distinct procedure — reads as shorthand for "fit RF (bagging) and XGBoost (boosting) on traindata" (`docs/PAPER_NOTES.md` §3.3) | no separate code identifier; `HybridRFXGB.fit()` does both |
| `Hyb_model.fit(traindata)` | train the hybrid model | `HybridRFXGB.fit(X_train, y_train)` |
| `test_predicted ← Hyb_model.predict(testdata)` | inference | `HybridRFXGB.predict(X_test)` |
| `Score(test_predicted)` | accuracy | `eval.metrics.accuracy()` |
| `confusion_matrix(test_predicted)` | confusion matrix | `eval.metrics.confusion_counts()` |
| `precision/Recall/F1_score/Support(..., average='binary')` | binary-averaged metrics | `eval.metrics.precision/recall/f1()` — binary by construction, since the paper's label is always the single aggregated "anomalous" class (`docs/PAPER_NOTES.md` §3.2) |

## Pipeline-stage identifiers (Figure 1 — not formally named in the paper, ours)

| Stage (Figure 1 box) | Code module |
|---|---|
| "CSE-CIC-IDS2018, CIC-IDS2017, NSL-KDD, and UNSW-NB15" → "Different CSV files" | `data.{cic_ids2018,cic_ids2017,nsl_kdd,unsw_nb15}` |
| "Data Preprocessing" | `preprocess.cleaning`, `preprocess.labels` |
| "Data Sampling Using SMOTETomek" | `balance.smote_tomek` |
| "Data Splitting (Train and Test)" | `split.splitters` |
| "Feature Extraction and Data Standardization" | `features.correlation`, `features.mutual_info`, `preprocess.scaling` |
| "Build Classifier" (RF/KNN/DT/XGB/GB/Kernel SVM/AdaBoost/SVM/NB/LR/CNN/ANN/MLP/Hybrid) | `models.baselines`, `models.hybrid`, `models.deep` |
| "Evaluation" | `eval.metrics`, `eval.roc` |
| "Best Predictive Model" → Normal/APT Traffic | `bench.harness` (orchestrates, selects, reports) |

## Hyperparameters named in text but not tied to a formal symbol

| Value | Meaning | Where stated | Code |
|---|---|---|---|
| `frac=0.002` | per-CSV stratified sampling fraction, CSE-CIC-IDS2018 only | §3.2 | `configs/cic_ids2018.yaml: sampling.frac` |
| `90%` | Pearson correlation drop threshold | §3.2 | `features.correlation.CORR_THRESHOLD = 0.90` |
| `30` | top-N mutual-information features kept, CSE-CIC-IDS2018 (of 40) and CIC-IDS2017 (of 36) | §3.2, Figures 8–9 | `features.mutual_info.TOP_N = 30` |
| `200` | training epochs, CNN/ANN/MLP | §5.1 | `models.deep.EPOCHS = 200` |

## Known notation conflicts / ambiguities

- **`FPR` and `FNR` are never given their own numbered equation** (only `TNR = 1−FPR` and
  `TPR = 1−FNR`, Eqs. 5–6) even though both appear as named table columns in every results table.
  We define them directly (`FPR = FP/(FP+TN)`, `FNR = FN/(FN+TP)`) rather than only derive them
  from TNR/TPR, since Tables 7–10 report FPR/FNR as primary columns, not TNR/TPR-derived
  afterthoughts.
- **"42 features" (NSL-KDD) and "49 features" (UNSW-NB15)** are ambiguous about whether the
  class-label column is included in the count — see `docs/PAPER_NOTES.md` §3 [GAP]. We state our
  own exact column count once a loader is built, rather than assume the paper's number maps
  cleanly onto any one standard release.
- **"Destination Port" vs. "Dst Port"** — the paper uses the CIC FlowMeter's abbreviated column
  name (`Dst Port`) in §3.2/Figure 8 for CSE-CIC-IDS2018 and the unabbreviated form
  (`Destination Port`) in Figure 9/§5.2 for CIC-IDS2017. Same concept, different literal column
  name per dataset's own CSV header — not a paper error, just worth noting so code doesn't assume
  one canonical spelling across datasets.
