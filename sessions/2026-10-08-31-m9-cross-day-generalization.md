# Session 2026-10-08-31 — M9: cross-day generalization and repair study on CIC-IDS2017 (pre-registered)

**Milestone:** M9 of ROADMAP (new section; the old stretch "M9" is renamed, see Findings) · **Files read at start:** CLAUDE.md, PROJECT_STATE.md, docs/ROADMAP.md, DEV-21/28/29/33..37 (headings and bodies as needed), `src/apt_ids/{data/cic_ids2017,preprocess,models/{hybrid,registry},eval/metrics,bench/{harness,runlog,guard,ablation_cli,loaders}}`, `configs/{cic_ids2017_m5,m6b_analysis}.yaml`, the M8 session file, `sessions/_TEMPLATE.md` · **Duration:** _

---

## Start-of-session state (CLAUDE.md §2b rule 4)

`git status` (read-only form): clean, branch main, HEAD `d289ec2`. `ls -la .git | grep -i lock`: no output. Nothing out of place. ada reachable (`ssh ada`), clone `~/apt-ids-m5b`, data `~/apt-ids-data/cic_ids2017`.

## Brief

**Task:** Pre-register and run a cross-day generalization and repair study of the hybrid on the full CIC-IDS2017 (DEV-38), and report it as it comes out.

**Exit condition:** DEV-38 committed before any code; code + tests + lint green (existing 755 tests + new); counts-only check on ada recorded; nine unit logs from ada with `git.dirty` false; `results/analysis/m9_*.csv`, four figures, `RESULTS.md` lines, the FINDINGS section, ROADMAP ticks, PROJECT_STATE (<= 200 lines); hypotheses H-port / H-weight / H-threshold labelled exactly by the DEV-38 rules.

**Out of scope:** other datasets, SMOTETomek, tuning, extra arms or seeds, any evasion or traffic work (CLAUDE.md §2), frozen evidence scripts, `data_cic_ids2017.py --write-sidecar`, committing data or model artifacts, pushing.

**Prior context needed:** DEV-21 (loader), DEV-28/29 (metrics, flags), DEV-31 (CIC-IDS2017 frame), DEV-33 (port ablation), DEV-34 (curves), DEV-37 (docs).

---

## Prompts *(verbatim, in order, no summarizing)*

```
1.
SESSION: M9 — cross-day generalization and repair study on CIC-IDS2017 (pre-registered)

Read first, in order: CLAUDE.md (§1-§2b, §7), PROJECT_STATE.md, docs/ROADMAP.md, docs/PAPER_NOTES.md, DEV-21, DEV-23, DEV-29..DEV-36, the M5c, M6b, M7a, M7b session files (and the M8 session file if it exists), src/apt_ids/{data,preprocess,balance,split,models,eval,bench}, src/apt_ids/data/cic_ids2017.py. Log this prompt verbatim in a new sessions/ file per repo convention. Use the ROADMAP heading M9 (add it; tick under it).

DECISION RIGHTS: §2b rule 5 applies. Solve tactical problems yourself (memory, n_jobs, chunking, compute placement). Compute on ada (Python 3.12; logs and Slurm output outside the clone; tooling committed so git.dirty is false; disk guard on); only small files come back to the Mac. NAMING RULE: if an identifier named here does not exist in the repo, find its definition by description in the session files; only if it truly does not exist, stop for that one item and say exactly what is missing. Never invent a definition.

PART A — pre-registered design (DEV-38 first, committed BEFORE any code or real number)
Question: do the paper's hybrid and its pipeline generalise across days (unseen attack families), and do simple repairs help? Dataset: CIC-IDS2017 only (state this as a limitation).
Data: FULL data, no sampling (the 2% sample leaves rare families with near-zero rows): all eight MachineLearningCVE files via the loader, stateless row filters (dedupe key = feature_columns + binary label, NaN/inf drop). Day = a deterministic mapping from source_file stem (Monday; Tuesday; Wednesday; Thursday-Morning-WebAttacks and Thursday-Afternoon-Infilteration; Friday-Morning, Friday-Afternoon-PortScan, Friday-Afternoon-DDos). Test the mapping against the file list in DEV-21. Per-family labels come from the raw label column; the binary label is as elsewhere (BENIGN=0).
Splits (fixed, deterministic; only the model seed varies):
- X0 reference: one stratified random 70:30 split of the full cleaned frame, split seed = model seed (in-distribution reference).
- X1: train = Monday+Tuesday+Wednesday, test = Thursday+Friday.
- X2: train = Monday+Tuesday+Wednesday+Thursday, test = Friday.
Within the training rows of every split: ONE fixed stratified 80:20 partition (seeded) into fit rows and validation rows, identical for all arms; every arm trains on the fit rows only; the validation rows are used only by threshold arms. The test rows are never used for fitting, selection or thresholds.
Preprocessing (all fitted on the FIT rows only): Pearson>0.90 drop; MI top-30 estimated on a fixed seeded stratified 200,000-row subsample of the fit rows (document this: MI on the full fit set is too slow); StandardScaler. NO SMOTETomek anywhere in M9 (it is infeasible at this size and is not the question; state this).
Arms (all with the registered Algorithm-1 hyperparameters for the hybrid unless stated):
- A0: hybrid_combo as registered (OR rule at its default).
- A1: hybrid_proba_avg as registered (threshold 0.5).
- R1: A1 with class-weighted base models (RandomForest class_weight='balanced_subsample'; XGBoost scale_pos_weight = n_negative/n_positive on the fit rows); nothing else changed.
- R2: A1 with a validation-selected threshold: the lowest threshold whose FPR on the validation rows is <= 1%.
- R3: R1 + R2.
- D1: A1 with Dst Port removed from the feature set before any selection.
- References (context only): random_forest, xgboost, logistic_regression, decision_tree at registered defaults, default threshold.
Models svm family, knn, cnn, ann, mlp, gradient_boosting, adaboost and naive_bayes are excluded (cost / not the question; state it).
Seeds {0,1,2} for model randomness. Units for hypothesis tests = (split in {X1, X2}) x (seed) = 6 units; X0 gives 3 reference units.
Metrics per (arm, split, seed): ROC-AUC, PR-AUC, TPR at FPR=1% and at FPR=0.1% (threshold-free, from scores), F1 / precision / recall / realized FPR at the arm's operating threshold (0.5, the OR rule for A0, or the selected threshold), test prevalence, and per-family recall at the operating threshold (all test families, plus the training-seen / training-unseen flag per family). For A0 the scores are combo's predict_proba (flag as in DEV-28).
Hypotheses (closed set; nothing else may be labelled supported or not supported):
- H-gap (descriptive, no test): report A1's TPR@1%FPR on X1 and X2 against X0.
- H-port: D1 beats A1 on TPR@1%FPR. SUPPORTED iff mean paired difference >= +0.02 absolute AND the difference is positive in >= 5 of 6 units. Same rule on PR-AUC reported alongside.
- H-weight: R1 beats A1 on TPR@1%FPR AND on PR-AUC by the same rule.
- H-threshold: R2's realized test FPR lies within [0.5%, 2%] in >= 5 of 6 units (does a validation-day threshold transfer across days?). Report realized FPR and TPR for every unit.
- H-or: A0 vs A1 on F1 at the operating point, report only.
Any outcome is reported as it is. No variants added after seeing results; a negative result is a finished study.

PART B — code (commit A)
Day mapping and day-split helpers; the fit/validation partition helper; arm builders (class weights, threshold selector, Dst Port removal) with unit tests on synthetic data (leakage spies: fitted steps and threshold selection see only fit/validation rows; test rows never reach fit or threshold; deterministic splits; per-family metric computation; TPR@FPR computed on a hand case; day mapping test). Reuse eval/metrics.py as the only metrics call site; add TPR@FPR there. mypy strict, ruff clean, make lint clean, all existing tests (728) pass, new tests added.

PART C — spec freeze (commit B): DEV-38 (+ the run list, units, expected config hashes), the session file, tree clean, no real numbers. A counts-only plumbing check on ada is allowed (rows per day and per family after cleaning, train/validation/test sizes per split, prevalence; no metrics); report it in the session file.

PART D — run + records (commit C)
Run on ada (RF/XGB on millions of rows: use n_jobs sensibly and record it; seeds must remain reproducible). Write small CSVs under results/analysis/m9_*.csv (per unit metrics, per-family recall, the hypothesis table with the mean paired differences and the positive-unit counts), append RESULTS.md lines, add the figures (our own plots, same palette as M7a, small files): TPR@1%FPR by arm and split; per-family recall heatmap for A1 on X1/X2; realized FPR vs target for R2; ROC curves for A1 on X0/X1/X2. If docs/FINDINGS.md exists (M8), add a section "Cross-day generalization (M9)" generated from the CSVs with the evidence tags and the wording rule (does not reproduce / consistent with / under this construct); if M8 has not run, write the section into the session file and note it in PROJECT_STATE.md for M8 to pick up. Update ROADMAP ticks, DEV entries for in-session decisions, PROJECT_STATE.md (<=200 lines). Never commit data or model artifacts; no personal data or tokenised URLs; frozen evidence scripts untouched; do NOT run data_cic_ids2017.py --write-sidecar.

REPORT (short): commit hashes; test count; the counts-only table (rows per day/family, split sizes, prevalences); the hypothesis table (H-port, H-weight, H-threshold: mean paired difference, positive-unit count, SUPPORTED / NOT SUPPORTED); the gap table (A1 TPR@1%FPR on X0 / X1 / X2); the three most informative per-family recall facts (which unseen families are missed); wall times and n_jobs; decisions you made yourself; anything you stopped for.
```

---

## What was done

- Commit 0 (`9eda893`): DEV-38, this file with the verbatim prompt, ROADMAP M9 section (the old stretch "M9" renumbered M12, a small doc fix in a file already touched: two milestones must not share a name; `docs/OPEN_ITEMS.md` still says "M9-M11" for the stretch items and is left for the owner's review, noted below).
- Commit A (`6ef8939`): `split/cross_day.py`, `eval/thresholds.py`, `eval.metrics.{tpr_at_fpr,per_group_recall}`, `models.hybrid.make_weighted_base_models`, `bench/{crossday,crossday_cli}.py`, `scripts/run_m9.py`, `configs/m9_crossday.yaml`, tests (`test_cross_day`, `test_m9_metrics`, `test_crossday`, fixtures `m9_fixtures.py`).
- Commit A2 (`300c26b`): `bench/m9_report.py`, `scripts/report_m9.py`, `test_m9_report.py`.
- Commit B (`0af3544`): DEV-38 Amendment 1 (counts, run list, hashes), `results/logs/m9_counts_check.json`, this file.
- Commit C: nine unit logs, `results/analysis/m9_*.csv`, four figures, RESULTS lines, FINDINGS section (h) with generators, DEV-38 Amendment 2, ROADMAP, PROJECT_STATE.
All AI-generated (Claude Code, Sonnet 5.5); nothing human-edited.

## Start-of-session facts for the freeze

- Counts-only check on ada: see DEV-38 Amendment 1 (2,520,798 cleaned rows; split sizes; run list with hashes). It ran twice (commit `6ef8939`, then `300c26b` after the log gained git and environment fields); the counts were identical.
- Test count: 755 at the start (not 728; M8 added 27), 793 after the code and report tests, lint and mypy clean.

## Findings

- **Hypotheses (DEV-38 rules):** H-port NOT SUPPORTED (D1 minus A1, TPR@1%FPR mean -0.0678, positive in 3 of 6 units: +0.05 on X1, -0.19 on X2); H-weight NOT SUPPORTED (R1 minus A1: TPR@1%FPR mean -0.0203, positive 3 of 6; PR-AUC mean -0.0238, positive 3 of 6; again + on X1, - on X2); H-threshold SUPPORTED (R2 realised test FPR 1.0-1.4% in 6 of 6 units, mean 1.23%); H-or no verdict (A0 minus A1 F1 mean +0.0035). Full table: `results/analysis/m9_hypotheses.csv`.
- **Gap (A1 TPR@1%FPR, mean of 3 seeds):** X0 0.9705, X1 0.3929, X2 0.5664 (ROC-AUC 0.9982 / 0.8495 / 0.8346; PR-AUC 0.9942 / 0.7186 / 0.8251).
- **Per-family recall of A1 (all unseen on X1 / X2):** Bot 0.00 on both; PortScan 0.002 (X1) and 0.003 (X2), i.e. almost all of 90,694 flows missed; DDoS 0.24 on X1 but 0.95 on X2, where the Wednesday DoS families are in training; web attacks 0.01-0.04 (Brute Force 0.04, XSS 0.01), SQL injection 0.71 (21 rows); Infiltration 0.00 (36 rows). Class weighting (R1) lifts web attacks to 0.73-0.80 and DDoS on X1 to 0.93 but still misses Bot and PortScan.
- **Operating point:** on X1, A1's F1 is about 0.24 (recall 0.14, precision 0.96, FPR 0.16%): the registered 0.5 threshold is far too conservative on unseen days; R2 (validation threshold) reaches FPR 1.4% with recall 0.40; R1 alone reaches recall 0.55 at FPR 2.0%. On X2 R1 over-alerts (FPR 9.3%).
- **Threshold transfer is in FPR, not in recall:** the validation FPR 1% became 1.0-1.4% on the test days, but the TPR it buys is the one A1's ranking gives at that FPR.
- **Reference models** (RF, XGBoost, LR, DT) do not dominate A1 on X1 / X2 either (figure 1; `m9_unit_metrics.csv`); no ranking claim is made (context only).
- **Dead ends / incidents:** (a) a first Slurm submission with `--mem=15G` got 6 CPUs, only one job could run, cancelled before any fit and resubmitted with 14G; (b) the sandbox classifier twice timed out on ssh commands, repeated as-is; (c) the brief's "728 tests" was already 755 (M8).
- **Brief-versus-record notes (decided, not stops):** "Dst Port" = `Destination Port`; "raw label column" = `attack_category` (maps one-to-one to `attack_type`); the old stretch milestone "M9" renamed M12.
- **Wording for the report:** these are `measured`, under this construct (CIC-IDS2017, full data, no SMOTETomek, model seeds only); "consistent with", never "the paper's pipeline fails on unseen attacks".

## Numbers

## Numbers

All in `RESULTS.md` (M9 block, 30 arm lines + 4 hypothesis lines + compute and test lines), `results/analysis/m9_*.csv`.
Wall times: 9 unit jobs of 12:25-14:38 min (two at a time, `n_jobs` 5); counts-only 2:10. Tests: 794 passed, lint and mypy clean.

## Deviations opened or changed

- DEV-38 (M9 design), committed before any code.

---

## Handover

**State after:** M9 done (nine unit logs from ada, report, FINDINGS section (h)); H-port and H-weight NOT SUPPORTED, H-threshold SUPPORTED under DEV-38's rules.

**Next task:** Owner review (unchanged from M8) plus the owner's decision on whether the M9 outcome is reported in the write-up; candidate sessions are in `docs/OPEN_ITEMS.md`.

**New blockers:** none.

**Questions opened / closed:** none opened.

## Checklist

- [x] Start-of-session tree and .git lock check recorded
- [x] `PROJECT_STATE.md` rewritten and under 200 lines
- [x] `RESULTS.md` appended
- [x] `docs/ROADMAP.md` ticked
- [x] `docs/DEVIATIONS.md` updated (DEV-38 + Am. 1, 2)
- [ ] Committed (next command)
