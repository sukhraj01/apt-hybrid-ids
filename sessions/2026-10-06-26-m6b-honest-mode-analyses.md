# Session 2026-10-06-26 — M6b: honest-mode analyses (leakage decomposition, prevalence-matched evaluation, Dst Port ablation, hybrid-variant comparison)

**Milestone:** M6b of ROADMAP (new heading; the existing "M6" is the already-built deep-learning baselines) · **Files read at start:** CLAUDE.md, PROJECT_STATE.md, DEV-23, DEV-24, DEV-25, DEV-29, DEV-30 (+ Am. 1), DEV-31, DEV-32, `sessions/2026-10-05-25-m5d-cse-cic-ids2018-run.md`, `src/apt_ids/bench/{harness,study,cli,guard,loaders,runlog}.py`, `src/apt_ids/{balance/smote_tomek,split/splitters,eval/metrics,eval/run_classifier}.py`, the four `configs/*_m5.yaml`, `scripts/run_cic_ids2017.py`, `tests/unit/bench_fixtures.py` · **Duration:** ada run 2 h 32 min (session wall time not recorded)

---

## Start-of-session state (CLAUDE.md §2b rule 4)

`git status`: clean (empty porcelain output). `ls -la .git | grep -i lock`: no output (no lock files). HEAD `33ebed2`. Mac free disk 14 GiB on the data volume (`df -h .`). ada: `~/apt-ids-m5b` clean at `563557f` (two commits behind the Mac HEAD: the M5d records commit; to be updated by bundle), `/home2` 24 GiB free, venv `~/venvs/apt_ids`, data in `~/apt-ids-data/`, job script template `~/m5d_run.sbatch`. Baseline `pytest -q`: all pass (618 tests per PROJECT_STATE). The Mac has no git remote. Nothing out of place.

## Brief

**Task:** Measure, as paired quantities on the same real test rows, how much of the `honest_mode` vs `paper_mode` gap comes from synthetic test rows, from SMOTETomek-before-split leakage, from balancing the training set and from the test prevalence, then test the `Dst Port` shortcut and compare the two hybrid variants, on all four datasets, on ada.

**Exit condition:** DEV-33 committed before any code; commit A (arm/decomposition module, runner, tests: `make lint` clean, all 618 earlier tests pass plus the new ones); commit B freezes the spec (DEV-33, this file, runner docstring) with a clean tree; commit C holds the run logs (`git.dirty` false), small CSVs in `results/analysis/`, RESULTS.md lines, the findings tables below, PROJECT_STATE.md (<= 200 lines) with the M7 next task, ROADMAP ticks (new "M6b" heading) and DEV entries.

**Out of scope:** tuning, extra arms, extra seeds, extra ablations beyond the Dst Port one, model artifacts, committing data, `data_cic_ids2017.py --write-sidecar`, frozen evidence scripts, changing any M5 behaviour (the four frozen configs and their config hashes stay as they are), SHAP, figures (M7), svm/kernel_svm/cnn/ann/gradient_boosting/adaboost (compute; DEV-33).

**Prior context needed:** DEV-23/24/25 (the two run orders), DEV-29-32 (the frozen frames), F1/F2/F5 (`docs/PAPER_NOTES.md`), the M5-M5d session files.

---

## Prompts *(verbatim, in order, no summarizing)*

```
1.
SESSION: M6b — honest-mode analyses: leakage decomposition, prevalence-matched evaluation, Dst Port ablation, hybrid-variant comparison (all four datasets, on ada)

Read first, in order: CLAUDE.md (§2, §2b rules 1-6, §7), PROJECT_STATE.md, docs/PAPER_NOTES.md (F1, F2, F5), DEV-23, DEV-24, DEV-25, DEV-29..DEV-32, the M5/M5b/M5c/M5d session files, src/apt_ids/{preprocess,balance,split,models,eval,bench}, the generalized runner and the four frozen dataset configs. Log this prompt verbatim in a new sessions/ file per repo convention. The existing ROADMAP "M6" is the already-built deep-learning baselines, so add a new heading "M6b — honest-mode analyses" and tick under it.

DECISION RIGHTS: §2b rule 5 applies. Solve tactical problems yourself (implementation of the synthetic-row marking, memory, compute placement). Compute: run on ada; logs and Slurm output OUTSIDE the clone; commit all tooling before the run so git.dirty is false; disk guard applies; only small result files come back to the Mac. Never drop a model silently: NOT RUN with the reason. Stop only for rule-5 stop conditions. NAMING RULE: if an identifier named here does not exist in the repo, find its definition by description in the session files; only if it truly does not exist, stop for that one item and say exactly what is missing. Never invent a definition in a pre-registration or DEV entry.

PURPOSE: M5-M5d showed honest-mode F1 below paper_mode F1 on all four datasets, but the test prevalence also changes (paper_mode about .50; honest .48 NSL, .36 UNSW, .18 CIC-IDS2017, .147 CSE). This session decomposes the gap into separately measurable parts and tests the Dst Port shortcut. This is the project's own contribution: every claim must be a measured, paired quantity, with the construct stated exactly.

PART A — pre-registered design (DEV-33 first, committed BEFORE any code or real number)
Common frame: for each dataset, the S2 frame produced by the dataset's frozen paper_mode cleaning (NSL-KDD V2 sample-then-clean; UNSW the 53,456-row partition candidate; CIC-IDS2017 D3(b); CSE D3), one-hot as in each frozen config, seed s drives sampling. Fold structure: honest_mode_folds stratified 5-fold on S2 with fold seed s. Fitted steps (Pearson>0.90, MI top-30, scaler, one-hot vocabulary as in the frozen configs) are always fit on the TRAIN rows of the fold only; models use the same registered hyperparameters; metrics from eval/metrics.py only.

Training arms (all use the SAME fold assignment of real rows, so test rows are paired across arms):
- H0: train on the real train-fold rows, no balancing. Test on the real test-fold rows (natural prevalence). [Same construct as the earlier arm U.]
- H1: SMOTETomek (imblearn defaults) on the real train-fold rows only. Test on the real test-fold rows. [Same construct as arm B.]
- L*: "leaky" arm = the paper's protocol with paired folds. Apply SMOTETomek (imblearn defaults, seed s) to the FULL S2 frame BEFORE the folds. Real rows keep their H-fold assignment; each synthetic row is assigned to a fold uniformly at random (stratified so folds get equal shares, seeded); rows removed by Tomek links are simply absent. Train on all resampled rows outside the test fold (real + synthetic); evaluate two views on the test fold: V_all = real + synthetic rows of the test fold (paper-like balanced composition) and V_real = real test-fold rows only (the same rows as H0/H1, except rows Tomek removed; report how many).
Implementation requirement: synthetic rows must be marked reliably. Preferred: run SMOTE and TomekLinks as explicit steps only if you prove they reproduce imblearn SMOTETomek default outputs exactly (same rows, same order) on the real S2 frames; otherwise derive the synthetic mask from SMOTETomek's sample_indices_ and the SMOTE output ordering. Test that real+synthetic counts match the counts logged in the earlier runs for the same seed (n_final and synthetic counts).

Evaluation views (no extra training):
- Natural view: test fold as is.
- Prevalence-matched view P: from each test fold, seeded random undersampling of the MAJORITY class (no synthetic rows) to prevalence .5, same subsample for every model and arm. Report prevalence-sensitive metrics (F1, precision, PR-AUC) on both views; prevalence-invariant ones (ROC-AUC, TPR, TNR, balanced accuracy = (TPR+TNR)/2) should agree across views up to subsampling noise (state this as a sanity check, report the max deviation).

Metrics reported per (dataset, model, arm, view): F1, precision, recall, specificity, balanced accuracy, roc_auc, pr_auc. Never report paper_auc as AUC without the label from DEV-29.

Decomposition (paired by fold, per model, mean±std over folds and fold seeds; also the count of folds with positive difference):
- D_synth = metric(L*, V_all) − metric(L*, V_real)   [easy synthetic test rows]
- D_leak = metric(L*, V_real) − metric(H1, natural)   [pre-split SMOTE leakage: real test rows seen through synthetic neighbours; this is the central quantity]
- D_bal = metric(H1, natural) − metric(H0, natural)   [value of balancing the training set]
- D_prev = metric(H0, natural) − metric(H0, P)   [pure prevalence effect, same training, same rows subsampled]
Report each for F1, balanced accuracy, roc_auc, pr_auc. No causal claim beyond these constructs; no p-values; no threshold-based hypothesis labels.

Model subset (compute-bounded, fixed now, with the reason recorded): knn, decision_tree, random_forest, xgboost, logistic_regression, naive_bayes, hybrid_combo, hybrid_proba_avg, mlp. Excluded: svm and kernel_svm (libsvm cost and the DEV-30 cap), cnn and ann (cost; mlp stands for the DL family), gradient_boosting and adaboost (redundant with xgboost/random_forest for this question). Fold seeds {0,1,2} for all models except mlp (fold seed 0 only).

Dst Port ablation (CIC-IDS2017 and CSE only; NSL-KDD and UNSW have no port feature in the model matrix, state this): repeat arms L* and H0 (natural view only plus P) with Dst Port REMOVED from the feature set before any selection, same models and seeds. Report the paired differences (with minus without Dst Port) per metric, and the new MI top-10. Descriptive single-feature check: decision_tree and xgboost trained on Dst Port ALONE under H0, report all metrics (no selection step). No other ablations.

Hybrid-variant comparison (analysis of EXISTING logs only, no new runs): per dataset, in paper_mode, the absolute F1 gap to the paper's hybrid F1 for hybrid_combo and for hybrid_proba_avg, reported side by side with the count of datasets where each is closer. Where the paper reports precision and recall for the hybrid, also report whether the paper's recall exceeds its precision as the OR rule predicts, next to ours. State only what the numbers show; label as "consistent with" and never as "the paper used X".

PART B — code (commit A)
Add the ablation study module and runner under bench/ (typed, tested). Tests (synthetic data): fold assignment of real rows identical across arms; synthetic mask correct; test fold of H0/H1/L*(V_real) the same real rows except Tomek-removed; fitted steps see only train-fold rows in every arm (spy test); P view prevalence is .5 and identical across models; decomposition arithmetic on a hand-computed case. mypy strict, ruff clean, make lint clean, all existing tests pass (618 plus new).

PART C — spec freeze (commit B): the design above in DEV-33, the session file and the runner docstring; counts-only plumbing check allowed (stage counts, synthetic counts, fold sizes; no metrics); tree clean; run guard and disk guard on.

PART D — run + records (commit C)
Run on ada: all four datasets x the model subset x arms x fold seeds as specified, then Dst Port ablation, then the hybrid comparison. Record wall times. Sanity cross-check: your H0 and H1 metrics should match the earlier arm U and arm B logs within platform/seed tolerance (the earlier runs used fold seed 0); report the largest deviations and do not hide mismatches. Write small CSVs under results/analysis/ (committed, no models, no data), append measured lines to RESULTS.md, and write a short findings section in the session file with one table per dataset: model | F1 and roc_auc for L*(V_all), L*(V_real), H1, H0, H0(P) | D_synth, D_leak, D_bal, D_prev for F1 and roc_auc. Add PROJECT_STATE.md (<=200 lines) with the next task (M7: assemble Tables 7-11 equivalents and Figures 3-27 equivalents from the logs, plus the figure list and what each needs), ROADMAP ticks, and DEV entries for decisions made in-session. Never commit data or model artifacts; no personal data or tokenised URLs; frozen evidence scripts untouched; do NOT run data_cic_ids2017.py --write-sidecar.

REPORT (short): commit hashes; test count; per dataset one compact table of the decomposition for the nine models (F1 and roc_auc only); the Dst Port ablation headline per dataset and the single-feature Dst Port result; the hybrid comparison count; the H0/H1 cross-check maximum deviations; NOT RUN items; where it ran and wall time; decisions you made yourself; anything you stopped for.
```

---

## What was done

All files AI-generated (Claude Code, Sonnet 5.5) at the project owner's direction.

- **Commit 0 (`3df4baa`):** this session file with the verbatim brief; DEV-33 (the frozen design) before any code.
- **Commit A (`e8a1f41`):** `balance/smote_tomek.py` (`MarkedResample`, `smote_tomek_marked`: the synthetic mask comes from the one `SMOTETomek` call via `tomek_.sample_indices_`, checked at run time against the input rows; the explicit SMOTE + TomekLinks route was not needed), `split/splitters.py` (`synthetic_fold_assignment`, `prevalence_matched_indices`), `eval/metrics.py` (`balanced_accuracy`), `eval/run_classifier.py` (`run_classifier_views`: one fit, predictions scored on row subsets), `bench/harness.py` (`fit_feature_steps` / `FittedFeatureSteps` extracted from `_fit_features_and_score`, behaviour unchanged), `bench/ablation.py` (arms H0/H1/L*, views, fold plan, ablation variant, unit log), `bench/analysis.py` (decomposition, ablation differences, prevalence sanity, M5 cross-check, hybrid comparison, CSV writer), `bench/ablation_cli.py` + `scripts/run_m6b.py` (runner with run guard and disk guard, `--counts-only`), `configs/m6b_analysis.yaml`; 32 new tests (650 in all).
- **Commit B (this freeze):** `bench/m6b_report.py`, `scripts/report_m6b.py` (CSVs, markdown tables, RESULTS lines; refuses dirty logs), 3 more tests (653), DEV-33 Amendment 1 (plumbing outcome), this section.

- **Commit C (this commit):** the 18 unit logs `results/logs/m6b_*.json` (copied back from ada, `git.dirty` false, commit `cc56b13`), `results/analysis/m6b_*.csv` (11 files), the `RESULTS.md` M6b block (340 lines), the Findings above, DEV-33 Outcome and a DEV-08 amendment, `PROJECT_STATE.md` (rewritten, 170 lines, M7 next task with the figure list), `docs/ROADMAP.md` (new M6b heading), and report-tooling additions made after the runs (single-fit MI top 10, ablation RESULTS lines; tests: 655 in all).

### Decisions made in-session (rule 5; none changes the registered design)

1. **UNSW frame = the frozen config's 53,475 rows**, not the brief's "53,456" (DEV-30 item 2 already records the 19-row difference: 53,456 is the variant `A1(K1)`); stated in DEV-33 item 1.
2. **Synthetic marking** through `tomek_.sample_indices_` (the brief's second option) with a run-time exactness check, because it reproduces `smote_tomek`'s rows and order by construction.
3. **NSL-KDD raw files copied to ada** (SHA-256 equal to the Mac files and the provenance record) so every M6b run is on ada.
4. **Counts-only check** run on ada for all four datasets (jobs 9733-9736), plus two Mac re-runs, before the freeze; no metric was computed. Outcome in DEV-33 Amendment 1: S3 / synthetic / links equal the M5 `paper_mode` logs exactly on the same platform (CIC-IDS2017, CSE on ada; NSL-KDD seed 1, UNSW seed 0 on the Mac) and differ by a few rows across platforms.
5. **Report-time outputs:** `balanced_accuracy` is logged under that name and `paper_auc` is not logged at all in M6b logs; units = (fold seed, fold) pairs, so a dataset's decomposition has 15 units per model (5 for `mlp`).
6. **ada job layout:** one job per dataset (all fold seeds, then the ablation variant for CIC-IDS2017 / CSE), template `~/m6b_run.sbatch` (data SHA-256 check for the two big datasets, unit tests, run), `--out-dir ~/m6b_logs/<name>` and `--output ~/m6b_slurm_*` outside the clone.

## Findings

All numbers below are in `RESULTS.md` (the `M6b` lines, run ids `m6b_*`) and `results/analysis/m6b_*.csv`; the logs are `results/logs/m6b_*.json` (18 units, commit `cc56b13`, `git.dirty` false, ada). **Units** = (fold seed, fold) pairs: 15 per model, 5 for `mlp`. Cells are mean±sample std over units; a difference cell is `mean±std (units above zero / units)`. Positive class = attack. These are the four constructs of DEV-33 and nothing causal beyond them; the identities `L*(V_all) - H1(natural) = D_synth + D_leak` and `L*(V_all) - H0(natural) = D_synth + D_leak - D_bal` hold by construction.

### What the numbers show, in one pass (read the tables for the rest)

- **D_prev (prevalence only, same training, same rows subsampled):** F1 on the natural view is below F1 on P in 0 of the units for every model on every dataset (F1 difference 0/15 positive everywhere). For `random_forest` / `xgboost` it is -0.0002 / -0.0002 (NSL-KDD, natural prevalence .48), -0.0094 / -0.0082 (UNSW-NB15, .36), -0.0016 / -0.0015 (CIC-IDS2017, .18) and -0.0056 / -0.0031 (CSE-CIC-IDS2018, .15); the largest are `naive_bayes` (-0.0027, -0.0451, -0.2678, -0.2837). The prevalence-invariant `roc_auc` moves by at most 0.0001 in absolute mean for these two models (see the tables).
- **D_synth (synthetic rows in the test set):** F1 on V_all is above F1 on V_real: the mean difference is positive for every model on every dataset, with 13 to 15 of 15 units above zero (5 of 5 for `mlp`): `random_forest` / `xgboost` +0.0003 / +0.0002 (NSL-KDD), +0.0212 / +0.0200 (UNSW), +0.0019 / +0.0019 (CIC-IDS2017), +0.0167 / +0.0209 (CSE); `naive_bayes` +0.0028 / +0.0424 / +0.2765 / +0.2812.
- **D_leak (pre-split SMOTETomek, the central quantity):** F1 of L*(V_real) minus H1 is positive in 15 of 15 units for `random_forest` and `xgboost` on all four datasets: +0.0016 / +0.0016 (NSL-KDD), +0.0053 / +0.0038 (UNSW), +0.0028 / +0.0016 (CIC-IDS2017), +0.0198 / +0.0149 (CSE). `roc_auc` D_leak is +0.0002 / +0.0001, +0.0016 / +0.0011, +0.0001 / +0.0001, +0.0172 / +0.0147 for the same models and datasets (CSE is where it is large). The exceptions are `naive_bayes` (D_leak F1 -0.0001 NSL-KDD, -0.0090 CIC-IDS2017, 6 of 15 units above zero) and `logistic_regression` on CSE (-0.0009, 10/15).
- **D_bal (balancing the training set):** for `random_forest` / `xgboost` F1 of H1 minus H0 is between -0.0074 and +0.0006 (0 to 11 of 15 units above zero); `hybrid_combo` is far below on three datasets: -0.0011 (NSL-KDD), -0.0598 (UNSW), -0.1357 (CIC-IDS2017), -0.0956 (CSE); `hybrid_proba_avg`, which shares the two estimators, is -0.0001, -0.0035, +0.0015 and -0.0069 on the same four. `mlp` is -0.0044, +0.0009, +0.0142, -0.0089; `logistic_regression` on CSE is -0.1033 (3/15) while on UNSW `knn` (+0.0106, 14/15 units) and `naive_bayes` (+0.0325, 10/15, std 0.0808) are positive.
- **Reading the M5 contrast with these parts (descriptive):** the paired analogue of M5's arm-B-minus-`paper_mode` F1 contrast is `H1(natural) - L*(V_all)` = -(D_synth + D_leak) (not the same numbers as M5: different split design, five folds instead of one unstratified 70:30); for `random_forest` it is -0.0019 (NSL-KDD), -0.0265 (UNSW), -0.0047 (CIC-IDS2017), -0.0365 (CSE). D_prev is a separate, additional term (it compares H0 natural with H0 on the prevalence-matched rows of the same folds). Nothing here says which part "the paper used".

### Tables, one per dataset (F1 and roc_auc: levels in five cells, then the four differences)

Column key: `L*(V_all)`, `L*(V_real)` = arm L* on its two test views; `H1` = SMOTETomek on the train fold; `H0` = no balancing; `H0(P)` = H0 on the prevalence-matched rows. `mlp` has 5 units (fold seed 0).

#### NSL-KDD

| model | f1 L*(V_all) | f1 L*(V_real) | f1 H1 | f1 H0 | f1 H0(P) | roc_auc L*(V_all) | roc_auc L*(V_real) | roc_auc H1 | roc_auc H0 | roc_auc H0(P) | D_synth f1 | D_leak f1 | D_bal f1 | D_prev f1 | D_synth roc_auc | D_leak roc_auc | D_bal roc_auc | D_prev roc_auc |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| knn | 0.9886±0.0023 | 0.9881±0.0025 | 0.9862±0.0021 | 0.9860±0.0020 | 0.9865±0.0020 | 0.9969±0.0009 | 0.9968±0.0010 | 0.9959±0.0007 | 0.9963±0.0006 | 0.9963±0.0007 | +0.0006±0.0002 (15/15) | +0.0019±0.0029 (14/15) | +0.0002±0.0029 (8/15) | -0.0005±0.0002 (0/15) | +0.0000±0.0001 (12/15) | +0.0010±0.0006 (14/15) | -0.0004±0.0006 (2/15) | -0.0000±0.0001 (7/15) |
| decision_tree | 0.9935±0.0008 | 0.9931±0.0008 | 0.9913±0.0011 | 0.9911±0.0008 | 0.9914±0.0008 | 0.9936±0.0008 | 0.9935±0.0008 | 0.9918±0.0011 | 0.9916±0.0008 | 0.9916±0.0008 | +0.0004±0.0001 (15/15) | +0.0018±0.0008 (15/15) | +0.0003±0.0009 (7/15) | -0.0004±0.0001 (0/15) | +0.0001±0.0001 (12/15) | +0.0017±0.0008 (15/15) | +0.0002±0.0008 (8/15) | -0.0000±0.0001 (8/15) |
| random_forest | 0.9956±0.0006 | 0.9954±0.0006 | 0.9937±0.0007 | 0.9938±0.0006 | 0.9941±0.0006 | 0.9998±0.0001 | 0.9998±0.0001 | 0.9995±0.0001 | 0.9996±0.0001 | 0.9997±0.0001 | +0.0003±0.0001 (14/15) | +0.0016±0.0007 (15/15) | -0.0001±0.0004 (8/15) | -0.0002±0.0001 (0/15) | +0.0000±0.0000 (15/15) | +0.0002±0.0001 (15/15) | -0.0001±0.0001 (3/15) | -0.0000±0.0000 (8/15) |
| xgboost | 0.9961±0.0004 | 0.9958±0.0004 | 0.9943±0.0005 | 0.9946±0.0006 | 0.9948±0.0007 | 0.9999±0.0000 | 0.9999±0.0000 | 0.9998±0.0000 | 0.9998±0.0000 | 0.9998±0.0000 | +0.0002±0.0001 (15/15) | +0.0016±0.0005 (15/15) | -0.0003±0.0006 (3/15) | -0.0002±0.0001 (0/15) | +0.0000±0.0000 (13/15) | +0.0001±0.0000 (15/15) | -0.0001±0.0000 (1/15) | -0.0000±0.0000 (9/15) |
| logistic_regression | 0.9401±0.0025 | 0.9381±0.0026 | 0.9366±0.0035 | 0.9358±0.0026 | 0.9376±0.0026 | 0.9862±0.0019 | 0.9862±0.0018 | 0.9856±0.0019 | 0.9860±0.0012 | 0.9859±0.0012 | +0.0020±0.0005 (15/15) | +0.0015±0.0033 (11/15) | +0.0008±0.0029 (12/15) | -0.0018±0.0003 (0/15) | +0.0000±0.0002 (9/15) | +0.0006±0.0014 (13/15) | -0.0004±0.0016 (10/15) | +0.0000±0.0001 (11/15) |
| naive_bayes | 0.9144±0.0050 | 0.9116±0.0058 | 0.9117±0.0043 | 0.9109±0.0050 | 0.9136±0.0046 | 0.9639±0.0044 | 0.9639±0.0044 | 0.9651±0.0037 | 0.9650±0.0027 | 0.9648±0.0027 | +0.0028±0.0011 (15/15) | -0.0001±0.0036 (8/15) | +0.0008±0.0047 (9/15) | -0.0027±0.0005 (0/15) | -0.0000±0.0003 (7/15) | -0.0012±0.0040 (9/15) | +0.0002±0.0033 (8/15) | +0.0001±0.0002 (10/15) |
| hybrid_combo | 0.9899±0.0010 | 0.9892±0.0011 | 0.9882±0.0012 | 0.9893±0.0009 | 0.9899±0.0009 | 0.9994±0.0001 | 0.9994±0.0001 | 0.9992±0.0001 | 0.9993±0.0001 | 0.9993±0.0001 | +0.0007±0.0001 (15/15) | +0.0009±0.0014 (11/15) | -0.0011±0.0010 (2/15) | -0.0006±0.0002 (0/15) | +0.0000±0.0000 (14/15) | +0.0003±0.0001 (15/15) | -0.0001±0.0001 (4/15) | -0.0000±0.0000 (8/15) |
| hybrid_proba_avg | 0.9952±0.0010 | 0.9950±0.0011 | 0.9936±0.0006 | 0.9937±0.0008 | 0.9938±0.0008 | 0.9994±0.0001 | 0.9994±0.0001 | 0.9992±0.0001 | 0.9993±0.0001 | 0.9993±0.0001 | +0.0002±0.0001 (13/15) | +0.0014±0.0012 (14/15) | -0.0001±0.0004 (6/15) | -0.0002±0.0001 (0/15) | +0.0000±0.0000 (14/15) | +0.0003±0.0001 (15/15) | -0.0001±0.0001 (4/15) | -0.0000±0.0000 (8/15) |
| mlp | 0.9886±0.0005 | 0.9880±0.0007 | 0.9824±0.0041 | 0.9868±0.0004 | 0.9873±0.0003 | 0.9990±0.0002 | 0.9990±0.0002 | 0.9984±0.0006 | 0.9988±0.0002 | 0.9988±0.0002 | +0.0006±0.0002 (5/5) | +0.0057±0.0034 (5/5) | -0.0044±0.0037 (0/5) | -0.0005±0.0002 (0/5) | +0.0000±0.0000 (4/5) | +0.0007±0.0007 (5/5) | -0.0004±0.0006 (1/5) | -0.0000±0.0000 (2/5) |

#### UNSW-NB15

| model | f1 L*(V_all) | f1 L*(V_real) | f1 H1 | f1 H0 | f1 H0(P) | roc_auc L*(V_all) | roc_auc L*(V_real) | roc_auc H1 | roc_auc H0 | roc_auc H0(P) | D_synth f1 | D_leak f1 | D_bal f1 | D_prev f1 | D_synth roc_auc | D_leak roc_auc | D_bal roc_auc | D_prev roc_auc |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| knn | 0.9392±0.0029 | 0.9078±0.0048 | 0.8980±0.0041 | 0.8873±0.0052 | 0.9040±0.0048 | 0.9814±0.0011 | 0.9771±0.0016 | 0.9713±0.0021 | 0.9668±0.0027 | 0.9671±0.0027 | +0.0314±0.0022 (15/15) | +0.0099±0.0040 (15/15) | +0.0106±0.0062 (14/15) | -0.0167±0.0012 (0/15) | +0.0043±0.0007 (15/15) | +0.0059±0.0015 (15/15) | +0.0044±0.0032 (13/15) | -0.0003±0.0006 (4/15) |
| decision_tree | 0.9555±0.0026 | 0.9270±0.0046 | 0.9197±0.0035 | 0.9210±0.0029 | 0.9366±0.0027 | 0.9559±0.0026 | 0.9450±0.0036 | 0.9384±0.0031 | 0.9384±0.0024 | 0.9382±0.0025 | +0.0285±0.0021 (15/15) | +0.0074±0.0030 (15/15) | -0.0013±0.0038 (3/15) | -0.0156±0.0011 (0/15) | +0.0110±0.0014 (15/15) | +0.0066±0.0026 (15/15) | +0.0000±0.0031 (4/15) | +0.0001±0.0009 (11/15) |
| random_forest | 0.9711±0.0019 | 0.9498±0.0032 | 0.9445±0.0023 | 0.9454±0.0022 | 0.9548±0.0023 | 0.9959±0.0005 | 0.9936±0.0007 | 0.9920±0.0005 | 0.9921±0.0005 | 0.9922±0.0006 | +0.0212±0.0013 (15/15) | +0.0053±0.0022 (15/15) | -0.0009±0.0016 (4/15) | -0.0094±0.0008 (0/15) | +0.0024±0.0002 (15/15) | +0.0016±0.0005 (15/15) | -0.0001±0.0002 (4/15) | -0.0000±0.0003 (7/15) |
| xgboost | 0.9741±0.0012 | 0.9541±0.0022 | 0.9503±0.0018 | 0.9526±0.0021 | 0.9608±0.0020 | 0.9971±0.0003 | 0.9951±0.0005 | 0.9940±0.0003 | 0.9944±0.0004 | 0.9945±0.0003 | +0.0200±0.0011 (15/15) | +0.0038±0.0017 (15/15) | -0.0024±0.0016 (2/15) | -0.0082±0.0010 (0/15) | +0.0020±0.0002 (15/15) | +0.0011±0.0003 (15/15) | -0.0004±0.0002 (0/15) | -0.0001±0.0002 (6/15) |
| logistic_regression | 0.8773±0.0024 | 0.8129±0.0040 | 0.8032±0.0037 | 0.8241±0.0072 | 0.8533±0.0071 | 0.9535±0.0015 | 0.9491±0.0020 | 0.9423±0.0021 | 0.9440±0.0032 | 0.9443±0.0035 | +0.0644±0.0024 (15/15) | +0.0098±0.0027 (15/15) | -0.0210±0.0074 (0/15) | -0.0291±0.0022 (0/15) | +0.0044±0.0011 (15/15) | +0.0068±0.0012 (15/15) | -0.0016±0.0023 (2/15) | -0.0003±0.0014 (5/15) |
| naive_bayes | 0.6316±0.0107 | 0.5892±0.0070 | 0.5799±0.0220 | 0.5475±0.0755 | 0.5926±0.0904 | 0.8197±0.0028 | 0.8213±0.0025 | 0.8004±0.0028 | 0.8022±0.0036 | 0.8036±0.0040 | +0.0424±0.0066 (15/15) | +0.0092±0.0187 (12/15) | +0.0325±0.0808 (10/15) | -0.0451±0.0152 (0/15) | -0.0016±0.0015 (2/15) | +0.0209±0.0022 (15/15) | -0.0017±0.0039 (6/15) | -0.0015±0.0022 (5/15) |
| hybrid_combo | 0.9234±0.0069 | 0.8666±0.0115 | 0.8564±0.0146 | 0.9162±0.0057 | 0.9439±0.0037 | 0.9952±0.0004 | 0.9922±0.0007 | 0.9906±0.0004 | 0.9910±0.0006 | 0.9912±0.0007 | +0.0568±0.0046 (15/15) | +0.0102±0.0115 (12/15) | -0.0598±0.0171 (0/15) | -0.0277±0.0029 (0/15) | +0.0030±0.0002 (15/15) | +0.0016±0.0006 (15/15) | -0.0004±0.0005 (2/15) | -0.0001±0.0004 (5/15) |
| hybrid_proba_avg | 0.9704±0.0019 | 0.9468±0.0035 | 0.9417±0.0028 | 0.9452±0.0027 | 0.9553±0.0019 | 0.9952±0.0004 | 0.9922±0.0007 | 0.9906±0.0004 | 0.9910±0.0006 | 0.9912±0.0007 | +0.0236±0.0016 (15/15) | +0.0051±0.0038 (14/15) | -0.0035±0.0029 (2/15) | -0.0101±0.0011 (0/15) | +0.0030±0.0002 (15/15) | +0.0016±0.0006 (15/15) | -0.0004±0.0005 (2/15) | -0.0001±0.0004 (5/15) |
| mlp | 0.9548±0.0021 | 0.9311±0.0035 | 0.9268±0.0023 | 0.9258±0.0034 | 0.9398±0.0039 | 0.9926±0.0004 | 0.9905±0.0004 | 0.9882±0.0006 | 0.9881±0.0005 | 0.9883±0.0004 | +0.0237±0.0020 (5/5) | +0.0043±0.0031 (5/5) | +0.0009±0.0034 (4/5) | -0.0140±0.0017 (0/5) | +0.0022±0.0001 (5/5) | +0.0023±0.0007 (5/5) | +0.0000±0.0004 (2/5) | -0.0001±0.0005 (2/5) |

#### CIC-IDS2017

| model | f1 L*(V_all) | f1 L*(V_real) | f1 H1 | f1 H0 | f1 H0(P) | roc_auc L*(V_all) | roc_auc L*(V_real) | roc_auc H1 | roc_auc H0 | roc_auc H0(P) | D_synth f1 | D_leak f1 | D_bal f1 | D_prev f1 | D_synth roc_auc | D_leak roc_auc | D_bal roc_auc | D_prev roc_auc |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| knn | 0.9913±0.0017 | 0.9682±0.0059 | 0.9592±0.0066 | 0.9593±0.0072 | 0.9759±0.0047 | 0.9969±0.0010 | 0.9966±0.0013 | 0.9936±0.0016 | 0.9947±0.0016 | 0.9947±0.0016 | +0.0231±0.0043 (15/15) | +0.0090±0.0019 (15/15) | -0.0000±0.0031 (9/15) | -0.0166±0.0029 (0/15) | +0.0003±0.0004 (12/15) | +0.0030±0.0008 (15/15) | -0.0010±0.0007 (1/15) | -0.0000±0.0004 (7/15) |
| decision_tree | 0.9979±0.0004 | 0.9938±0.0015 | 0.9918±0.0013 | 0.9926±0.0018 | 0.9954±0.0017 | 0.9979±0.0004 | 0.9972±0.0009 | 0.9959±0.0009 | 0.9955±0.0014 | 0.9954±0.0017 | +0.0041±0.0011 (15/15) | +0.0020±0.0018 (13/15) | -0.0008±0.0020 (6/15) | -0.0028±0.0009 (0/15) | +0.0006±0.0006 (13/15) | +0.0013±0.0013 (13/15) | +0.0004±0.0011 (9/15) | +0.0001±0.0005 (8/15) |
| random_forest | 0.9991±0.0003 | 0.9973±0.0009 | 0.9945±0.0013 | 0.9939±0.0013 | 0.9955±0.0012 | 0.9999±0.0001 | 0.9999±0.0001 | 0.9998±0.0002 | 0.9998±0.0001 | 0.9998±0.0002 | +0.0019±0.0006 (15/15) | +0.0028±0.0008 (15/15) | +0.0006±0.0009 (11/15) | -0.0016±0.0006 (0/15) | +0.0000±0.0001 (15/15) | +0.0001±0.0001 (15/15) | -0.0001±0.0001 (4/15) | -0.0000±0.0001 (6/15) |
| xgboost | 0.9993±0.0002 | 0.9975±0.0006 | 0.9958±0.0011 | 0.9965±0.0010 | 0.9980±0.0007 | 0.9999±0.0000 | 0.9999±0.0001 | 0.9998±0.0002 | 0.9999±0.0001 | 0.9999±0.0002 | +0.0019±0.0005 (15/15) | +0.0016±0.0008 (15/15) | -0.0007±0.0007 (5/15) | -0.0015±0.0006 (0/15) | +0.0000±0.0001 (15/15) | +0.0001±0.0001 (14/15) | -0.0001±0.0001 (3/15) | -0.0000±0.0001 (6/15) |
| logistic_regression | 0.9274±0.0070 | 0.7903±0.0242 | 0.7872±0.0181 | 0.8003±0.0242 | 0.8506±0.0221 | 0.9745±0.0038 | 0.9743±0.0041 | 0.9733±0.0039 | 0.9707±0.0036 | 0.9706±0.0036 | +0.1372±0.0200 (15/15) | +0.0031±0.0122 (12/15) | -0.0131±0.0320 (2/15) | -0.0504±0.0050 (0/15) | +0.0002±0.0008 (8/15) | +0.0010±0.0011 (12/15) | +0.0026±0.0038 (11/15) | +0.0001±0.0011 (8/15) |
| naive_bayes | 0.8465±0.0118 | 0.5700±0.0309 | 0.5790±0.0317 | 0.5717±0.0551 | 0.8395±0.0211 | 0.9238±0.0096 | 0.9232±0.0091 | 0.9234±0.0074 | 0.9132±0.0106 | 0.9124±0.0112 | +0.2765±0.0194 (15/15) | -0.0090±0.0238 (6/15) | +0.0073±0.0384 (9/15) | -0.2678±0.0357 (0/15) | +0.0006±0.0022 (7/15) | -0.0001±0.0047 (8/15) | +0.0102±0.0062 (14/15) | +0.0008±0.0038 (10/15) |
| hybrid_combo | 0.9642±0.0079 | 0.8588±0.0288 | 0.8584±0.0269 | 0.9940±0.0046 | 0.9969±0.0025 | 0.9999±0.0001 | 0.9998±0.0001 | 0.9995±0.0002 | 0.9995±0.0004 | 0.9995±0.0004 | +0.1053±0.0209 (15/15) | +0.0005±0.0167 (9/15) | -0.1357±0.0279 (0/15) | -0.0028±0.0022 (0/15) | +0.0001±0.0001 (14/15) | +0.0003±0.0002 (15/15) | -0.0000±0.0004 (4/15) | +0.0000±0.0001 (7/15) |
| hybrid_proba_avg | 0.9992±0.0003 | 0.9970±0.0010 | 0.9953±0.0011 | 0.9938±0.0048 | 0.9958±0.0030 | 0.9999±0.0001 | 0.9998±0.0001 | 0.9995±0.0002 | 0.9995±0.0004 | 0.9995±0.0004 | +0.0022±0.0007 (15/15) | +0.0017±0.0008 (14/15) | +0.0015±0.0050 (8/15) | -0.0020±0.0019 (0/15) | +0.0001±0.0001 (14/15) | +0.0003±0.0002 (15/15) | -0.0000±0.0004 (4/15) | +0.0000±0.0001 (7/15) |
| mlp | 0.9867±0.0076 | 0.9541±0.0232 | 0.9521±0.0181 | 0.9379±0.0180 | 0.9634±0.0133 | 0.9983±0.0017 | 0.9982±0.0018 | 0.9979±0.0016 | 0.9963±0.0015 | 0.9965±0.0013 | +0.0326±0.0156 (5/5) | +0.0020±0.0181 (3/5) | +0.0142±0.0232 (3/5) | -0.0255±0.0084 (0/5) | +0.0001±0.0001 (4/5) | +0.0002±0.0016 (4/5) | +0.0016±0.0016 (4/5) | -0.0002±0.0002 (1/5) |

#### CSE-CIC-IDS2018

| model | f1 L*(V_all) | f1 L*(V_real) | f1 H1 | f1 H0 | f1 H0(P) | roc_auc L*(V_all) | roc_auc L*(V_real) | roc_auc H1 | roc_auc H0 | roc_auc H0(P) | D_synth f1 | D_leak f1 | D_bal f1 | D_prev f1 | D_synth roc_auc | D_leak roc_auc | D_bal roc_auc | D_prev roc_auc |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| knn | 0.9803±0.0016 | 0.9542±0.0039 | 0.9374±0.0054 | 0.9554±0.0055 | 0.9610±0.0050 | 0.9924±0.0008 | 0.9873±0.0025 | 0.9702±0.0045 | 0.9705±0.0043 | 0.9703±0.0045 | +0.0261±0.0034 (15/15) | +0.0169±0.0052 (15/15) | -0.0181±0.0041 (0/15) | -0.0055±0.0016 (0/15) | +0.0051±0.0022 (15/15) | +0.0171±0.0034 (15/15) | -0.0003±0.0012 (7/15) | +0.0001±0.0007 (6/15) |
| decision_tree | 0.9828±0.0024 | 0.9373±0.0075 | 0.9165±0.0061 | 0.9294±0.0049 | 0.9596±0.0054 | 0.9829±0.0024 | 0.9754±0.0028 | 0.9598±0.0039 | 0.9606±0.0043 | 0.9608±0.0052 | +0.0455±0.0056 (15/15) | +0.0207±0.0055 (15/15) | -0.0129±0.0060 (0/15) | -0.0302±0.0043 (0/15) | +0.0075±0.0027 (15/15) | +0.0156±0.0021 (15/15) | -0.0008±0.0021 (5/15) | -0.0002±0.0015 (6/15) |
| random_forest | 0.9875±0.0013 | 0.9708±0.0031 | 0.9510±0.0037 | 0.9576±0.0051 | 0.9633±0.0050 | 0.9982±0.0004 | 0.9938±0.0018 | 0.9765±0.0037 | 0.9769±0.0039 | 0.9769±0.0041 | +0.0167±0.0028 (15/15) | +0.0198±0.0033 (15/15) | -0.0066±0.0024 (0/15) | -0.0056±0.0017 (0/15) | +0.0045±0.0015 (15/15) | +0.0172±0.0034 (15/15) | -0.0004±0.0022 (6/15) | +0.0001±0.0005 (7/15) |
| xgboost | 0.9893±0.0016 | 0.9684±0.0042 | 0.9535±0.0045 | 0.9609±0.0048 | 0.9640±0.0049 | 0.9982±0.0003 | 0.9930±0.0016 | 0.9784±0.0038 | 0.9792±0.0031 | 0.9793±0.0032 | +0.0209±0.0036 (15/15) | +0.0149±0.0032 (15/15) | -0.0074±0.0042 (1/15) | -0.0031±0.0018 (0/15) | +0.0052±0.0014 (15/15) | +0.0147±0.0031 (15/15) | -0.0009±0.0019 (5/15) | -0.0000±0.0006 (7/15) |
| logistic_regression | 0.8856±0.0261 | 0.6675±0.0544 | 0.6683±0.0482 | 0.7716±0.0282 | 0.8131±0.0125 | 0.9478±0.0066 | 0.9479±0.0067 | 0.9405±0.0070 | 0.9391±0.0054 | 0.9386±0.0061 | +0.2181±0.0286 (15/15) | -0.0009±0.0364 (10/15) | -0.1033±0.0697 (3/15) | -0.0415±0.0215 (0/15) | -0.0001±0.0035 (8/15) | +0.0074±0.0047 (13/15) | +0.0014±0.0032 (10/15) | +0.0005±0.0023 (8/15) |
| naive_bayes | 0.8794±0.0058 | 0.5983±0.0135 | 0.5890±0.0126 | 0.5839±0.0415 | 0.8676±0.0173 | 0.9060±0.0079 | 0.9062±0.0090 | 0.8973±0.0085 | 0.8960±0.0074 | 0.8956±0.0093 | +0.2812±0.0084 (15/15) | +0.0092±0.0132 (15/15) | +0.0051±0.0436 (3/15) | -0.2837±0.0264 (0/15) | -0.0002±0.0050 (8/15) | +0.0089±0.0036 (15/15) | +0.0013±0.0027 (8/15) | +0.0004±0.0048 (9/15) |
| hybrid_combo | 0.9698±0.0023 | 0.8608±0.0093 | 0.8505±0.0107 | 0.9461±0.0061 | 0.9620±0.0051 | 0.9950±0.0008 | 0.9839±0.0038 | 0.9702±0.0051 | 0.9713±0.0052 | 0.9714±0.0053 | +0.1090±0.0073 (15/15) | +0.0103±0.0066 (14/15) | -0.0956±0.0098 (0/15) | -0.0159±0.0037 (0/15) | +0.0112±0.0033 (15/15) | +0.0137±0.0033 (15/15) | -0.0011±0.0017 (4/15) | -0.0001±0.0005 (8/15) |
| hybrid_proba_avg | 0.9864±0.0016 | 0.9676±0.0049 | 0.9538±0.0045 | 0.9607±0.0052 | 0.9628±0.0051 | 0.9950±0.0008 | 0.9839±0.0038 | 0.9702±0.0051 | 0.9713±0.0052 | 0.9714±0.0053 | +0.0188±0.0040 (15/15) | +0.0139±0.0032 (15/15) | -0.0069±0.0035 (0/15) | -0.0021±0.0011 (0/15) | +0.0112±0.0033 (15/15) | +0.0137±0.0033 (15/15) | -0.0011±0.0017 (4/15) | -0.0001±0.0005 (8/15) |
| mlp | 0.9793±0.0010 | 0.9581±0.0021 | 0.9452±0.0057 | 0.9540±0.0050 | 0.9583±0.0039 | 0.9934±0.0009 | 0.9895±0.0014 | 0.9744±0.0033 | 0.9743±0.0022 | 0.9748±0.0020 | +0.0212±0.0027 (5/5) | +0.0130±0.0065 (5/5) | -0.0089±0.0072 (0/5) | -0.0043±0.0024 (0/5) | +0.0039±0.0011 (5/5) | +0.0151±0.0026 (5/5) | +0.0001±0.0022 (3/5) | -0.0005±0.0005 (0/5) |

### Prevalence sanity check (DEV-33 item 6)

Maximum over models and units of |natural - P|, per dataset (H0, H1 and L*(V_real) vs V_real_P pooled; details in `m6b_prevalence_sanity.csv`): recall 0.0000 everywhere **by construction** (every positive row is kept in P, the positive class being the minority), specificity 0.0018 / 0.0124 / 0.0186 / 0.0188, balanced accuracy 0.0009 / 0.0062 / 0.0093 / 0.0094, `roc_auc` 0.0006 / 0.0066 / 0.0109 / 0.0093 (NSL-KDD / UNSW-NB15 / CIC-IDS2017 / CSE-CIC-IDS2018). The largest cases are `naive_bayes` and `logistic_regression` units; the majority-class subsample is the only source of the difference.

### Dst Port / Destination Port ablation (CIC-IDS2017 and CSE-CIC-IDS2018 only; with minus without)

NSL-KDD and UNSW-NB15 have no port-number column in the model matrix (checked on S2: their only "port" names are aggregate rates and counts, DEV-33 Am. 1), so the ablation is not run for them. Mean over the 9 models of the per-model mean difference (it is dominated by the weak models: `naive_bayes`, `logistic_regression`, `hybrid_combo`; the per-model values are in `m6b_ablation_with_minus_without.csv`):

**CIC-IDS2017 (`Destination Port`)**

```
H0/natural: mean over 9 models, f1 +0.0009, roc_auc +0.0002
H0/P: mean over 9 models, f1 +0.0012, roc_auc +0.0002
L/all: mean over 9 models, f1 +0.0019, roc_auc -0.0001
L/real: mean over 9 models, f1 +0.0039, roc_auc -0.0002
L/real_P: mean over 9 models, f1 +0.0019, roc_auc -0.0002
```

**CSE-CIC-IDS2018 (`Dst Port`)**

```
H0/natural: mean over 9 models, f1 +0.0133, roc_auc +0.0071
H0/P: mean over 9 models, f1 +0.0061, roc_auc +0.0071
L/all: mean over 9 models, f1 +0.0118, roc_auc +0.0066
L/real: mean over 9 models, f1 +0.0307, roc_auc +0.0071
L/real_P: mean over 9 models, f1 +0.0123, roc_auc +0.0071
```

Per-model F1 (with minus without, H0 natural): CIC-IDS2017 `random_forest` +0.0019 (15/15 units above zero), `xgboost` +0.0012 (14/15), `hybrid_proba_avg` -0.0002, `hybrid_combo` -0.0001, `knn` -0.0147 (0/15), `naive_bayes` +0.0295 (11/15), `logistic_regression` -0.0211 (1/15); CSE `random_forest` +0.0032 (12/15), `xgboost` +0.0023 (12/15), `naive_bayes` +0.0900 (14/15), `hybrid_combo` +0.0120 (15/15). `roc_auc` of `random_forest` and `xgboost` changes by less than 0.001 in every arm/view cell on both datasets (largest +0.0009, CSE `xgboost`). New MI top 10 (H0, seed 0, fold 0, the M5 convention). CIC-IDS2017 with the port: `Total Length of Fwd Packets`, `Init_Win_bytes_backward`, `Bwd Packet Length Max`, `Destination Port` (4th), `Init_Win_bytes_forward`, `Fwd Packet Length Max`, `Flow Bytes/s`, `Fwd Header Length`, `Flow Duration`, `Bwd Packets/s`; without it the same list minus `Destination Port`, with `Fwd IAT Mean` entering at 10th. CSE-CIC-IDS2018 with the port: `Init Fwd Win Byts`, `Dst Port` (2nd), `Fwd Pkt Len Max`, `Fwd Pkt Len Mean`, `Bwd Pkt Len Mean`, `Bwd Pkt Len Max`, `Tot Bwd Pkts`, `Flow Duration`, `Init Bwd Win Byts`, `Flow Pkts/s`; without it: `Init Fwd Win Byts`, `Fwd Pkt Len Mean`, `Bwd Pkt Len Mean`, `Fwd Pkt Len Max`, `Bwd Pkt Len Max`, `Tot Bwd Pkts`, `Flow Duration`, `Init Bwd Win Byts`, `Flow Pkts/s`, `Bwd Pkts/s`. The aggregate over all 15 fits (`m6b_mi_top10_h0.csv`) is a different, presence-weighted view and is kept next to it. Note: in the M5 `paper_mode` runs `Destination Port` ranked 1st by MI on the balanced train split; on the unbalanced train folds of H0 it ranks 4th, so the two ranks are not the same quantity.

**Single-feature check (`H0`, the port column alone, no selection step, units = 15):** a model on the port alone is far from chance on both datasets:

**CIC-IDS2017 `Destination Port` alone**

| model | view | f1 | prec | rec | tnr | bacc | roc_auc | pr_auc |
|---|---|---|---|---|---|---|---|---|
| decision_tree | P | 0.8805±0.0051 | 0.8695±0.0063 | 0.8919±0.0074 | 0.8661±0.0074 | 0.8790±0.0051 | 0.9107±0.0066 | 0.8657±0.0077 |
| decision_tree | natural | 0.7189±0.0050 | 0.6021±0.0058 | 0.8919±0.0074 | 0.8672±0.0033 | 0.8795±0.0037 | 0.9114±0.0045 | 0.6020±0.0086 |
| xgboost | P | 0.8774±0.0054 | 0.8677±0.0064 | 0.8874±0.0072 | 0.8646±0.0073 | 0.8760±0.0055 | 0.9234±0.0039 | 0.8718±0.0067 |
| xgboost | natural | 0.7148±0.0052 | 0.5985±0.0053 | 0.8874±0.0072 | 0.8658±0.0027 | 0.8766±0.0039 | 0.9242±0.0022 | 0.6083±0.0085 |

**CSE-CIC-IDS2018 `Dst Port` alone**

| model | view | f1 | prec | rec | tnr | bacc | roc_auc | pr_auc |
|---|---|---|---|---|---|---|---|---|
| decision_tree | P | 0.9108±0.0075 | 0.8895±0.0082 | 0.9331±0.0099 | 0.8841±0.0092 | 0.9086±0.0076 | 0.9158±0.0084 | 0.8828±0.0108 |
| decision_tree | natural | 0.7160±0.0059 | 0.5809±0.0072 | 0.9331±0.0099 | 0.8840±0.0038 | 0.9086±0.0045 | 0.9158±0.0044 | 0.5978±0.0110 |
| xgboost | P | 0.9107±0.0066 | 0.8915±0.0076 | 0.9309±0.0093 | 0.8867±0.0088 | 0.9088±0.0066 | 0.9240±0.0053 | 0.8924±0.0069 |
| xgboost | natural | 0.7189±0.0057 | 0.5856±0.0075 | 0.9309±0.0093 | 0.8865±0.0039 | 0.9087±0.0041 | 0.9241±0.0029 | 0.6265±0.0093 |

Recall = 0.8919 / 0.8874 (CIC-IDS2017 `decision_tree` / `xgboost`) and 0.9331 / 0.9309 (CSE) with specificity 0.8672 / 0.8658 and 0.8840 / 0.8865 on the natural view; `roc_auc` 0.9114 / 0.9242 and 0.9158 / 0.9241. F1 is 0.71-0.72 on the natural view and 0.88-0.91 on P (F1 depends on prevalence; recall and specificity do not). Whether this is a testbed artefact is not tested here (DEV-08's argument stays an argument).

### Hybrid-variant comparison (existing `paper_mode` logs, seeds 0-2; DEV-33 item 9)

| dataset | paper F1 | combo F1 | combo gap | proba_avg F1 | proba_avg gap | closer | paper rec>prec | combo rec>prec | proba_avg rec>prec |
|---|---|---|---|---|---|---|---|---|---|
| nsl_kdd | 0.9918 | 0.9891 | 0.0027 | 0.9953 | 0.0035 | hybrid_combo | no | yes | no |
| unsw_nb15 | 0.9744 | 0.9236 | 0.0508 | 0.9684 | 0.0060 | hybrid_proba_avg | yes | yes | yes |
| cic_ids2017 | 0.9991 | 0.9660 | 0.0331 | 0.9993 | 0.0002 | hybrid_proba_avg | yes | yes | yes |
| cse_cic_ids2018 | 0.9890 | 0.9697 | 0.0193 | 0.9858 | 0.0032 | hybrid_proba_avg | no | yes | no |

Count of datasets where each variant's mean F1 is closer to the paper's hybrid F1: `hybrid_proba_avg` 3 (UNSW-NB15, CIC-IDS2017, CSE-CIC-IDS2018), `hybrid_combo` 1 (NSL-KDD), ties 0. Recall above precision: the paper's hybrid row has it on UNSW-NB15 and CIC-IDS2017 and not on NSL-KDD and CSE-CIC-IDS2018; `hybrid_combo` has it on all four (consistent with an OR of two estimators raising positives), `hybrid_proba_avg` on the same two datasets as the paper's row. Only what the numbers show; no statement about what the paper used.

### H0 / H1 cross-check against the M5 arms U / B (fold seed 0, per fold, nine models; `m6b_crosscheck_vs_m5.csv`)

Largest absolute difference over folds, models and the six metrics F1, precision, recall, specificity, `roc_auc`, `pr_auc`: **exactly 0.000000 on UNSW-NB15, CIC-IDS2017 and CSE-CIC-IDS2018** for both pairs (same platform, ada; fold sizes and class counts equal), and **0.0025 (H0 vs arm U, `mlp` recall, fold 3) and 0.0012 (H1 vs arm B, `mlp` precision, fold 2) on NSL-KDD**, whose M5 arms ran on the Mac (platform / library difference, DEV-30 Am. 1; `mlp` is the largest, the other models stay at or below 0.0009). No count mismatch in any fold.

### Resample counts vs the earlier `paper_mode` logs (`m6b_resample_vs_m5_paper_mode.csv`)

Equal in all six cases whose M5 run was on ada (CIC-IDS2017, CSE-CIC-IDS2018: S3 size, created synthetic rows, Tomek links) and **not equal on the Mac-run NSL-KDD seed 1 (61,368 vs 61,370 rows, links 130 vs 129) and UNSW-NB15 seeds 0-2 (S3 off by 4, 8, 8 rows)**; the created synthetic count equals in all twelve cases; the same plan run on the Mac reproduces the M5 counts exactly (DEV-33 Am. 1). Not hidden, not re-run.

### NOT RUN

None: 18 units, 9 models (`mlp` at fold seed 0 only), every arm and fold produced metrics (`results/analysis/m6b_not_run.csv` is empty). Models excluded by design (not NOT RUN): `svm`, `kernel_svm`, `cnn`, `ann`, `gradient_boosting`, `adaboost`.

### Wall time and where it ran

All on ada (Slurm, partition u22, 2 CPUs / 8 GiB per job, two jobs at a time), Linux x86-64, Python 3.12.15; elapsed 14:27 to 16:59 IST on 2026-10-06 (2 h 32 min): CIC-IDS2017 job 1 h 27 min, CSE-CIC-IDS2018 49 min, NSL-KDD 44 min, UNSW-NB15 1 h 5 min; summed unit times 5,055 / 2,438 / 2,564 / 3,813 s = 13,869 s (`m6b_wall_seconds.csv`). The seed-0 units are the longest (they include `mlp`).

### Dead ends and things that went differently from the plan

- **Resample counts differ across platforms** (see above): the pre-registered check was written as exact equality; it holds on the same platform only. Found at the counts-only check, before any metric (DEV-33 Am. 1).
- **The aggregate "MI top 10" first built (mean MI over the fits where a column survived Pearson) can rank a column first that survived in 1 of 15 fits** (`Total Length of Bwd Packets`, CIC-IDS2017; `Fwd Header Len`, CSE): added the single-fit top 10 (seed 0, fold 0, the M5 convention) as the headline and kept the aggregate with its presence counts. This is report code only; the run logs hold the full ranking per fit.
- **`recall` in the prevalence sanity check is 0 by construction**, so that check is informative for specificity, balanced accuracy and `roc_auc` only.
- The brief's "53,456-row" UNSW frame is the frozen config's 53,475 (DEV-33 item 1).
- Report tooling (`bench/m6b_report.py`, `scripts/report_m6b.py`) gained the single-fit MI top 10 and the ablation RESULTS lines **after** the runs; they read the logs only, so nothing measured changed (commit C).

## Numbers

Appended to `RESULTS.md` under "M6b honest-mode analyses (DEV-33)": 312 lines from `scripts/report_m6b.py --append-results` (one per dataset / variant / arm / model with all views, one decomposition line per model, prevalence sanity, wall times, H0/H1 cross-checks, hybrid comparison) plus 28 ablation with-minus-without lines (`--append-part ablation_diffs`); 340 in all. The M6b run ids are `m6b_<dataset>_<variant>_seed<s>_<hash>` (18 logs).

## Deviations opened or changed

DEV-33 (opened before any code; Amendment 1 after the counts-only check; Outcome after the runs); DEV-08 amendment (pointer to DEV-33).

---

## Handover

**State after:** the honest-minus-`paper_mode` contrast is decomposed into measured, paired parts on all four datasets (DEV-33; 18 logs, `results/analysis/`, `RESULTS.md` M6b block); the `Dst Port` ablation and the port-alone check are done for the two datasets that have a port column; the hybrid-variant comparison is done from the M5 logs; 655 tests, `make lint` clean; tree clean after commit C.

**Next task:** M7 (see `PROJECT_STATE.md` "Next task"): build `bench/emit.py` and emit the Tables 7-11 equivalents and the log-ready figures (3-9, 11, 13, 16, 17, 19, 21, 23, 27) from the existing logs, then (separate sessions) `eval/roc.py` + a logged `paper_mode` re-run for the ROC figures, and `features/` SHAP for Figs 25-26.

**New blockers:** none.

**Questions opened / closed:** none opened; Q4 unchanged.

## Checklist

- [x] Start-of-session tree and .git lock check recorded; no out-of-band changes
- [x] `PROJECT_STATE.md` rewritten (not appended) and still under 200 lines (170)
- [x] `RESULTS.md` appended (340 M6b lines, one per measured cell group, see Numbers)
- [x] `docs/ROADMAP.md` boxes ticked (new M6b heading)
- [x] `docs/DEVIATIONS.md` updated (DEV-33 Outcome, Am. 1; DEV-08 amendment)
- [x] Committed, message explains *why*
