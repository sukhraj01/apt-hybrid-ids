# Session 2026-10-03-22 — M5: eval.metrics + bench/harness.py + run-log writer + first end-to-end run on NSL-KDD

**Milestone:** M5 of ROADMAP (`eval/`, `bench/`) · **Files read at start:** CLAUDE.md, PROJECT_STATE.md, docs/ROADMAP.md (M5/M6), docs/ARCHITECTURE.md (D1-D6, `eval/`, `bench/`), docs/PAPER_NOTES.md (§4 Eq. 1-6, §5, F5), RESULTS.md (NSL-KDD block), DEV-13/14/15/16/17/23/24/25/26/27/28, `src/apt_ids/{data,preprocess,balance,split,models,util}` · **Duration:** _

---

## Start-of-session state (CLAUDE.md §2b rule 4)

`git status`: "On branch main, nothing to commit, working tree clean". `ls -la .git | grep -i lock`: no output (no lock files). Baseline: 468 tests pass (`pytest -o addopts="" -q`). Mac free disk 5.3 GiB at start (`df -h .`). Nothing out of place.

## Brief

**Task:** Build `eval/metrics.py`, `bench/harness.py` (both run orders) and the run-log writer, pre-register the pipeline, then run all 15 registered models in `paper_mode` and `honest_mode` on NSL-KDD and record the results.

**Exit condition:** DEV-29 committed before code; `eval/metrics.py`, `eval/run_classifier.py`, `bench/harness.py`, `bench/runlog.py`, `util/environment.py`, `scripts/run_nsl_kdd.py` + their tests pass (`make lint`, `make test` clean, all 468 earlier tests still pass); commit B freezes the spec with a clean tree before any real-data number; commit C holds logs, RESULTS.md lines, the gap summary, ROADMAP ticks, PROJECT_STATE.md (<= 200 lines) with the next task; tree clean.

**Out of scope:** the other three datasets, SHAP / `features/`, figures and `emit.py`, `eval/roc.py` curve points, tuning, extra arms or seeds, a constant-column dropper, editing frozen evidence scripts, `data_cic_ids2017.py --write-sidecar`, committing data or model artifacts.

## Prompts (verbatim)

```
1.
SESSION: M5 — eval.metrics + bench/harness.py (paper_mode and honest_mode run orders) + run-log writer + FIRST END-TO-END RUN on NSL-KDD

Read first, in order: CLAUDE.md (§2, §2b rules 1-6, §7), PROJECT_STATE.md, docs/ROADMAP.md, docs/ARCHITECTURE.md, docs/PAPER_NOTES.md (F1 hard-label AUC, F2, F5, the NSL-KDD results table values), docs/evidence/paper_arithmetic.py (where the paper's NSL-KDD numbers live), DEV-16/18/23/24/25/26/27/28, the M3/M4a/M4b session files, src/apt_ids/{data,preprocess,balance,split,models}. Log this prompt verbatim in a new sessions/ file per repo convention.

DECISION RIGHTS: §2b rule 5 applies. Solve tactical problems yourself, including compute placement: if a model is too slow on the Mac (8 GiB RAM, about 4 GiB free disk), run that part on ada via keyless SSH (ada-gw1.iiit.ac.in) after syncing code by git-tracked files and the needed data with hashes verified; log it. Never drop a model silently: any model not completed is reported as NOT RUN with the reason. Stop only for rule-5 stop conditions. NAMING RULE: if an identifier named here does not exist in the repo, find its definition by description in the session files; only if it truly does not exist, stop for that single item and say exactly what is missing. Never invent a definition in a pre-registration or DEV entry.

PART A — planner decisions (docs only; DEV entry first, before code)
1. Metrics. eval/metrics.py is the ONLY place metrics are computed. Per run it returns: accuracy, precision, recall (TPR), specificity (TNR), F1, FPR, FNR, confusion matrix, paper_auc = (TPR+TNR)/2 on hard labels (labelled "paper_auc (hard-label, F1)" everywhere), roc_auc from predict_proba, pr_auc (average precision) from predict_proba. For hybrid_combo, the roc_auc/pr_auc use combo's predict_proba and are flagged "combo predict/predict_proba disagree by construction (F1/DEV-28)". Positive class = attack (label 1).
2. Run orders (live in bench/harness.py only; helpers stay mode-free):
   paper_mode = S0 -> per-file stratified sample (f=0.4, round_half_up, seed; NSL-KDD per DEV-16) -> stateless row filters (dedupe key = features + binary label, NaN/inf drop) using the cleaning variant that H-ST/DEV-23 named V1 -> one-hot of the string columns -> SMOTETomek with imblearn defaults on the FULL data -> paper_mode_split (70:30, unstratified, seed) -> fit Pearson>0.90 drop, MI top-30, StandardScaler on TRAIN only -> models -> metrics on the test split.
   honest_mode = same S0 -> sample -> row filters -> one-hot, then honest_mode_folds (stratified 5-fold, seed): per fold fit Pearson/MI/scaler on the TRAIN fold only; two arms: (arm U) no balancing, (arm B) SMOTETomek on the TRAIN fold only. The test fold is never resampled. Metrics on the untouched test fold, per fold, then mean and std over folds.
3. Seeds: paper_mode seeds {0,1,2}; honest_mode seed 0 with 5 folds. One seed drives sampling, SMOTETomek, split and model seeds in a run. Report mean and std (paper_mode over seeds, honest over folds).
4. Models: all 14 paper models + hybrid_proba_avg (15 registered). The harness passes ModelConfig.forbidden_columns = metadata, label, raw label, source_file, so a numeric metadata or label column can never enter a model (M4b follow-up); add a test that proves it.
5. Pre-registration: this run is a measurement, not a hypothesis test, but the pipeline spec above is frozen before the first real number: commit it (config + harness + the run script, unrun on real data) BEFORE running. No tuning, no extra arms, no re-runs with other seeds to improve numbers. A failed or slow model is reported as it is.

PART B — code (commit A)
- eval/metrics.py per A.1 with synthetic tests (hand-computed confusion cases, paper_auc equals (TPR+TNR)/2, degenerate single-class handling documented, roc/pr from proba on a tiny case).
- bench/harness.py implementing both run orders as explicit, typed, readable functions that call only the mode-free helpers; returns a typed RunResult (config hash, seeds, split sizes, per-class counts at each stage, per-model metrics, timings). Leakage tests: a spy proves in paper_mode fitted steps see only train rows AFTER the split, and in honest_mode fitted steps and SMOTETomek see only the train fold; metadata/label never reach a model.
- Run-log writer (carried debt): writes one JSON per run to results/logs/ with config hash, seeds, library versions via environment_info(), git commit, timings, stage counts, per-model metrics; build environment_info() (python, platform, key library versions, torch threads). Tests on both.
- Run script: scripts/ or bench/run_nsl_kdd.py (read-only on data, writes only under results/). 
- mypy strict, ruff clean, make lint clean, all 468 existing tests pass.

PART C — pre-registration commit (commit B): the frozen spec in the session file and the run script docstring, tree clean, no real-data numbers yet.

PART D — run + records (commit C)
Run all 15 models x (paper_mode 3 seeds, honest_mode arms U and B on 5 folds). Record per model: mean±std for each metric in both modes, wall time. Write the logs. Append to RESULTS.md (measured vs paper_reported; paper_reported only where the paper gives a number for NSL-KDD; DL rows labelled with the F2 note; hybrid_combo vs hybrid_proba_avg side by side). Add a short "gap summary" in the session file: per model, paper_mode measured vs paper_reported and honest_mode measured vs paper_mode measured (the inflation estimate), with the F1/F2/F5 caveats. Do not interpret beyond what the numbers show and do not claim a reproduction where the numbers differ. Update ROADMAP ticks, DEV entries for anything decided in-session, PROJECT_STATE.md rewritten (<=200 lines) with the next task written in it. Watch disk (about 4 GiB free): no model artifacts or data are saved or committed. Tree clean at the end. Never commit data; no personal data or tokenised URLs; frozen evidence scripts untouched; do NOT run data_cic_ids2017.py --write-sidecar.

REPORT (short): commit hashes; test count; one table: model | paper_mode (mean±std) F1, paper_auc, roc_auc | honest arm U F1, roc_auc, pr_auc | honest arm B F1, roc_auc, pr_auc | paper_reported F1 where available; NOT RUN items and why; where it ran (Mac/ada) and total wall time; decisions you made yourself; anything you stopped for.
```

## Decisions made in-session (rule 5)

1. **"V1" conflict in A.2, resolved by the explicit order (§2b rule 5(d) considered, not triggered).** The brief writes the order out twice as *sample -> row filters* and says "using the cleaning variant that H-ST/DEV-23 named V1". In DEV-23 and `data_hst_smotetomek.py`, NSL-KDD **V1 = dedupe, then sample** and **V2 = sample, then clean** (`cleaned_orders`). The two statements cannot both hold. I follow the explicit order in both modes, i.e. **sample-then-clean = DEV-23's V2**, because it is stated twice in operational detail, matches Fig. 1's stage order (sampling before cleaning) and is the variant that came closest on the other two datasets (D3(b), CSE D3). The label "V1" in the brief is therefore not used. Both variants were REFUTED for the NSL-KDD n window (DEV-23), so the choice moves S2 by about 140 rows (59,164 vs 59,3xx) and nothing structural. Flagged in the report so the planner can overrule; an overrule means a new, separately pre-registered run, not an edit of this one.
2. **One-hot vocabulary is learned on the full cleaned frame in `honest_mode` too** (brief A.2: one-hot happens before `honest_mode_folds`). It is label-free and sets only which indicator columns exist; docs/ARCHITECTURE.md D4 had it per fold. Recorded in DEV-29.
3. `forbidden_columns` also includes the category column (`attack_category`), a superset of the brief's list; harmless, since it is a label-derived string column.

(Further decisions, compute placement and findings are appended below as they occur.)

## PRE-REGISTRATION (frozen before the first real-data number; commit B)

**Code state frozen:** commit `f73d250` (eval, harness, run log, study loader, script) + `1d2c4a4` (thread env vars in `environment_info`); 512 tests pass, `make lint` clean. SHA-256 of the frozen files: `configs/nsl_kdd_m5.yaml` 104bd7eb95ff08f0a076ed732de2fbbaa5e40257b28a403724a1b8cabd473b52, `src/apt_ids/bench/harness.py` 7b38bdad4956b554b124f8d72a127faed31681cbf63ac0be9db31a040002a8c6, `scripts/run_nsl_kdd.py` ffa3edda5b3eceb039f7ada27bea470c9367b0da8fa2815aaaaea7b6fa01bd98, `src/apt_ids/eval/metrics.py` f7e9259304bd6062aef2af11d55a18289e2f0f195cb5f97494d9943d2445e3c2.

**Spec (also the docstring of `scripts/run_nsl_kdd.py`, DEV-29 and `configs/nsl_kdd_m5.yaml`):**

- Runs: `paper-s0`, `paper-s1`, `paper-s2` (`paper_mode`), `honest-U-s0`, `honest-B-s0` (`honest_mode`, seed 0, 5 stratified folds). 15 models each: knn, decision_tree, svm, random_forest, xgboost, gradient_boosting, kernel_svm, adaboost, naive_bayes, logistic_regression, hybrid_combo, cnn, ann, mlp, hybrid_proba_avg (registry defaults, DEV-05/26/27; DL epochs 200).
- `paper_mode`: S0 -> `stratified_sample(by=attack_category, within=source_file, f=0.4, half_up, seed)` -> `clean_rows` (non-finite, then duplicates on features + binary label; sample-then-clean = DEV-23 V2) -> one-hot -> `smote_tomek` (imblearn defaults) on the FULL data -> `paper_mode_split(70:30, unstratified, seed)` -> `PearsonFilter(0.90)`, `MutualInfoSelector(30, seed)`, `Standardizer` fitted on TRAIN only -> models -> metrics on test.
- `honest_mode`: same S0 -> S2 -> one-hot; `honest_mode_folds(seed 0, k = 5)` on the unbalanced rows; per fold Pearson / MI / scaler fitted on the TRAIN fold only; arm U no balancing, arm B `smote_tomek` on the train fold only; test fold never resampled; metrics per fold.
- Metrics: accuracy, precision, recall, specificity, F1, FPR, FNR, confusion, `paper_auc (hard-label, F1)`, `roc_auc`, `pr_auc` (DEV-29). Mean and sample std (ddof 1): `paper_mode` over seeds {0, 1, 2}, `honest_mode` over the 5 folds.
- What would change the spec: nothing. No tuning, no extra arms or seeds, no re-run to improve a number. A bug found after this point is fixed only if it makes the code differ from this spec, in a separate commit that says so, and the affected run is re-run in full and both runs are reported.

**Plumbing check on the real data BEFORE the freeze (counts only, no model, no metric; `--stages-only`):** S0 148,517 rows (77,054 / 71,463); S1 59,406 (30,821 / 28,585) for every seed; S2 59,307 / 59,325 / 59,295 rows for seeds 0 / 1 / 2 (0 non-finite, 99 / 81 / 111 duplicates). S2 matches DEV-23's recorded V2 range (59,295-59,325); S1 matches Table 5's sampled counts (the DEV-16 rule).

**Compute placement (decided before the run):** the Mac (8 cores, 8 GiB) first, three processes in parallel (`honest-B-s0`; `honest-U-s0`; `paper-s0,paper-s1,paper-s2` in sequence), one thread each. ada (login node 20 cores, 45 GiB, Python 3.9.25 only, no project venv, no `nsl_kdd` data) is the fallback if memory pressure or time makes the Mac unusable; moving a model there is logged here, never silent.

## Run record (Part D)

**Where / when:** all five runs on the Mac (no ada needed; three processes in parallel, one thread each, started 2026-10-03 01:48 IST). Wall time: `paper-s0/s1/s2` 8.6 / 8.7 / 9.2 min, `honest-U-s0` 44.7 min, `honest-B-s0` 45.6 min; the whole study took about 46 min of elapsed time (about 117 CPU-minutes). The CNN dominates: 377-413 s per fit (about 32 of the 46 min in each honest arm); SVM 58-64 s and kernel SVM 22-26 s per `paper_mode` fit; every other model is under 10 s. **NOT RUN: none.** All 15 models completed in all 5 runs (75 + 75 + 3 x 15 fits). Run logs: `results/logs/run_nsl_kdd_{paper_paper_seed0,paper_paper_seed1,paper_paper_seed2,honest_U_seed0,honest_B_seed0}_*.json`; 45 `measured` lines appended to `RESULTS.md` (one per model x {paper_mode, arm U, arm B}).
**Provenance caveat:** every log's `git.dirty` is `true` and `git.commit` is `e63a400` (the freeze commit): at run time the tree held only uncommitted report tooling (`report.py`, its tests, a docs edit), none of the frozen pipeline files (SHA-256 of `configs/nsl_kdd_m5.yaml`, `harness.py`, `run_nsl_kdd.py`, `metrics.py` re-checked after the run: identical to the freeze record).
**Stage counts:** S0 148,517 (77,054 / 71,463); S1 59,406 (30,821 / 28,585); S2 59,307 / 59,325 / 59,295 (seeds 0 / 1 / 2); S3 61,382 / 61,370 / 61,388 (exactly equal classes); `paper_mode` train / test 42,967 / 18,415 (seed 0), test attack share .498; honest folds test about 11,860 with the natural attack share .480, arm B train 49,092 (balanced), arm U train 47,445.

## Gap summary (per model; means ± std; F1 columns are fractions)

`paper_mode` over 3 seeds, honest arms over 5 folds. "paper_mode - reported" = our `paper_mode` F1 minus the paper's Table 9 F1 (`paper_reported`); "U - paper_mode" and "B - paper_mode" = honest minus `paper_mode` (the inflation estimate; negative means `paper_mode` scored higher). Score-based AUCs are in their own columns and are never compared with `paper_auc (hard-label, F1)`.

| model | paper_mode F1 (measured) | paper_reported F1 | paper_mode - reported | honest U F1 | U - paper_mode | honest B F1 | B - paper_mode | paper_auc (hard-label, F1) paper_mode | roc_auc U | pr_auc U | roc_auc B | pr_auc B |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| knn | 0.9890±0.0007 | 0.9467 | +0.0423 | 0.9855±0.0014 | -0.0035 | 0.9856±0.0013 | -0.0034 | 0.9890±0.0006 | 0.9963±0.0005 | 0.9945±0.0006 | 0.9957±0.0004 | 0.9936±0.0005 |
| decision_tree | 0.9935±0.0006 | 0.9876 | +0.0059 | 0.9909±0.0009 | -0.0026 | 0.9912±0.0008 | -0.0023 | 0.9935±0.0006 | 0.9915±0.0009 | 0.9863±0.0018 | 0.9917±0.0008 | 0.9870±0.0016 |
| svm | 0.9359±0.0019 | 0.8574 | +0.0785 | 0.9371±0.0024 | +0.0012 | 0.9380±0.0016 | +0.0021 | 0.9372±0.0019 | 0.9840±0.0005 | 0.9842±0.0005 | 0.9843±0.0005 | 0.9840±0.0007 |
| random_forest | 0.9957±0.0007 | 0.9908 | +0.0049 | 0.9938±0.0002 | -0.0019 | 0.9937±0.0005 | -0.0020 | 0.9957±0.0007 | 0.9996±0.0001 | 0.9994±0.0003 | 0.9994±0.0001 | 0.9992±0.0002 |
| xgboost | 0.9959±0.0008 | 0.9881 | +0.0078 | 0.9947±0.0005 | -0.0012 | 0.9943±0.0005 | -0.0016 | 0.9959±0.0008 | 0.9998±0.0000 | 0.9998±0.0000 | 0.9998±0.0000 | 0.9998±0.0000 |
| gradient_boosting | 0.9889±0.0009 | 0.9310 | +0.0579 | 0.9836±0.0021 | -0.0053 | 0.9849±0.0016 | -0.0040 | 0.9889±0.0009 | 0.9986±0.0001 | 0.9985±0.0001 | 0.9985±0.0001 | 0.9984±0.0001 |
| kernel_svm | 0.9789±0.0014 | 0.8865 | +0.0924 | 0.9736±0.0040 | -0.0054 | 0.9744±0.0045 | -0.0046 | 0.9790±0.0013 | 0.9956±0.0007 | 0.9954±0.0006 | 0.9958±0.0009 | 0.9954±0.0014 |
| adaboost | 0.9533±0.0035 | 0.9306 | +0.0227 | 0.9505±0.0038 | -0.0027 | 0.9499±0.0027 | -0.0033 | 0.9536±0.0036 | 0.9914±0.0010 | 0.9912±0.0010 | 0.9916±0.0006 | 0.9913±0.0006 |
| naive_bayes | 0.9163±0.0030 | 0.8329 | +0.0834 | 0.9121±0.0051 | -0.0041 | 0.9113±0.0018 | -0.0050 | 0.9177±0.0034 | 0.9654±0.0036 | 0.9556±0.0048 | 0.9660±0.0026 | 0.9555±0.0046 |
| logistic_regression | 0.9380±0.0038 | 0.8593 | +0.0787 | 0.9374±0.0018 | -0.0006 | 0.9390±0.0012 | +0.0010 | 0.9391±0.0038 | 0.9864±0.0002 | 0.9866±0.0001 | 0.9864±0.0003 | 0.9866±0.0002 |
| hybrid_combo | 0.9891±0.0013 | 0.9918 | -0.0027 | 0.9893±0.0011 | +0.0002 | 0.9877±0.0003 | -0.0014 | 0.9890±0.0013 | 0.9993±0.0002 | 0.9992±0.0002 | 0.9991±0.0002 | 0.9991±0.0001 |
| cnn | 0.9834±0.0005 | 0.9822 | +0.0012 | 0.9835±0.0009 | +0.0000 | 0.9834±0.0017 | -0.0001 | 0.9835±0.0005 | 0.9981±0.0003 | 0.9979±0.0004 | 0.9980±0.0005 | 0.9979±0.0006 |
| ann | 0.9874±0.0017 | 0.9773 | +0.0101 | 0.9851±0.0014 | -0.0023 | 0.9799±0.0055 | -0.0075 | 0.9874±0.0017 | 0.9986±0.0003 | 0.9985±0.0002 | 0.9981±0.0006 | 0.9980±0.0007 |
| mlp | 0.9894±0.0007 | 0.9798 | +0.0096 | 0.9868±0.0003 | -0.0025 | 0.9823±0.0042 | -0.0070 | 0.9894±0.0006 | 0.9988±0.0003 | 0.9986±0.0004 | 0.9984±0.0006 | 0.9982±0.0006 |
| hybrid_proba_avg | 0.9953±0.0006 | n/a | n/a | 0.9937±0.0009 | -0.0016 | 0.9936±0.0007 | -0.0017 | 0.9953±0.0006 | 0.9993±0.0002 | 0.9992±0.0002 | 0.9991±0.0002 | 0.9991±0.0001 |

**Reading, and only what the numbers show:**
- `paper_mode` measured F1 is **higher** than Table 9's F1 for 13 of the 14 models the paper reports (kernel SVM +0.092, naive Bayes +0.083, logistic regression +0.079, SVM +0.079, gradient boosting +0.058, KNN +0.042 are the largest); `hybrid_combo` is the one row below (-0.0027). Nothing here is a reproduction of Table 9: the numbers differ, the test set differs in size (ours 18.4k vs the paper's 17,332) and in attack share (.498 vs .463; F5), and the library defaults, seeds and cleaning detail are ours (DEV-05/23).
- Honest minus `paper_mode` F1 is small and mostly negative: from -0.0075 (ANN, arm B) to +0.0021 (SVM, arm B); tree and boosting models lose about 0.001-0.005, the linear models (SVM, logistic regression) about 0, `hybrid_combo` +0.0002 (U) / -0.0014 (B). The largest losses are the two small networks in arm B (ANN -0.0075, MLP -0.0070, fold std up to 0.0055), then kernel SVM and gradient boosting (-0.004 to -0.005). The honest test fold keeps the natural attack share (.480) rather than .498, so part of any gap is a prevalence change, not only leakage; this run cannot separate the two.
- `hybrid_combo` does **not** beat random forest or XGBoost on F1 in any of the three groups (paper_mode .9891 vs .9957 / .9959); its recall (.9963) is higher and its specificity (.9818) lower than theirs, the shape the OR rule predicts (DEV-27). `hybrid_proba_avg` (.9953) sits with RF/XGBoost. The paper's claim that the hybrid is best is not supported by these measurements; no more than that is claimed.
- Caveats: **F1** the paper's AUC is hard-label balanced accuracy, so `paper_auc` equals `(TPR+TNR)/2` by construction and tracks accuracy here; `roc_auc` / `pr_auc` are a different quantity (for `hybrid_combo` they come from combo's `predict_proba`, which disagrees with its `predict`, so its `roc_auc` is not comparable with its `paper_auc`). **F2** the CNN/ANN/MLP rows are our own measurements with documented defaults (DEV-26); the paper's DL rows are identical across tables and impossible, so the DL "paper_mode - reported" values compare against numbers that cannot be right. **F5** the paper's own balancing is not default SMOTETomek, so our S3 is exactly balanced and its test prevalence about .5 whereas the paper's was .463.
- One seed (honest) and three seeds (paper) is what was registered; stds are over seeds or folds, not an interval on the paper's own protocol.

## Findings

- The pipeline worked end to end on the first real run: 5 runs, 375 model fits, no model failed, no retry, no spec change after the freeze (the frozen files' hashes are unchanged).
- The brief's "V1" label contradicts its own order (decision 1); S2 of 59,295-59,325 equals DEV-23's V2 range, as expected.
- `StratifiedKFold` on S2 gives a test attack share of .480 (5,700 / 11,862); arm U and arm B share identical folds and test rows, so U vs B differences are due only to training-fold balancing.
- Dead ends: none this session. Not built (out of scope, listed so they are not retried as bugs): `eval/roc.py` curve points, `bench/emit.py`, a constant-column dropper, SHAP.

## Numbers

45 `measured` lines in `RESULTS.md` under "Measured — NSL-KDD, M5 first end-to-end run"; the table above is derived from the same logs by `scripts/report_nsl_kdd.py` (`bench/report.py`, 4 tests).

## Deviations opened or changed

DEV-29 (metrics and run orders; written before the code). No amendment needed after the run.

---

## Handover

**State after:** `eval/metrics.py`, `eval/run_classifier.py`, `bench/{harness,study,runlog,report}.py`, `util/environment.py` exist and are tested (516 tests, `make lint` covers `scripts/` too); NSL-KDD has measured numbers in both modes (RESULTS.md). The harness takes a `LoadedDataset`, so the other three datasets need a loader call, a study YAML and a run script, not new pipeline code.

**Next task:** M5b: run the same frozen pipeline on UNSW-NB15 (source `partition`, DEV-19 Am. 2, labelled "Table 6 not reproduced"): add `configs/unsw_nb15_m5.yaml` and `scripts/run_unsw_nb15.py`, pre-register it in the session file and commit it before running, run all 15 models x (`paper_mode` seeds 0-2, `honest_mode` arms U and B, 5 folds) on the Mac or on ada (data is on both), append `RESULTS.md` lines and a gap summary against Table 10 (flag Table 10's DEV-07 LR and KNN rows and F2).

**New blockers:** none.

**Questions opened / closed:** none opened; Q4 stays time-boxed (the run adds one data point: our `paper_mode` test share is .498, not the paper's .463, consistent with F5).

## Checklist

- [x] Start-of-session tree and .git lock check recorded; no out-of-band changes
- [x] `PROJECT_STATE.md` rewritten (not appended) and still under 200 lines
- [x] `RESULTS.md` appended, one line per run
- [x] `docs/ROADMAP.md` boxes ticked
- [x] `docs/DEVIATIONS.md` updated (DEV-29)
- [x] Committed, message explains *why*
