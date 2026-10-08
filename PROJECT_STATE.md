# Project State

> **Current truth only.** Not a history. History lives in `sessions/` and `RESULTS.md`.
> **Hard cap: 200 lines.** If this file exceeds it, the fix is to *delete resolved content*,
> not to add a summary. See the maintenance rule at the bottom.

**Last updated:** 2026-10-08 · **Milestone:** M1-M5d done (all four datasets run end to end), M3 done, `models/`, `eval/`, `bench/` built; M6b done (session 26); **M7a done** (Tables 7-11 equivalents + log/curve figures, session 27); **M7a-r done** (all headline runs on ada, session 28, DEV-35); **M7b done** (SHAP, `features/`, session 29, DEV-36); **M8 done** (write-up skeleton, session 30, DEV-37); **M9 done** (cross-day study, session 31, DEV-38); **final consistency pass done** (session 32, called "M10" in its brief) · **Sessions completed:** 32 · **The project is complete pending the owner's review.**

---

## One-line status

M0 docs and the M1 skeleton exist (`make setup`, `make test`, `make lint`; versions pinned in `constraints.txt`, session-04 file).
All four datasets are acquired and `[VERIFIED-DATA]`; their loaders and pre-registered checks ran (sessions 9-18). Reproduced exactly at S1:
NSL-KDD Table 5 (per-file f = 0.4, post-hoc, replicated), CIC-IDS2017 Table 4 (per-file f = 0.02; global scope misses one Benign row),
CSE-CIC-IDS2018 Table 3 (all four rules, scopes not discriminable). UNSW-NB15 Table 6 is **not reproduced** by any rule tried (sessions 13, 18).
Session 26 (M6b, DEV-33): the honest-minus-`paper_mode` gap is split into paired parts on the same real rows (arms H0 / H1 / L\*, views natural / P; nine models, fold seeds 0-2, 18 logs on ada, no NOT RUN, `git.dirty` false). Headline, no more: F1 on the natural view is below F1 on P in every unit (`roc_auc` moves by at most 0.0015); `D_synth` > 0 for every model; `D_leak` > 0 in 15 of 15 units for RF and XGBoost on all four datasets (F1 +0.0016 to +0.0198, `roc_auc` +0.0172 / +0.0147 on CSE); `D_bal` between -0.0074 and +0.0006 for RF / XGBoost but -0.0011 to -0.1357 for `hybrid_combo`; removing the port lowers RF / XGBoost H0 F1 by +0.0012 to +0.0032 (L\*(V_real), CSE: up to +0.0069) and changes their `roc_auc` by under 0.001, yet a tree or XGBoost on the port alone gets recall 0.89-0.93; `hybrid_proba_avg` is closer than `hybrid_combo` to the paper's hybrid F1 on 3 of 4 datasets. H0 / H1 equal the M5 arms U / B exactly on the same platform. 655 tests, `make lint` clean. Tables: session file 26 (Findings), `results/analysis/m6b_*.csv`, `RESULTS.md` M6b block.
Sessions 19-25 (M3-M5d; details in `sessions/` and DEV-23..32): fitted steps and the SMOTETomek wrapper (H-ST NOT SUPPORTED: n_final NEAR on CIC-IDS2017 / CSE, REFUTED on NSL-KDD, class share exactly .5, DEV-23, F5); splitters (DEV-24/25); `models/` (14 paper models + `hybrid_proba_avg`, DEV-26/27/28); `eval/metrics.py` (the only metric code; `paper_auc (hard-label, F1)` kept apart from `roc_auc` / `pr_auc`), `bench/` harness, run log, study, report, generalized runner, run guard, disk guard, streaming S1 path (DEV-29..32). All four datasets run end to end (NSL-KDD s22, UNSW-NB15 s23, CIC-IDS2017 s24, CSE-CIC-IDS2018 s25): 15 models, `paper_mode` seeds 0-2, `honest_mode` arms U / B x 5 folds, 45 `measured` lines each. Headline, no more: honest minus `paper_mode` F1 is negative for most models (all 14 with a number on CSE) but test prevalence also differs (.50 vs .48 / .36 / .18 / .147); `hybrid_combo` does not beat RF / XGBoost; `svm` is NOT RUN in many runs / folds (10^8 libsvm cap, DEV-30 Am. 1); `Dst Port` / `Destination Port` ranks 1st by MI on the `paper_mode` train split of both CIC datasets (4th / 2nd on the unbalanced H0 train fold, M6b).
Session 27 (M7a, DEV-34): `results/tables/` (Tables 7-11 equivalents), `results/figures/` (23 figures), `results/analysis/m7a_curve_sanity_gate*.csv`. Its `hybrid_combo` `paper_mode` accuracy numbers were superseded by session 28 (current values: `results/tables/table_11_hybrid_accuracy.md`; below the paper's own row on all four datasets).
Session 28 (M7a-r, DEV-35): the eight Mac-made runs (NSL-KDD `paper_mode` s0-2 and honest arms U / B, UNSW-NB15 `paper_mode` s0-2) were re-run on ada (same configs, hashes, seeds); every headline number now comes from one platform (Linux x86, Python 3.12.15, `git.dirty` false); the Mac logs are in `results/logs/superseded/` (diagnostics). Headline, no more: F1 moved by at most 0.0059 (NSL-KDD, mean 0.0005) and 0.0265 (UNSW-NB15, mean 0.0030) per run x model; the curve gate passes 8 of 8 exactly; the M6b resample counts equal the `paper_mode` logs 12 of 12 (DEV-33 Am. 1 closed). 692 tests on the Mac.
Session 30 (M8, DEV-37): documentation only, no run, no new number. `README.md`, `REPRODUCING.md`, `docs/{FINDINGS,AUTHORSHIP,OPEN_ITEMS}.md`, `docs/report/` (LaTeX skeleton, compiled with tectonic), `scripts/build_docs.py` (generated blocks) and `scripts/check_docs.py` / `make check-docs` (blocks, `docs/doc_claims.csv`, links, paths, LaTeX syntax, privacy); 755 tests, lint clean. Found: personal identifiers in older committed files (`docs/OPEN_ITEMS.md` H11, owner decision before any push).
Session 29 (M7b, DEV-36): `features/` (SHAP wrapper in each model's native space, ranking helpers), 8 SHAP logs from ada (`random_forest`, `xgboost`; `paper_mode` seed 0 and honest arm U fold 0 per dataset; 2,000 test rows), sanity gate 8 of 8 exact, tables `results/tables/shap_*`, 32 figures (Fig 25 = CSE-CIC-IDS2018, Fig 26 = CIC-IDS2017 equivalents; `25x` NSL-KDD, `26x` UNSW-NB15 extensions). Headline, no more: the port column ranks 1st-3rd by mean |SHAP| in all 8 units that have it (RF 1/1 and 2/2, XGBoost 3/2 and 2/1 in `paper_mode` / honest U for CSE / CIC-IDS2017); SHAP-vs-MI Spearman 0.31-0.88; top-5 overlap between modes 3-5 of 5. The trace test is now platform-robust (printed precision); 728 tests pass on the Mac and on ada.
Session 31 (M9, DEV-38): cross-day generalization and repair study on the full CIC-IDS2017 (no sampling, no SMOTETomek); splits X0 random 70:30, X1 Mon-Wed -> Thu-Fri, X2 Mon-Thu -> Fri; arms A0 / A1 / R1 / R2 / R3 / D1 + four references; 9 unit logs from ada (`results/logs/m9_*.json`, hashes in DEV-38 Am. 1), report `scripts/report_m9.py` -> `results/analysis/m9_*.csv`, four `m9_fig*` figures, FINDINGS section (h). Headline, no more: A1 TPR@1%FPR 0.97 (X0) vs 0.39 (X1) vs 0.57 (X2); H-port NOT SUPPORTED, H-weight NOT SUPPORTED (effects change sign between X1 and X2), H-threshold SUPPORTED (realised FPR 1.0-1.4% in 6 of 6 units); Bot and PortScan are missed on both day splits. 794 tests, lint clean. The old stretch "M9" is now M12.
Session 32 (final consistency pass, documentation only, no run, no new number): `README.md` headline 10 (M9, `measured`, "under this construct"), `docs/AUTHORSHIP.md` table rows for sessions 31-32 (the session 31 decision-maker column now also names the owner's decision to take one more step), `docs/OPEN_ITEMS.md` (M9 outcome, G12-G15, D13, H12), `REPRODUCING.md` (M9 commands, compute, Slurm note: `--mem=14G` gives 5 CPUs, two jobs at a time), `docs/report/sections/cross_day_generalization.tex` (skeleton, TODO-owner), `docs/ROADMAP.md`. One fix on the way: the generated figure table in `REPRODUCING.md` totalled 59 PNGs but its rows summed to 55 (the four `m9_fig*` files matched no family); `gen_figures` now counts them (+1 test). Checks: `make check-docs` 0 issues, lint and mypy clean, 795 unit tests pass, `tests/integration` 6 passed / 3 skipped (no raw data for those), report compiles with tectonic. Privacy scan (command in the session file): only the known H11 items, nothing in any M8-M10 document. 795 tests.
`.git` is intact (fsck clean, no lock files); `CLAUDE.md` §2b holds the working agreement.

## What the docs say that is easy to miss (read `docs/DEVIATIONS.md` amendments)

- **DEV-09 / DEV-15 / DEV-27:** the paper's hybrid is combo's *hard-label* mean thresholded at 0.5 (an OR
  for two estimators) `[SOURCE-READ]`, pinned by a test on combo 0.1.3 (now a dependency); its "AUC" is `(TPR+TNR)/2` on hard labels
  `[PAPER-ARITHMETIC]`. `paper_mode` uses `hybrid_combo`; `honest_mode` reports it and `hybrid_proba_avg` (probability mean) side by side.
- **DEV-26:** CNN/ANN/MLP are our own measurements (only 200 epochs and the 80:20 inner validation split are from the paper; every other value is a
  documented default in `models/deep_config.py`); reports show `measured` next to `paper_reported` with the F2 note. torch runs on one thread
  (multi-threaded torch segfaults after xgboost on macOS arm64).
- **DEV-06 / DEV-07:** CNN/ANN/MLP rows are internally impossible; a second Eq. 4 error (UNSW KNN).
- **DEV-02/03/10/16:** CSE Table 3 is exactly `round(0.002 x class total)` and equally the per-file sum `[VERIFIED-DATA]` (session 17, DEV-16 Am. 5);
  CIC-IDS2017 Table 4 = per-file `round(0.02 n_{file,c})` summed over the eight day files, **exact**
  `[VERIFIED-DATA]` (the scopes differ in one Benign row: moderate evidence). NSL-KDD Table 5 = per-file
  round-half-up(0.4 n) summed over Train+ and Test+, **exact** `[VERIFIED-DATA]`, post-hoc, replicated (DEV-16 Am. 4).
  The sklearn `ceil(0.3 n)` rule behind DEV-10's n ranges is `[VERIFIED]`; that the paper used
  `train_test_split` is still an assumption.
- **DEV-24 / DEV-25:** `paper_mode` split = one shuffled, unstratified 70:30 (`ceil(0.3 n)` test rows); `honest_mode` = stratified k-fold (k=5) on the unbalanced cleaned data, every fitted step and any SMOTETomek on the train fold only, test fold never resampled.
- **DEV-14:** test sets are not all ~50/50 (NSL .463, UNSW .555); neither is explained by deduplication (Q4).
- **DEV-19 (+ Am. 1):** the raw set's blanks are confined to `ct_flw_http_mthd`, `ct_ftp_cmd`, `is_ftp_login` (1.35-1.43 M rows each; raw file 1 has none, files 3 and 4 every row) and `attack_cat` (= Normal). UNSW-NB15 has two sources (`DatasetConfig.source` = `"partition"` | `"raw"`, required; **`paper_mode` uses `partition`, raw is a sensitivity option only, every UNSW result is labelled "Table 6 not reproduced"**, DEV-19 Am. 2); raw has
  3 boundary-repeat rows dropped, 5 column aliases, blank numeric cells, hex ports; `attack_category` has ten
  names (`Backdoors` -> `Backdoor`, whitespace stripped).
- **DEV-21 (+ Am. 1, Q10 decided):** both `Fwd Header Length` columns stay in S0; the Pearson > 0.90 filter must leave exactly one (M3 test required). CIC-IDS2017 headers are stripped of one leading space only; `Fwd Header Length` is repeated in the
  files (second column becomes `Fwd Header Length.1`, Q10); three web-attack labels hold U+FFFD (mapped to
  Table 4's `Web Attack-...` names); all 78 features are float64; 2,867 rows hold NaN/inf (Flow Bytes/s, Flow Packets/s).
- **DEV-22 / DEV-18 Am. 3:** CSE-CIC-IDS2018 is streamed (`iter_source_chunks`, `chunk_source`; `load()` refuses above
  `DatasetConfig.max_memory_gib` = 6.0, the full set is ~21 GiB); S0 = the 80 columns common to all files (the 02-20 file's four
  identifier columns are not loaded), 59 repeated header lines dropped, `Timestamp` a string metadata column, 15 canonical classes in
  Table 3's naming. All cells are drawn by `select_cell_positions` (this changed which rows `within=` picks, never counts; earlier
  seed-dependent sidecars are records of the old draw: never re-run `data_cic_ids2017.py --write-sidecar`). Streaming samplers
  equal `stratified_sample` row for row.
- **Architecture (D1-D6, `docs/ARCHITECTURE.md`):** `split/splitters.py` is upstream of everything
  fitted and depends only on `util`; `balance` has no `mode`; run order lives in
  `bench/harness.py`. `honest_mode` order per fold: encoder/const-drop -> SMOTETomek -> corr filter
  -> MI selector -> scaler -> model. `paper_mode` fits selection and scaling on the train split
  (DEV-17, FILL).
- **Counts:** Tables 2-6 are **pre-cleaning** (stage S1); Fig 7 is post-cleaning (S2). Only CSE
  Table 3 at S1 is an exact target; S3/S4 are tolerance targets.

## What is built

| Layer | State | Notes |
|---|---|---|
| Documentation scaffold, `docs/evidence/paper_arithmetic.py`, paper PDF | done | 82/82 arithmetic checks pass |
| `pyproject.toml`, `Makefile`, `constraints.txt` | done (M1) | targets: `setup`, `test`, `lint` only; Python 3.14 venv resolved cleanly incl. shap/xgboost |
| `src/apt_ids/util/` | done (M1) | `ConfigError`, `RunConfig`/`DatasetConfig` (no field without a docs source), idempotent logging, `set_seed`, `canonical_json`/`config_hash` with a golden-hash test |
| `tests/unit/` | done (M1) | util tests, ML-stack smoke, library-assumption pins |
| `src/apt_ids/data/` | NSL-KDD (M2a) and UNSW-NB15 (M2b) done; contract settled (session 12) | `LoadedDataset` (+`raw_label_column`, `metadata_columns`, `feature_columns()`), `LoaderError`, `stratified_sample(..., within=, rounding=)`, `nsl_kdd.load`, `unsw_nb15.load` / `read_raw` / `load_raw` (S0 only, `source_file` metadata; DEV-18 Am. 2, DEV-19). `DatasetConfig.source` added (golden config hash migrated, `tests/unit/test_serialization.py`). `cic_ids2017.load` (M2c, DEV-21; S0 only, `raw_dir/MachineLearningCVE/`). `cic_ids2018` (M2d, DEV-22): streaming `iter_source_chunks` / `chunk_source`, guarded `load`; `sampling.py` also has `select_cell_positions` and the streaming samplers. Loaders never sample: callers apply `stratified_sample(within="source_file")` |
| `docs/evidence/data_nsl_kdd.py` | done, ran once | D0-D3 pre-registered in commit 14cffb7, sidecar `results/logs/data_nsl_kdd_9a5aae96ebc45771.json`; 107 unit tests + 2 `data`-marked tests (structure; Table 5 via `within="source_file"`), in `tests/integration/`, run with `pytest tests/integration -m data` |
| `docs/evidence/data_nsl_kdd_perfile.py` | done, ran once | E1-E3 pre-registered in commit 7cedbdf, sidecar `results/logs/data_nsl_kdd_perfile_ed44a12351a2742b.json`; E1 EXACT (post-hoc rule) |
| `docs/evidence/data_cic_ids2017.py` | done, ran once | D0-D3 pre-registered in commit d9a38c0, sidecar `results/logs/data_cic_ids2017_b13971f0deee8c64.json` (Mac, 40 s, peak RSS 1.5 GB); D0 46/46 cells equal, D1 per-file EXACT / global NOT-EXACT, D2 f = 0.02 unique, D3 baselines. 162 unit tests + 5 `data`-marked tests (`tests/integration/`, structure only) |
| `docs/evidence/data_cse_cic_ids2018.py` | done, ran once | D0-D3 pre-registered in commit 5834ea8, sidecar `results/logs/data_cse_cic_ids2018_7e468b110b270cf6.json` (Mac, 218 s, peak RSS 1.16 GiB); D0 31/31 cells equal Table 2, D1 all four rules EXACT, D2 f = 0.002 unique, D3 baselines. 323 tests in all (`make test`, incl. 8 `data`-marked) |
| `docs/evidence/data_unsw_nb15.py` | done, ran once | D0-D2 pre-registered in commit a5369c9, sidecar `results/logs/data_unsw_nb15_87aca3c544ef6aad.json` (Mac); D0 30/30 cells equal, D1 NOT-FOUND, D2 REFUTED (DEV-10 Am. 3). 142 unit tests + 4 `data`-marked tests (`tests/integration/`, structure only) |
| `data/raw/cic_ids2017/` | acquired `[VERIFIED-DATA]` (session 14) | `_source/MachineLearningCSV.zip` + 8 CSVs in `MachineLearningCVE/`, read-only, git-ignored; origin_status official-gated, one source, no publisher checksum. `docs/evidence/cic_ids2017_integrity.py` exit 0 (sidecar `results/logs/cic_ids2017_integrity_1581bc0c97259e7a.json`): all hashes/structure OK, 2,830,743 data rows = recalled, all utf-8, one identical 79-column header. Mac and, since session 24, ada (`~/apt-ids-data/cic_ids2017/MachineLearningCVE/`, 8 of 8 SHA-256 equal to the sidecar). Loader reads it (s15) |
| `src/apt_ids/preprocess/`, `balance/` | done (M3, session 19) | `rows.py`: `drop_nonfinite`, `drop_duplicates`, `clean_rows`, `dedupe_key` (features + binary label; never metadata/category/raw label). `features.py`: `OneHotEncoder`, `PearsonFilter(0.90)` (drops the later column), `MutualInfoSelector(k=30)`, `Standardizer`, each `fit`/`transform`. `balance/smote_tomek.py`: `smote_tomek(x, y, seed)` with `BalanceReport` (no mode). 34 + 13 new unit tests incl. the Q10 test. mypy overrides ignore missing stubs for `sklearn.*`, `imblearn.*` only |
| `docs/evidence/data_hst_smotetomek.py` | done, ran (Mac, 84 + 179 + 194 s, peak RSS 1.6 GiB) | H-ST pre-registered in commits f317215/cc64496; sidecars `results/logs/data_hst_smotetomek_590ae2c1d6504c28.json` (NSL-KDD, CIC-IDS2017) and `..._e508e1d6117c326b.json` (CSE); outcome DEV-23 |
| `src/apt_ids/split/` | done (M4a, session 20) | `splitters.py`: `SplitResult` (mode, seed, fold, positional `train_idx`/`test_idx`, class counts per side, `summary()`), `paper_mode_split(y, seed, test_size=0.3)`, `honest_mode_folds(y, seed, k=5)` (generator; raises if a class has < k rows). Labels in, indices out; depends on `util` only. 21 tests in `tests/unit/test_splitters.py` |
| `src/apt_ids/models/` | done (M4b, session 21) | `create(name, ModelConfig(n_jobs, forbidden_columns, deep), seed)`; `PAPER_MODEL_NAMES` (14) + `hybrid_proba_avg`. Baselines = library defaults + `random_state`; `svm` linear, `kernel_svm` rbf, `naive_bayes` Gaussian. Input guard rejects non-numeric / forbidden / non-finite columns and column drift. DL needs the `dl` extra (torch 2.14.1). 76 tests. sklearn 1.9 warns that `SVC(probability=True)` is deprecated (removed in 1.11); pinned, harmless for now |
| `src/apt_ids/eval/`, `bench/`, `util/environment.py` | done (M5, session 22) | `eval.metrics` (`evaluate`, `summarize`; undefined ratios `None`), `eval.run_classifier`; `bench.harness` (typed `RunResult`, spy-tested leakage invariants), `bench.study` (frozen YAML + named runs `paper-sN`, `honest-U-sN`, `honest-B-sN`), `bench.runlog` (one JSON per run in `results/logs/`, config hash without paths), `bench.report` (RESULTS lines, gap table). Scripts: `scripts/run_nsl_kdd.py` (`--runs`, `--stages-only`), `scripts/report_nsl_kdd.py`. Frozen spec: `configs/nsl_kdd_m5.yaml`, DEV-29. Session 23 (DEV-30): `bench/{loaders,guard,cli}.py` (dataset = study config: `sampling`, `keep_source_files`, `keep_categories`; clean-tree guard), `scripts/run_unsw_nb15.py`, `configs/unsw_nb15_m5.yaml`, `scripts/report_study.py`, `models/svc.py` (`CappedSvc`, 10^8 cap), `preprocess/rows.restrict_rows`. Session 25 (DEV-32): `bench/streaming.py` (`PresampledDataset`, `load_cse_cic_ids2018`), study key `one_hot_columns` (strict, hashed only when set), `RunResult.one_hot`, `bench/guard.py` disk guard, `configs/cse_cic_ids2018_m5.yaml`, `scripts/run_cse_cic_ids2018.py`. Session 24 (DEV-31): `cic_ids2017` in `bench/loaders.py`, `configs/cic_ids2017_m5.yaml`, `scripts/run_cic_ids2017.py`, `FeatureReport.mi_ranking` (in the run log), MI top-10 / Fwd Header Length report lines |
| `bench/{ablation,analysis,m6b_report,ablation_cli}.py`, `scripts/{run_m6b,report_m6b}.py`, `configs/m6b_analysis.yaml` | done (M6b, session 26, DEV-33) | `plan_folds` (one real-row fold assignment for all arms), `run_unit` (arms H0 / H1 / L\*, views natural / P / all / real / real_P, variant `ablation`), `fit_feature_steps` (extracted from the harness), `balance.smote_tomek_marked` (synthetic mask from `tomek_.sample_indices_`, verified at run time), `split.{synthetic_fold_assignment,prevalence_matched_indices}`, `eval.{balanced_accuracy,run_classifier_views}`; unit logs `results/logs/m6b_*.json` (18, ada, commit cc56b13); CSVs `results/analysis/m6b_*.csv`. 37 new tests |
| `bench/{tables,figures,curves,curves_cli,emit}.py`, `scripts/{run_curves,emit_m7a}.py`, `eval.metrics.curve_grids` | done (M7a, session 27, DEV-34) | `TableCell` + `verify_provenance` (log SHA-256 / RESULTS.md line per cell), Tables 7-11 as md / tex / csv, 23 figures (PNG + SVG + JSON sidecar, palette validated), curve runs (`paper-s0`, arm-U fold 0 per dataset) and `compare_logs` gate. 37 new tests (692 in all) |
| `features/{shap_importance,ranking}.py`, `bench/{shap_units,shap_cli,shap_tables,shap_figures}.py`, `scripts/run_shap.py`, `emit_shap` | done (M7b, session 29, DEV-36) | TreeExplainer class 1 in native space (RF probability, XGBoost log-odds, never added); unit logs `results/logs/shap_*.json` (ada); per-feature aggregates only, swarm is binned (no per-row values committed); gate vs the committed `run_*` log exact. 36 new tests |
| Every other `src/apt_ids/*` package | none left | `Makefile` still has `setup`, `test`, `lint` only |
| `data/raw/cse_cic_ids2018/` | acquired `[VERIFIED-DATA]` (session 16) | 10 processed daily CSVs (6,886,649,507 B), read-only, git-ignored, on **both** the Mac (`data/raw/cse_cic_ids2018/`, 6.7 GiB free after) and ada (`~/apt-ids-data/cse_cic_ids2018/`). origin_status official-live (anonymous S3, one source); per-file S3 multipart ETag recomputed = listing (10/10), Mac and ada SHA-256 manifests identical. `docs/evidence/cse_cic_ids2018_integrity.py` exit 0 (`--host mac`, `--host ada`; sidecars `results/logs/cse_cic_ids2018_integrity_{mac,ada}_db9f02f335fa231f.json`). 16,233,002 records = paper Table 2 sum **only if** the 59 repeated header lines are counted (data rows 16,232,943). See DEV-notes below |
| `data/raw/nsl_kdd/` | acquired `[VERIFIED-DATA]` | 4 `.txt` files, read-only; `docs/evidence/nsl_kdd_integrity.py` exit 0 (sidecar `results/logs/nsl_kdd_integrity_0e9e90d54ec8d71d.json`). `[VERIFIED-DATA]` class counts (session 9) equal the recalled ones. origin_status MIXED: Test+, Test-21, Train+_20Percent official-archived (Wayback of nsl.cs.unb.ca) + 4-5 GitHub copies; **Train+ mirror-corroborated only** (5 identical GitHub copies). Official 2019 `NSL-KDD.zip` never archived. Recalled line counts 125,973 / 22,544 **matched** (no recalled_mismatch). |
| `data/raw/unsw_nb15/` | acquired `[VERIFIED-DATA]` | official-live (anonymous SharePoint share linked from the official page). All 11 files are now on the Mac (the 4 raw CSVs were copied in session 13) **and** on ada (`~/apt-ids-data/unsw_nb15/`). `docs/evidence/unsw_nb15_integrity.py` exit 0 (`--host mac`, `--host ada --base DIR`). Licence: academic use, no redistribution grant, cite 5 papers (README) |

## Next task

**Owner review, then the owner's decisions. The project is complete pending that review.** Nothing is pushed; no LICENSE exists. A session only starts from a new scoped prompt (CLAUDE.md section 2b rule 1); candidates are `docs/OPEN_ITEMS.md` (G1-G15, H1-H12).

**Owner-only decisions** (full table with defaults: `docs/OPEN_ITEMS.md` section 1):

- D1 push / remote (default: stay local) · D2 LICENSE (none) · D3 repository visibility (private) · D4 publication of the findings (do not publish)
- D5 course or institute policy on AI-assisted work and how to disclose it · D13 fill every `TODO-owner` placeholder in `docs/report/` (including the new M9 section) and decide whether the M9 result goes into the write-up
- D12 personal identifiers in committed files and in commit metadata, before any push (item H11; the history is untouched) · D9 keep the SVG figures · D10 commit sanitised Slurm templates
- D6 reopen Q4, D7 acquire the labelled-flows CIC-IDS2017 files (G1), D8 an evidence-tag legend in CLAUDE.md, D11 which stretch milestones (M10-M12) to run
- The owner's own review checklist is `docs/AUTHORSHIP.md` section 3.

Facts a later session needs: documents regenerate with `python scripts/build_docs.py` and are verified by `make check-docs` (generated blocks, `docs/doc_claims.csv` number trace, links, paths, LaTeX syntax, privacy); everything else regenerates with `python scripts/emit_m7a.py` (exit 4 = a curve gate MISMATCH), M9 with `python scripts/report_m9.py`; SHAP logs come from `scripts/run_shap.py --dataset D` on ada (exit 5 = a sanity gate failed).
Compute notes: **heavy runs go to ada** (the Mac has ~14 GiB free). ada: `module load u22/python/3.12.15` only inside a Slurm job on partition `u22` (account research, qos low; earlier studies 2 CPUs / 8 GiB per job; M9 used `--mem=14G`, which gives 5 CPUs; **only two jobs run at a time**; at most 5 queued); venv `~/venvs/apt_ids`, clone `~/apt-ids-m5b` (update with `git bundle create F main` (no `-q`), `scp`, then `git fetch F main:refs/heads/NAME; git checkout -B main NAME`), data `~/apt-ids-data/{nsl_kdd,unsw_nb15,cic_ids2017,cse_cic_ids2018}`, job templates `~/m6b_run.sbatch`, `~/m7a_run.sbatch`, `~/m7ar_run.sbatch`, `~/m7b_run.sbatch` (usage in headers). **One `--out-dir` and one Slurm `--output` per job, both OUTSIDE the clone, submitted from `~`.** Copy logs back with `rsync "ada:DIR/shap_*.json" results/logs/` (quote the remote glob).

## Blockers

None.

### Official pages observed 2026-10-01 (session 11, nothing downloaded)

| Dataset | Page | Availability | Mechanism | Licence | Wayback |
|---|---|---|---|---|---|
| CIC-IDS2017 | unb.ca/cic/datasets/ids-2017.html live | **gated** (registration; owner registered, session 14) | download.php answers 403 without the registered session | "publicly available for researchers", cite ICISSP 2018 paper | page yes (2017-12 .. 2026-09) |
| CSE-CIC-IDS2018 | unb.ca/cic/datasets/ids-2018.html live | **live, ungated; acquired session 16** | `s3://cse-cic-ids2018/` anonymous (HTTPS works; no aws CLI needed): 10 processed CSVs, 6.41 GiB | redistribute/mirror allowed with citation + link to registry.opendata.aws/cse-cic-ids2018 | page yes (2018-09 .. 2026-07) |

## Open questions

| # | Question | Blocks | Resolve by |
|---|---|---|---|
| Q4 | **Open, time-boxed (planner, session 20):** paper n_final not reproduced; NEAR on CSE and CIC-IDS2017 sample-then-clean, REFUTED on NSL-KDD (DEV-23); NSL-KDD .463 and UNSW .555 test prevalence unexplained (F5: imblearn-default SMOTETomek always ends at .5000). **Size forensics stops**: no new session unless a new concrete clue (new source evidence) is logged first | nothing (M3 tolerance only) | a new logged clue |

## Carried debt

- Frozen evidence scripts: every `docs/evidence/data_*.py` whose SHA-256 matches a committed sidecar (cic_ids2017, cse_cic_ids2018, hst_smotetomek, nsl_kdd, nsl_kdd_perfile, unsw_nb15, unsw_nb15_raw_blanks) must not be edited; `make lint` gives them per-file E501 ignores (pyproject). `ruff format --check` covers `src`, `tests` only. The two UNSW frozen sidecars describe the pre-Q7 loader contract (DEV-19 Am. 3): do not regenerate them without a new pre-registration.
- `preprocess/` has no `ConstantColumnDropper` (honest_mode order, ARCHITECTURE).
- Run logs record `git.dirty`: commit report tooling before a run so it reads false.
- M6b report code (`bench/m6b_report.py`, `scripts/report_m6b.py`) gained the single-fit MI top 10 and the ablation RESULTS lines after the runs (commit C); it reads logs only; its three M5-derived CSVs were refreshed in session 28.
- `results/logs/superseded/` holds the Mac `honest-B-s0` log of the first UNSW run (DEV-30 Am. 1) and, since session 28, the 8 Mac-made NSL-KDD / UNSW-NB15 logs (DEV-35); diagnostics only, never read by the table builders; `scripts/run_nsl_kdd.py` stays byte-identical to its M5 freeze (no run guard; `scripts/report_nsl_kdd.py` is the NSL-KDD reporter).
- Disk guard: built in session 25 (`bench/guard.py::check_free_space`, `--min-free-gib`, default 2.0; the generalized runner only: `scripts/run_nsl_kdd.py` stays frozen without it).
- Privacy debt (H11): old session files, the UNSW provenance JSON and the git author metadata hold personal identifiers (the owner's cluster login and e-mail, a tokenised UNSW share URL, a dataset author's account); recorded, history untouched, owner decision D12 before any push.
- Open housekeeping in `docs/OPEN_ITEMS.md`: `make repro` / `make honest` / `make data` not implemented (H1), `ConstantColumnDropper` not built (H2), ROADMAP box states of M2-M7 not reconciled (H4), `make check-docs` not part of `make test` / `make lint` (H10).
- Unfixed noise: shap emits `PendingDeprecationWarning`s on import (matplotlib colormap API); harmless.

## Risks

| Risk | Impact | Mitigation |
|---|---|---|
| NSL-KDD/UNSW post-sampling sizes and prevalence unexplained (DEV-10, Q4); CIC-IDS2017 Table 4 reproduced but its balanced n is not | `paper_mode` numbers may not land on Tables 8-10 | `docs/EXPERIMENTS.md` reports achieved-vs-paper counts; CSE Table 3 is the only exact-match target |
| No seed/version anywhere in the paper | exact-number claims beyond trend and ranking are unfounded | stated as a ceiling in CLAUDE.md §4b and `docs/EXPERIMENTS.md` |
| Remaining `[RECALLED]` facts are dataset class counts and the NSL-KDD 40% figure | a wrong recollection would propagate | tagged in place; verify at M2 against the real files |
| `constraints.txt` is a macOS arm64 / Python 3.14 resolution | may not install elsewhere unchanged | header records the platform; regenerate per platform and note it |

---

## Maintenance rule

This file is **replaced, not appended.** At session end:

1. Rewrite the tables above so they describe reality *now*.
2. Delete anything resolved. A closed question leaves this file entirely — its reasoning lives in
   the session log that closed it.
3. Do not paste benchmark output here. One aggregate number max; details go to `RESULTS.md`.
4. Do not paste narrative here. Narrative goes to `sessions/`.
5. If you are about to add a fifth row to a table that already has ten, something is being
   tracked at the wrong granularity — move it to `docs/ROADMAP.md`.

**Why the cap exists:** we run one session per task, so this file is read at the start of *every*
session. A 200-line file costs seconds. Left to grow it becomes a few thousand lines of
mostly-resolved history, gets skimmed instead of read, and stops working precisely when the
project is complex enough to need it. Pruning it is part of the task, not cleanup after the task.

## Boundaries with other docs

| File | Holds | Volatility |
|---|---|---|
| `PROJECT_STATE.md` | what is true right now | rewritten every session |
| `docs/ROADMAP.md` | the plan, M0–M12, checkboxes | ticked, rarely restructured |
| `RESULTS.md` | every benchmark ever run, one line each | append-only |
| `sessions/` | what happened in each session | append-only, one file per session |
| `docs/DEVIATIONS.md` | departures from the paper | append-only (amendments added under the original) |
| `docs/PAPER_NOTES.md` | the GAP/FLAW/FINDING inventory | stable; findings filled in as measured |
| `CLAUDE.md` | how to work here | near-stable |

If a fact could go in two of these, it goes in exactly one — the leftmost row that fits.
