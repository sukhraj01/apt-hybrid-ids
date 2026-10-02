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
