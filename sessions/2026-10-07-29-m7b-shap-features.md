# Session 2026-10-07-29 — M7b: features/ package, SHAP analysis (Figs 25-26 equivalents + extensions), platform-robust table-trace test

**Milestone:** M7 of ROADMAP (M7b) · **Files read at start:** CLAUDE.md, PROJECT_STATE.md, docs/ARCHITECTURE.md (`features/`), docs/ROADMAP.md (M7), docs/PAPER_NOTES.md (§5.2), docs/ALGORITHMS.md ("Where SHAP fits"), DEV-04, DEV-34, DEV-35, the M7a-r session file, `bench/{harness,curves,curves_cli,emit,tables,figures,loaders,runlog}.py`, `models/{registry,hybrid,base}.py`, `eval/run_classifier.py`, `scripts/run_curves.py`, `scripts/emit_m7a.py` · **Duration:** _

---

## Start-of-session state (CLAUDE.md §2b rule 4)

`git --no-optional-locks status --short`: no output (clean). `ls -la .git | grep -i lock`: no output. HEAD `fd6d9b5`. ada reachable (`ssh ada`; clone `~/apt-ids-m5b` at `1c5ff9f`, clean, 0 queued jobs, 24 GiB free on `/home2`). Nothing out of place.

## Brief

**Task:** Build `features/` (SHAP wrapper, ranking utilities, MI comparison), run the frozen SHAP design on ada for 16 units (4 datasets x {paper_mode seed 0, honest arm U fold 0} x {random_forest, xgboost}), emit tables and our own figures, and make the table-trace test platform-robust.

**Exit condition:** DEV-36 committed before any code; `features/` typed and tested (mypy strict, ruff, `make lint`, all 692 earlier tests plus the new ones pass on the Mac); the 8 `shap_*` logs from ada (`git.dirty` false) with the per-(dataset, mode) sanity-gate result for the re-trained models; `results/tables/shap_*` and 32 SHAP figures regenerate with one command; the full suite on ada passes including the trace test; RESULTS.md appended; findings in this file; ROADMAP ticks; PROJECT_STATE.md (<= 200 lines) with the M8 task.

**Out of scope:** the hybrid's depth-4 base estimators, any other model, any new seed / fold / arm, tuning, per-row SHAP files, frozen evidence scripts, `data_cic_ids2017.py --write-sidecar`, committing data or model artifacts, any causal reading of SHAP.

**Prior context needed:** DEV-04, DEV-33 (Dst Port ablation, not replaced), DEV-34, DEV-35.

---

## Prompts *(verbatim, in order, no summarizing)*

```
1.
SESSION: M7b — features/ package, SHAP analysis (Figs 25-26 equivalents + extensions), and a platform-robust table-trace test

Read first, in order: CLAUDE.md (§2, §2b rules 1-6, §7), PROJECT_STATE.md, docs/ARCHITECTURE.md and docs/ROADMAP.md (what the features/ package is meant to contain), docs/PAPER_NOTES.md (what Figs 25 and 26 show: which dataset(s), which model(s), what the paper says about Dst Port), DEV-29..DEV-35, the M6b, M7a, M7a-r session files, src/apt_ids/{preprocess,models,eval,bench}, results/tables provenance code. Log this prompt verbatim in a new sessions/ file per repo convention. Use the ROADMAP heading M7 (tick under it).

DECISION RIGHTS: §2b rule 5 applies. Solve tactical problems yourself. Compute on ada (Python 3.12; logs and Slurm output outside the clone; tooling committed so git.dirty is false; disk guard on); only small files come back to the Mac. NAMING RULE: if an identifier named here does not exist in the repo, find its definition by description in the session files; only if it truly does not exist, stop for that one item and say exactly what is missing. Never invent a definition.

PART A — planner decisions (DEV-36 first, committed BEFORE any code)
1. Table-trace test: test_committed_tables_trace_to_the_committed_logs must compare a re-derived value with the printed table cell AT THE CELL'S PRINTED PRECISION (round the re-derived value to the digits the table prints, then compare for equality), not by exact float equality. This is the correct statement of what the test guards (printed values trace to logs), not a weakening: record the reason (last-digit differences across numpy builds). Keep all other trace checks as they are; the build still refuses on any mismatch.
2. SHAP design (frozen before running): shap 0.52.0 TreeExplainer, class 1 (attack), trees only: random_forest and xgboost (the hybrid's two components). Models are RE-TRAINED through the frozen pipeline and must reproduce the logged metrics exactly (same platform, same seed): a sanity gate per (dataset, mode) that compares the re-trained model's scalar metrics with the committed log; mismatch is reported, never hidden, and no re-run to make it pass.
   - Modes/units: paper_mode seed 0 (test split) and honest arm U fold 0 (test fold, natural prevalence), for all four datasets.
   - Explained rows: a fixed seeded subsample of 2,000 test rows (or all if fewer), identical across models within a unit.
   - Output spaces: report each model in its NATIVE TreeExplainer output (random_forest: probability; xgboost: log-odds margin) with the output space stated in every file and caption; do NOT add the two models' SHAP values together. For the hybrid, show the two models side by side and state that the average-of-probabilities hybrid's SHAP is not additive across these spaces.
   - Quantities per (dataset, mode, model): mean |SHAP| per feature (all features), the top-10 list, Dst Port's rank and mean |SHAP| where Dst Port exists (CIC-IDS2017 and CSE-CIC-IDS2018; NSL-KDD and UNSW-NB15 have no port column in the model matrix; say so), and the Spearman rank correlation between the SHAP ranking and the MI ranking of the same unit (descriptive only).
   - Figures: our own plots, never imitating the paper's artwork: (i) mean |SHAP| bar chart (top 15) and (ii) a beeswarm summary (top 15) per model/unit; the paper's Figs 25-26 equivalents are the ones for the dataset(s) the paper shows (use PAPER_NOTES to decide which), the other datasets are marked "extension". Same palette as M7a, PNG + SVG + JSON sidecar, small files under results/figures/, captions carry dataset, mode, seed/fold, model, output space, n explained.
   - Tables: results/tables/shap_*.csv/md/tex with provenance of every number (traceable to the unit log it was computed from).
3. features/ package: implement what ARCHITECTURE/ROADMAP specify for it (SHAP wrapper, importance ranking utilities, MI-ranking comparison). Typed, tested, no plotting inside the numerical code.
4. Scope guard: SHAP is descriptive; it does not replace the Dst Port ablation (M6b). Interpret only in terms of what the numbers show ("Dst Port ranks k-th by mean |SHAP| in ..."); no causal claims.

PART B — code (commit A)
Tests (synthetic data): SHAP additivity check for a tiny tree model (sum of SHAP + expected value reproduces the model output in the native space, within a stated tolerance), top-k ranking helper, Spearman helper, Dst Port rank helper (absent column handled), output-space labelling, seeding of the subsample, and the new rounding-based trace test (a case that fails exact equality but passes at printed precision, and a case that fails both). mypy strict, ruff clean, make lint clean, all 692 existing tests pass, new tests added.

PART C — spec freeze (commit B): DEV-36, the unit list (4 datasets x 2 modes x 2 models = 16 SHAP units), the figure list with numbering/"extension" labels, tree clean, no real numbers yet.

PART D — run + records (commit C)
Run on ada. Also run the full test suite on ada and confirm the previously failing trace test now passes there. Regenerate tables and figures (python scripts/emit_m7a.py still exits 0; add the SHAP emit step to the same entry point or a sibling script with one-command regeneration). Commit small results only. Append RESULTS.md notes; write a findings section in the session file: per dataset, Dst Port's SHAP rank in each mode and model, the top-5 features for each unit, the SHAP-vs-MI Spearman values, and whether the top features agree between paper_mode and honest arm U (descriptive). Update ROADMAP ticks, DEV entries for in-session decisions, PROJECT_STATE.md (<=200 lines) with the next task (M8: write-up skeleton: README, REPRODUCING.md, the findings document with the evidence-tag convention, an authorship/attribution log of what was done by whom, and a list of the open items that remain). Never commit data or model artifacts; no personal data or tokenised URLs; frozen evidence scripts untouched; do NOT run data_cic_ids2017.py --write-sidecar.

REPORT (short): commit hashes; test counts on the Mac and on ada; the sanity-gate results for the 8 re-trained (dataset, mode) pairs; per dataset a one-line SHAP headline (Dst Port rank by mean |SHAP| for RF and XGBoost in paper_mode and honest arm U, where applicable); which figures are Fig 25/26 equivalents and which are extensions; file sizes of new results; wall time; decisions you made yourself; anything you stopped for.
```

---

## What was done

All AI-generated (Claude Code, Sonnet 5.5); nothing human-edited yet.

- Commit 1 (this one, before any code): DEV-36 (the frozen design: trace check, SHAP design, unit and figure list) and this file with the verbatim brief. The brief's Part C ("spec freeze, commit B") and Part A ("DEV-36 committed BEFORE any code") conflict in order; the first was followed (CLAUDE.md §2b: the deviation lands before the code). The module names, which do not exist before the code, are added as an amendment to DEV-36 before the ada run (as DEV-34 Am. 1 did).
- Interpretation recorded (planner-level, noted for review): "random_forest and xgboost (the hybrid's two components)" is read as the registry models of those names (library defaults, the models in the committed logs, so gate-able); the depth-4 base estimators inside the hybrid (`models/hybrid.py`) are not logged separately and are not explained here.

## What was done (continued)

- Commit 2 (`fa40bf6`): `features/{shap_importance,ranking}.py`; `bench/{shap_units,shap_cli,shap_tables,shap_figures}.py`, `emit_shap` in `bench/emit.py` (called by `emit_all`), `scripts/run_shap.py`; `verify_provenance` compares at the printed precision (DEV-36 item 1); `shap` added to the mypy missing-stubs override; ARCHITECTURE `features/` section. 36 new tests (728 on the Mac), `make lint` clean. AI-generated.
- Run: clone `~/apt-ids-m5b` at `fa40bf6` (clean), job script `~/m7b_run.sbatch` (outside the clone), Slurm jobs 11487 (NSL-KDD), 11488 (UNSW-NB15), 11489 (CIC-IDS2017), 11490 (CSE-CIC-IDS2018); each: `pytest tests/unit` (728 passed in 157-166 s on ada, the trace test passes) then `scripts/run_shap.py`; all exit 0. Unit wall times (log `seconds_total`): NSL-KDD 103 / 98 s, UNSW-NB15 313 / 361 s, CIC-IDS2017 78 / 39 s, CSE-CIC-IDS2018 94 / 57 s (`paper-s0` / `honest-U-s0`); the jobs took 23 min elapsed in all (queue limit of two).
- Commit 3 (this one): the 8 `results/logs/shap_*.json` (942 KB), `results/tables/shap_*` (556 KB), 96 figure files (32 figures; PNG 3.8 MB, SVG 8.5 MB, JSON sidecars), RESULTS.md block, DEV-36 Am. 2, ROADMAP, PROJECT_STATE.

## Findings

**Sanity gate (8 of 8 PASS, exact).** For every (dataset, mode) the re-trained `random_forest` and `xgboost` reproduce the ten metrics and the confusion counts of the committed `run_*` log exactly (28 values per unit), with equal config hash, `n_train`, `n_test`, label counts, selected features and (where the log has one) MI ranking. The UNSW-NB15 honest-U log has no MI ranking (DEV-31): that one structural check was skipped. Additivity (sum of SHAP + expected value against the model's native output) held in all 16 units within the stated tolerances. The Mac smoke run (NSL-KDD, not committed) showed the gate failing on a different platform, so the gate does discriminate.

**Per unit** (`python scripts/emit_m7a.py` regenerates; `results/tables/shap_summary.csv`; descriptive only; random_forest values are probability units, xgboost log-odds, never added):

| dataset | mode | model (space) | Dst Port rank (mean \|SHAP\|; MI rank among Pearson-kept) | Spearman SHAP vs MI | top-5 by mean \|SHAP\| |
|---|---|---|---|---|---|
| cse_cic_ids2018 | paper_mode | random_forest (probability) | 1 (0.062332; MI 1) | 0.781 | Dst Port; Init Fwd Win Byts; Fwd Pkt Len Max; Fwd Pkt Len Mean; Fwd Seg Size Min |
| cse_cic_ids2018 | paper_mode | xgboost (log-odds) | 3 (1.126255; MI 1) | 0.684 | Init Fwd Win Byts; Fwd Pkt Len Max; Dst Port; Fwd Seg Size Min; Fwd Pkt Len Min |
| cse_cic_ids2018 | honest_U | random_forest (probability) | 1 (0.034685; MI 2) | 0.787 | Dst Port; Init Fwd Win Byts; Fwd Pkt Len Mean; Fwd Pkt Len Max; Fwd Seg Size Min |
| cse_cic_ids2018 | honest_U | xgboost (log-odds) | 2 (0.917125; MI 2) | 0.689 | Fwd Pkt Len Max; Dst Port; Init Fwd Win Byts; Fwd Seg Size Min; Flow Duration |
| cic_ids2017 | paper_mode | random_forest (probability) | 2 (0.068359; MI 1) | 0.483 | Bwd Packet Length Max; Destination Port; Init_Win_bytes_backward; Bwd Packet Length Min; PSH Flag Count |
| cic_ids2017 | paper_mode | xgboost (log-odds) | 2 (1.640194; MI 1) | 0.601 | Bwd Packet Length Max; Destination Port; Init_Win_bytes_forward; Bwd Packet Length Min; Init_Win_bytes_backward |
| cic_ids2017 | honest_U | random_forest (probability) | 2 (0.041178; MI 4) | 0.541 | Bwd Packet Length Max; Destination Port; Fwd Packet Length Max; PSH Flag Count; Init_Win_bytes_backward |
| cic_ids2017 | honest_U | xgboost (log-odds) | 1 (1.384973; MI 4) | 0.626 | Destination Port; Init_Win_bytes_forward; Bwd Packet Length Max; Bwd Packet Length Min; Init_Win_bytes_backward |
| nsl_kdd | paper_mode | random_forest (probability) | no port-number column | 0.807 | src_bytes; dst_bytes; flag_SF; diff_srv_rate; dst_host_diff_srv_rate |
| nsl_kdd | paper_mode | xgboost (log-odds) | no port-number column | 0.571 | src_bytes; service_http; dst_bytes; serror_rate; count |
| nsl_kdd | honest_U | random_forest (probability) | no port-number column | 0.877 | src_bytes; dst_bytes; flag_SF; dst_host_srv_count; logged_in |
| nsl_kdd | honest_U | xgboost (log-odds) | no port-number column | 0.556 | src_bytes; service_http; count; serror_rate; dst_bytes |
| unsw_nb15 | paper_mode | random_forest (probability) | no port-number column | 0.578 | sttl; ct_state_ttl; ct_dst_src_ltm; service_-; dttl |
| unsw_nb15 | paper_mode | xgboost (log-odds) | no port-number column | 0.402 | sttl; ct_dst_src_ltm; service_-; smean; ct_srv_src |
| unsw_nb15 | honest_U | random_forest (probability) | no port-number column | 0.515 | sttl; ct_dst_src_ltm; ct_state_ttl; dttl; service_- |
| unsw_nb15 | honest_U | xgboost (log-odds) | no port-number column | 0.305 | sttl; ct_dst_src_ltm; service_-; smean; dmean |

**paper_mode against honest arm U** (`results/tables/shap_agreement.csv`):

| dataset | model | top-5 overlap | top-10 overlap | Spearman paper_mode vs honest U (common features) | port rank paper_mode / honest U |
|---|---|---|---|---|---|
| cse_cic_ids2018 | random_forest | 5/5 | 7/10 | 0.936 (n=29) | 1 / 1 |
| cse_cic_ids2018 | xgboost | 4/5 | 7/10 | 0.789 (n=29) | 3 / 2 |
| cic_ids2017 | random_forest | 4/5 | 10/10 | 0.961 (n=28) | 2 / 2 |
| cic_ids2017 | xgboost | 5/5 | 9/10 | 0.861 (n=28) | 2 / 1 |
| nsl_kdd | random_forest | 3/5 | 9/10 | 0.964 (n=27) | - / - |
| nsl_kdd | xgboost | 5/5 | 8/10 | 0.909 (n=27) | - / - |
| unsw_nb15 | random_forest | 5/5 | 9/10 | 0.939 (n=27) | - / - |
| unsw_nb15 | xgboost | 4/5 | 9/10 | 0.881 (n=27) | - / - |

Reading, no more: (1) `Dst Port` / `Destination Port` ranks 1st-3rd by mean |SHAP| in all 8 units that have the column (CSE-CIC-IDS2018: RF 1 / 1, XGBoost 3 / 2; CIC-IDS2017: RF 2 / 2, XGBoost 2 / 1, in paper_mode / honest U). (2) The two models differ in which feature leads (e.g. CIC-IDS2017 honest U: the port is 1st for XGBoost, 2nd for the random forest). (3) SHAP and MI rankings correlate moderately to strongly (Spearman 0.31-0.88; lowest UNSW-NB15 XGBoost honest U 0.305, highest NSL-KDD RF honest U 0.877). (4) The top-5 overlap between modes is 3-5 of 5 and the top-10 overlap 7-10 of 10; the rank correlation over the features both models use is 0.79-0.96. (5) The paper's CSE-CIC-IDS2018 SHAP top-3 ("Fwd Pkt Len Max", "Dst Port", "Init Fwd Win Byts", in that order) equals our XGBoost honest-U top-3 in order; its CIC-IDS2017 top-3 ("Destination Port", "Bwd Packet Length Min", "Fwd Packet Length Max") equals none of ours (our top-3 lead with "Bwd Packet Length Max" in 3 of 4 units, port 1st only for XGBoost honest U); the paper names no model, so this is a comparison of lists, not a replication. (6) NSL-KDD and UNSW-NB15 have no port-number column in the model matrix; the aggregate features `dst_host_same_src_port_rate` (NSL-KDD) and `ct_src_dport_ltm`, `ct_dst_sport_ltm` (UNSW-NB15) are rates / counts and are ranked as ordinary features (not in the top 5). None of this is a causal statement and none of it replaces the `Dst Port` ablation of M6b (DEV-33).

**Dead ends / notes.** (a) A per-row beeswarm was not built: per-row SHAP and feature values of test rows would be processed dataset-derived rows (CLAUDE.md §2), so the swarm is a binned summary drawn from per-feature histograms in the log; the figures say so. (b) The random forest explained is the registry model (library defaults), not the depth-4 forest inside the hybrid; the hybrid's components were not explained (not logged separately, so not gate-able). (c) The commit-order conflict of the brief is recorded above. (d) `git checkout -- .` run by mistake reverted one uncommitted ROADMAP edit; redone (no other file was modified at that moment).

**Figures.** Fig. 25 equivalents (CSE-CIC-IDS2018): `fig25_shap_{bar,swarm}_cse_cic_ids2018_{paper_mode,honest_U}_{random_forest,xgboost}`; Fig. 26 equivalents (CIC-IDS2017): `fig26_shap_*_cic_ids2017_*`; extensions (DEV-04): `fig25x_shap_*_nsl_kdd_*` and `fig26x_shap_*_unsw_nb15_*`. The `paper_mode` units are the direct equivalents; honest U is the same dataset under the leakage-safe protocol.

## Numbers

`RESULTS.md` block "shap/..." (8 lines, one per (dataset, mode), both models) and one test line.

## Deviations opened or changed

- DEV-36 (new, frozen in commit 1) + Amendment 1 (module names, run plan) + Amendment 2 (outcome).

---

## Handover

**State after:** `features/` exists (SHAP wrapper, ranking helpers); 8 SHAP logs from ada with 8 of 8 exact gates; `results/tables/shap_*` and 32 SHAP figures regenerate with `python scripts/emit_m7a.py` (exit 0); the full suite passes on ada (728), including the trace test.

**Next task:** M8 (write-up skeleton): write `README.md`, `REPRODUCING.md` (how to regenerate every table / figure / log from the committed logs and from raw data, ada and Mac), the findings document with the evidence-tag convention (`measured` / `paper_reported` / `[VERIFIED-DATA]` / ...), an authorship / attribution log of what was done by whom, and a list of the open items that remain; no new run, no new number.

**New blockers:** none.

**Questions opened / closed:** closed: the platform-robust trace test (DEV-35 Am. 1 carried debt) and SHAP (M7b). Open (not blocking): the depth-4 hybrid components are not explained; `make repro` / `make honest` targets are still unwritten.

## Checklist

- [x] Start-of-session tree and .git lock check recorded; no out-of-band changes
- [x] `PROJECT_STATE.md` rewritten (not appended) and under 200 lines
- [x] `RESULTS.md` appended
- [x] `docs/ROADMAP.md` boxes ticked
- [x] `docs/DEVIATIONS.md` updated (DEV-36 + Amendments)
- [x] Committed (commit 3)
