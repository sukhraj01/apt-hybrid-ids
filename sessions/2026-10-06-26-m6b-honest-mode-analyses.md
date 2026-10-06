# Session 2026-10-06-26 — M6b: honest-mode analyses (leakage decomposition, prevalence-matched evaluation, Dst Port ablation, hybrid-variant comparison)

**Milestone:** M6b of ROADMAP (new heading; the existing "M6" is the already-built deep-learning baselines) · **Files read at start:** CLAUDE.md, PROJECT_STATE.md, DEV-23, DEV-24, DEV-25, DEV-29, DEV-30 (+ Am. 1), DEV-31, DEV-32, `sessions/2026-10-05-25-m5d-cse-cic-ids2018-run.md`, `src/apt_ids/bench/{harness,study,cli,guard,loaders,runlog}.py`, `src/apt_ids/{balance/smote_tomek,split/splitters,eval/metrics,eval/run_classifier}.py`, the four `configs/*_m5.yaml`, `scripts/run_cic_ids2017.py`, `tests/unit/bench_fixtures.py` · **Duration:** _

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

### Decisions made in-session (rule 5; none changes the registered design)

1. **UNSW frame = the frozen config's 53,475 rows**, not the brief's "53,456" (DEV-30 item 2 already records the 19-row difference: 53,456 is the variant `A1(K1)`); stated in DEV-33 item 1.
2. **Synthetic marking** through `tomek_.sample_indices_` (the brief's second option) with a run-time exactness check, because it reproduces `smote_tomek`'s rows and order by construction.
3. **NSL-KDD raw files copied to ada** (SHA-256 equal to the Mac files and the provenance record) so every M6b run is on ada.
4. **Counts-only check** run on ada for all four datasets (jobs 9733-9736), plus two Mac re-runs, before the freeze; no metric was computed. Outcome in DEV-33 Amendment 1: S3 / synthetic / links equal the M5 `paper_mode` logs exactly on the same platform (CIC-IDS2017, CSE on ada; NSL-KDD seed 1, UNSW seed 0 on the Mac) and differ by a few rows across platforms.
5. **Report-time outputs:** `balanced_accuracy` is logged under that name and `paper_auc` is not logged at all in M6b logs; units = (fold seed, fold) pairs, so a dataset's decomposition has 15 units per model (5 for `mlp`).
6. **ada job layout:** one job per dataset (all fold seeds, then the ablation variant for CIC-IDS2017 / CSE), template `~/m6b_run.sbatch` (data SHA-256 check for the two big datasets, unit tests, run), `--out-dir ~/m6b_logs/<name>` and `--output ~/m6b_slurm_*` outside the clone.

## Findings

_(filled in at the end, dead ends included)_

## Numbers

_(appended to `RESULTS.md` when each run finishes)_

## Deviations opened or changed

DEV-33 (opened before any code).

---

## Handover

_(written last)_

## Checklist

- [x] Start-of-session tree and .git lock check recorded; no out-of-band changes
- [ ] `PROJECT_STATE.md` rewritten (not appended) and still under 200 lines
- [ ] `RESULTS.md` appended, one line per run
- [ ] `docs/ROADMAP.md` boxes ticked
- [ ] `docs/DEVIATIONS.md` updated (DEV-33)
- [ ] Committed, message explains *why*
