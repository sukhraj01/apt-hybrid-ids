# Session 2026-10-06-27 — M7a: Tables 7-11 equivalents and the log-derived / curve-based figures (SHAP deferred to M7b)

**Milestone:** M7 of ROADMAP (first part) · **Files read at start:** CLAUDE.md, PROJECT_STATE.md (incl. the M7 figure list), docs/PAPER_NOTES.md (§5, §5.1, §5.2), docs/EXPERIMENTS.md (Targets 1-5, Table 11), docs/evidence/paper_arithmetic.py (head), DEV-33 (+ Am. 1), the paper PDF text layer (figure captions), `src/apt_ids/{eval,bench}` (metrics, run_classifier, harness, study, runlog, report, cli, m6b_report head), `RESULTS.md` (paper_reported rows, format), `results/logs` (run log inventory), ROADMAP M5-M7 · **Duration:** _

---

## Start-of-session state (CLAUDE.md §2b rule 4)

`git status`: clean (empty porcelain output). `ls -la .git | grep -i lock`: no output (no lock files). HEAD `2590d8d`. Baseline: `make test` = 655 passed in 24 s on the Mac. ada reachable (`ssh ada`, `~/apt-ids-m5b`, `~/m6b_run.sbatch` template present). Nothing out of place.

## Brief

**Task:** Assemble the Tables 7-11 equivalents and the log-derived and curve-based figures (Figs 3-9, 11-14, 16-24, 27; SHAP Figs 25-26 deferred) from committed logs by code only, after logging fixed-grid ROC / PR curve points in one bounded re-run on ada.

**Exit condition:** DEV-34 committed before any code; commit A (curve logging in `eval`, `bench/tables.py`, `bench/figures.py`, tests: mypy strict, ruff, `make lint` clean, all 655 earlier tests pass plus new ones, incl. the table-cell traceability test); commit B freezes the spec (DEV-34 as amended, figure classification table, curve-run spec) with a clean tree; commit C holds the 8 curve logs (`git.dirty` false), `results/tables`, `results/figures`, the sanity-gate result, RESULTS.md notes, ROADMAP ticks, PROJECT_STATE.md (<= 200 lines) with the M7b task.

**Out of scope:** SHAP / `features/` (M7b), any new hypothesis, arm, tuning or seed, changing any pipeline step or config hash, third-party numbers of Table 11, copying or imitating the paper's artwork, committing data or model artifacts, frozen evidence scripts, `data_cic_ids2017.py --write-sidecar`.

**Prior context needed:** DEV-06/07/15/24/27/28/29-33, F1/F2/F5 (`docs/PAPER_NOTES.md`), the M5d and M6b session files.

---

## Prompts *(verbatim, in order, no summarizing)*

```
1.
SESSION: M7a — Tables 7-11 equivalents and the log-derived / curve-based figures (SHAP deferred to M7b)

Read first, in order: CLAUDE.md (§2, §2b rules 1-6, §7), PROJECT_STATE.md (including the M7 figure list written in M6b), docs/PAPER_NOTES.md (what Tables 7-11 and Figures 3-27 contain and which numbers the paper reports), docs/evidence/paper_arithmetic.py, DEV-29..DEV-33, the M5d and M6b session files, src/apt_ids/{eval,bench}, the RESULTS.md measured lines and results/logs, results/analysis. Log this prompt verbatim in a new sessions/ file per repo convention. Use the ROADMAP heading M7 (tick under it).

DECISION RIGHTS: §2b rule 5 applies. Solve tactical problems yourself (plot library details, memory, compute placement). Heavy compute on ada (logs and Slurm output outside the clone, tooling committed so git.dirty is false, disk guard on); only small files come back to the Mac. Stop only for rule-5 stop conditions. NAMING RULE: if an identifier named here does not exist in the repo, find its definition by description in the session files; only if it truly does not exist, stop for that one item and say exactly what is missing. Never invent a definition.

PART A — planner decisions (DEV-34 first, committed BEFORE code)
1. Every number in a table or figure must be generated from committed logs/CSVs by code; no hand-typed result numbers anywhere. A test must prove that each table cell traces to a log hash (or fails the build).
2. Tables 7-11 equivalents: use the exact table layout and row order the paper uses (from PAPER_NOTES), per dataset, with columns: paper_reported | measured paper_mode (mean±std over 3 seeds) | measured honest arm U | measured honest arm B (mean±std over 5 folds), for each metric the paper reports. Mark cells explicitly: "NOT RUN" (svm cap), "n/a" (paper has no number), and the footnote markers for F1 (paper AUC is hard-label (TPR+TNR)/2, shown as paper_auc and never as AUC), F2 (DL rows impossible/identical across tables), DEV-07 (LR arithmetic error), DEV-24/F5 (test prevalence differs: paper vs ours per mode). Output formats: Markdown and LaTeX and CSV under results/tables/. Whichever Table in the paper is a comparison with other published work: reproduce only the paper's own reported rows as paper_reported and add our measured row for the same model; do not invent numbers for third-party work.
3. Figures: classify every paper figure 3-27 from PAPER_NOTES into (a) reproducible from existing logs or loaders now (class-count/distribution plots from the loaders, post-cleaning counts, metric bar charts, confusion matrices from the logged confusion matrices), (b) needs curve points (ROC/PR curves), (c) needs SHAP (deferred to M7b, list them only). Build (a) and (b) now. We draw our own plots; never copy or imitate the paper's artwork; every figure is labelled "measured (this reproduction)" and carries the mode and seeds in its caption data. Use matplotlib, a consistent palette that passes a colour-blind check, readable at paper width, PNG + SVG under results/figures/ (small files only; commit them).
4. Curve points need a new logged re-run, bounded to control cost and frozen BEFORE running: extend eval to log fixed-grid ROC and PR curve points (e.g. 200-point grid on FPR for ROC, recall for PR, plus the AUC from eval.metrics for traceability) for all 15 models, for each of the four datasets, in paper_mode seed 0 and honest arm U fold 0 only (svm stays NOT RUN where the cap hits). No other change to any pipeline step. Sanity gate: on the same platform (ada) every scalar metric in the new logs must equal the earlier logs' for the same seed/fold exactly; report any mismatch and do not hide it. On NSL-KDD the earlier runs were on the Mac, so a tolerance is allowed there as in DEV-33 Amendment 1; state the observed max deviation.
5. Scope guard: no new hypotheses, no new arms, no tuning. This session only assembles and plots what was measured.

PART B — code (commit A)
- bench/tables.py (or the existing report module): table builder with the traceability test; bench/figures.py: one function per figure class, deterministic, seeded where needed.
- eval curve logging extension with unit tests (hand-computed ROC/PR on a tiny case; grid monotonic; stored AUC equals the metric).
- mypy strict, ruff clean, make lint clean, all existing tests (655) pass, new tests added.

PART C — spec freeze (commit B): DEV-34, the figure classification table (figure number -> class a/b/c -> source), the curve-run spec, tree clean, no real numbers yet except what the existing logs already hold.

PART D — run + records (commit C)
Run the curve logging on ada (small: one paper_mode seed and one honest fold per dataset). Build all tables and figures. Commit results/tables, results/figures, the new small logs. Append RESULTS.md notes; write a short "how to regenerate" section (one command) in the session file. Update ROADMAP ticks, DEV entries for in-session decisions, PROJECT_STATE.md (<=200 lines) with the next task (M7b: SHAP, requires the features/ package; check shap's Python/NumPy compatibility on ada's Python 3.12 and on the Mac first and record the result). Never commit data or model artifacts; no personal data or tokenised URLs; frozen evidence scripts untouched; do NOT run data_cic_ids2017.py --write-sidecar.

REPORT (short): commit hashes; test count; list of tables produced and where; the figure classification table (figure number -> a/b/c, built or deferred); the sanity-gate result (max deviation of scalar metrics in the new logs vs earlier logs, per dataset); file sizes of results/figures; where it ran and wall time; decisions you made yourself; anything you stopped for.
```

---

## What was done

All AI-generated (Claude Code, Sonnet 5.5); nothing human-edited yet.

- `docs/DEVIATIONS.md` DEV-34 (commit f0ca1df, before any code) + Amendment 1 (commit ae778ca, before any curve run) + Amendment 2 (after the runs).
- `eval/metrics.py`: `curve_grid`, `roc_curve_grid`, `pr_curve_grid`, `CurveRecord`, `curve_grids` (the only `sklearn.metrics` call site stays; the "eval/roc.py" of older docs is part of it). `eval/run_classifier.py`: optional `curve_points`. `bench/harness.py`: keyword-only `curve_points` / `max_folds` (no hashed config changes), `ModelOutcome.curves`. `bench/runlog.py`: `curves` key only when present, `curve_log_payload`, `write_curve_log`.
- `bench/curves.py` (+ `curves_cli.py`, `scripts/run_curves.py`): the two curve runs and `compare_logs` (the sanity gate). `bench/tables.py`: `TableCell`, builders, `verify_provenance`, md / tex / csv renderers, Table 11. `bench/figures.py`: 23 figures. `bench/emit.py` + `scripts/emit_m7a.py`: one command.
- Tests (37 new, 692 in all, `make lint` clean): `test_eval_curves.py`, `test_bench_curves.py`, `test_bench_tables.py` (incl. the committed-tables traceability test), `test_bench_figures.py`, fixture `m7a_fixtures.py`.
- Run: `scripts/run_curves.py` on ada, 4 Slurm jobs 10042-10045 from commit ae778ca, outputs in `~/m7a_logs/<dataset>/` and `~/m7a_slurm_*`; 8 `curves_*.json` copied to `results/logs/` (1.7 MB).
- Outputs: `results/tables/` (16 files), `results/figures/` (23 x PNG, SVG, JSON; 2.6 MB), `results/analysis/m7a_curve_sanity_gate*.csv`, RESULTS.md block "M7a", ROADMAP ticks, PROJECT_STATE.md (161 lines).

### How to regenerate (one command)

```
python scripts/emit_m7a.py     # tables + figures + gate CSVs from results/logs and RESULTS.md
```
Curve logs themselves: `python scripts/run_curves.py --dataset <name> --data-dir D --out-dir DIR` on a clean tree (ada, ~30 min - 4 h per dataset).

## Findings

- **Sanity gate** (`results/analysis/m7a_curve_sanity_gate.csv`): exact equality (every metric, count, split size, selected features) in all 5 same-platform comparisons (CSE paper-s0 and arm-U fold 0; CIC-IDS2017 paper-s0 and fold 0; UNSW-NB15 arm-U fold 0). NSL-KDD (Mac references): max metric difference 0.0053 (`paper-s0`, `mlp.fnr`) and 0.0043 (arm U fold 0, `cnn.precision`), counts up to 49 / 25, split sizes equal: PASS. **UNSW-NB15 `paper-s0` MISMATCH: 0.0469 max (`adaboost` fpr), four models above 0.01, split sizes 2 rows apart** — the Mac / ada SMOTETomek platform effect (60,954 rows / 3,729 links vs 60,950 / 3,731, same 14,937 synthetic): reported, not re-run (DEV-34 Am. 2). Note UNSW-NB15 `paper_mode` was a Mac run, which the brief did not name; DEV-34 item 8 had pre-registered it as Mac-referenced.
- **Gate bug found by the first real result** (dead end recorded): the first gate code applied the 0.01 ceiling to confusion counts and flagged NSL-KDD; corrected to the written rule (DEV-34 Am. 2) and the correction is a code change visible in the diff, not a threshold change.
- Fig. 11-14 order confirmed from the paper text (§3.3 prose and layout): CM-RF 11, ROC-RF 12, CM-KNN 13, ROC-KNN 14. RESULTS.md's Table 7 `kernel-svm` line carries the note "AUC 0.9840 (Fig. 14)" which is KNN's (Fig. 14 = ROC of KNN); parsed by figure number; the file is append-only.
- The M5 NSL-KDD and UNSW-NB15 logs have no `mi_ranking` (pre DEV-31): Figs 8x / 9x use the seed-0 curve log (one seed).
- Table 11 equivalent: `hybrid_combo` accuracy in `paper_mode` is below the paper's own row on every dataset (96.91 / 96.48 / 98.90 / 91.87 vs 98.92 / 99.91 / 99.24 / 97.11); `hybrid_proba_avg` in `paper_mode` is within 0.35 points of the paper's row on all four datasets (98.59 / 99.93 / 99.53 / 96.84); `hybrid_combo` in honest arm B is lower still (95.24 / 93.14 / 98.81 / 88.72). Test prevalence differs by panel (DEV-24/F5): see the prevalence line in each table.
- SHAP compatibility for M7b: works on Mac (Python 3.14.0, numpy 2.5.3, shap 0.52.0, xgboost 3.4.1) and ada (Python 3.12.15, same versions); `TreeExplainer` on a RandomForest returns `(n, features, 2)` (use class 1), on XGBoost `(n, features)`.
- Colour palette: reference palette slots 1-3 pass the validator all-pairs (CVD ΔE 9.2, normal ΔE 24.0); aqua is below 3:1 on white (relief by marker / linestyle / hatch and a legend). Rendered figures were inspected for Figs 3, 7, 8x, 16, 17, 18 and the synthetic Fig. 24 layout; the others use the same code paths.

## Numbers

All appended to `RESULTS.md` (block "M7a curve runs, tables and figures"): 8 gate lines (one per curve log), one tables line (2,448 cells, 2,222 numeric, all re-derived from disk), one figures line (23, sidecars verified).

## Deviations opened or changed

- DEV-34 (new, ADD): tables / figures / curve logging design; Amendment 1 (gate rules, module names, compute); Amendment 2 (ceiling applies to metrics, not counts; outcome incl. the UNSW-NB15 `paper-s0` MISMATCH).

---

## Handover

**State after:** Tables 7-11 equivalents, 23 figures and the curve sanity gate are committed and regenerate with one command; every table cell is provenance-checked in a test; SHAP (Figs 25-26) is the only paper figure family left, plus `docs/EXPERIMENTS.md` fill-in and `make repro` / `make honest` targets.

**Next task:** M7b: build `features/` (SHAP) and the SHAP figures 25-26 (+ NSL-KDD, UNSW-NB15, DEV-04) with a DEV entry first, a logged refit on ada and our own figure code (see PROJECT_STATE.md "Next task").

**New blockers:** none. Open design question for the user (not blocking): whether to re-run NSL-KDD / UNSW-NB15 `paper_mode` on ada so all four datasets share one platform (would change Tables 9-10 panel (b) and remove the UNSW-NB15 gate mismatch).

**Questions opened / closed:** closed: Fig. 11-14 order. Opened: the platform question above.

## Checklist

- [x] Start-of-session tree and .git lock check recorded; no out-of-band changes
- [x] `PROJECT_STATE.md` rewritten (not appended) and under 200 lines (161)
- [x] `RESULTS.md` appended
- [x] `docs/ROADMAP.md` boxes ticked
- [x] `docs/DEVIATIONS.md` updated (DEV-34 + 2 amendments)
- [x] Committed (commit C)
