# Project State

> **Current truth only.** Not a history. History lives in `sessions/` and `RESULTS.md`.
> **Hard cap: 200 lines.** If this file exceeds it, the fix is to *delete resolved content*,
> not to add a summary. See the maintenance rule at the bottom.

**Last updated:** 2026-10-06 · **Milestone:** M1 done; M2a-M2d done (all four loaders + S1 checks); M3 done; `models/` built (session 21); `eval/` (metrics, run_classifier) and `bench/` (harness, run log, study, report, generalized runner, streaming S1 path) built and run on all four datasets: NSL-KDD (s22), UNSW-NB15 (s23), CIC-IDS2017 (s24), CSE-CIC-IDS2018 (s25); `features/` (SHAP), `eval/roc.py`, `bench/emit.py` not started · **Sessions completed:** 25

---

## One-line status

M0 docs and the M1 skeleton exist (`make setup`, `make test`, `make lint`; versions pinned in `constraints.txt`, session-04 file).
All four datasets are acquired and `[VERIFIED-DATA]`; their loaders and pre-registered checks ran (sessions 9-18). Reproduced exactly at S1:
NSL-KDD Table 5 (per-file f = 0.4, post-hoc, replicated), CIC-IDS2017 Table 4 (per-file f = 0.02; global scope misses one Benign row),
CSE-CIC-IDS2018 Table 3 (all four rules, scopes not discriminable). UNSW-NB15 Table 6 is **not reproduced** by any rule tried (sessions 13, 18).
Session 25 (M5d): fourth and last end-to-end run, **CSE-CIC-IDS2018** (DEV-32): S0 (16.23 M rows) is **streamed** straight to S1 (f = 0.002 per file, 32,464 rows = Table 3) by `bench/streaming.py` (`PresampledDataset`, peak RSS 1.04 GiB), sample-then-clean (S2 about 30.6k), **explicit one-hot of the numeric `Protocol`** (strict study key `one_hot_columns`; codes found 0, 6, 17), 15 models, `paper_mode` seeds 0-2 and `honest_mode` arms U/B x 5 folds, all on ada (summed wall 29.2 h, arm B alone 20.5 h); 45 `measured` lines; the disk-space guard (`bench/guard.py`, default 2 GiB) is built. Headline, no more: `paper_mode` F1 is above Table 7 for 5 of 13 models with a number and below for 8 (hybrid_combo -0.019); honest minus `paper_mode` is negative for all 14 models with a number in both arms, but test prevalence differs (.5015 vs .1470 vs the paper's .498); `hybrid_combo` does not beat RF/XGBoost; **`svm` is NOT RUN in 3/3 `paper_mode` runs, 1/5 arm U and 5/5 arm B folds** (10^8 cap). `Dst Port` ranks 1st by MI in all three seeds. 618 tests, `make lint` clean. **All four dataset runs are done.**
Session 24 (M5c): third end-to-end run, **CIC-IDS2017** (78-feature `MachineLearningCVE` S0, f = 0.02 per file, sample-then-clean, 15 models, `paper_mode` seeds 0-2 and `honest_mode` arms U/B x 5 folds, all on ada; 45 `measured` lines; DEV-31). **The paper's `Protocol` one-hot has no column to act on** (our S0 has no `Protocol`; the feature set is one column narrower than the paper's). `Destination Port` stayed a feature and ranks 1st by MI in all three seeds; `Fwd Header Length` survives Pearson in seeds 0-1 but neither copy does in seed 2. Headline, no more: `paper_mode` F1 is above Table 8 for 9 of 14 models and below for knn, adaboost, naive_bayes and `hybrid_combo` (-0.033); honest minus `paper_mode` is negative for 14/15 (arm U) and 15/15 (arm B) but test prevalence differs (.5002 vs .1834 vs the paper's .502); `hybrid_combo` does not beat RF/XGBoost; `svm` hit the 10^8 cap in 7 of 13 runs/folds (1/3, 3/5, 2/5 converged). 571 tests, `make lint` clean.
Session 23 (M5b): second end-to-end run, **UNSW-NB15** (partition C2 = testing file, seven Table 6 classes, no sampling; **Table 6 not reproduced**; DEV-30), 15 models, `paper_mode` seeds 0-2 (Mac) and `honest_mode` arms U/B x 5 folds (ada, Slurm); 45 `measured` lines. The linear `svm` stalled on arm U (libsvm Platt-scaling subset at seed 0), so DEV-30 Amendment 1 caps `svm`/`kernel_svm` at 10^8 libsvm iterations and records a capped fit as NOT RUN: `svm` is 3/5 folds in both arms, nothing else failed. Headline, no more: `paper_mode` F1 is below Table 10 for 14 of 14 models (opposite sign to NSL-KDD), honest minus `paper_mode` is negative for every model (-0.009 to -0.074) but test prevalence differs (.4988 vs .3603 vs the paper's .555), `hybrid_combo` does not beat RF/XGBoost. The run guard (`bench/guard.py`) refuses a model run on a dirty git tree; `report_study.py` refuses dirty logs. 551 tests, `make lint` clean.
Session 22 (M5): `eval/metrics.py` (the only metric code; `paper_auc (hard-label, F1)` kept apart from `roc_auc`/`pr_auc`), `bench/harness.py` (`run_paper_mode`, `run_honest_mode` arms U/B), `bench/{runlog,study,report}.py`, `util/environment.py`; DEV-29 froze the spec before any real number (commit e63a400).
First end-to-end run: NSL-KDD, 15 models, `paper_mode` seeds 0-2 and `honest_mode` arms U/B x 5 folds, all on the Mac in 46 min, **no model NOT RUN**; 45 `measured` lines in `RESULTS.md`, gap summary in the session file. Headline, no more: `paper_mode` F1 is above Table 9 for 13 of 14 models (hybrid_combo is below), honest minus paper_mode is small (-0.0075 to +0.0021), hybrid_combo does not beat RF/XGBoost on F1. 516 tests, `make lint` clean (now covers `scripts/`).
Session 21 (M4b): `models/` built: `registry.py` (14 paper models + `hybrid_proba_avg`), `hybrid.py` (`HybridCombo` on the real combo **0.1.3**, `HybridProbaAvg`), `deep.py` (PyTorch CNN/ANN/MLP, `DeepConfig`), `base.py` (`Classifier`, `InputGuard`).
Q3 decided (DL baselines implemented, our own measurements, DEV-26) and Q5 closed (combo pinned 0.1.3, DEV-28); hybrid variants DEV-27. 468 tests pass, `make lint` clean. `make setup` now installs `.[dev,dl]`.
Session 20 (M4a): `split/splitters.py` built (`paper_mode_split` = one shuffled UNSTRATIFIED 70:30 split, DEV-24; `honest_mode_folds` = stratified k-fold on
unbalanced S2, fit/SMOTETomek on the train fold only, DEV-25); finding **F5** recorded (`docs/PAPER_NOTES.md` §3.2); `make lint` now covers `docs/evidence`;
`unsw_nb15.load_raw` marks the six identifiers as metadata (Q7 done, DEV-19 Am. 3). 392 tests pass, `make lint` clean.
Session 19 (M3): the stateless row filters, the fitted steps (one-hot, Pearson, MI, scaler) and the SMOTETomek wrapper are built and the pre-registered **H-ST test is NOT SUPPORTED**: sample -> clean -> SMOTETomek (imblearn defaults) gives
n_final 61.4k for NSL-KDD (window 57,771-57,773, REFUTED), 83.4k / 89.1-89.4k for CIC-IDS2017 (D3(a) REFUTED, D3(b) NEAR) and 51.5-51.9k for
CSE (window 51,941-51,943, NEAR); the final share is exactly .5 in every run, so the NSL-KDD .463 and UNSW .555 prevalences are not
explained by balancing (DEV-23, F5: this holds for imblearn defaults only). Q8 (UNSW `paper_mode` = partition files) and Q7 (UNSW identifiers are metadata) are decided (DEV-19 Am. 2/3).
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
| Every other `src/apt_ids/*` package | **not started** | `features/` (SHAP), `eval/roc.py`, `bench/emit.py`; per `docs/ROADMAP.md` |
| `data/raw/cse_cic_ids2018/` | acquired `[VERIFIED-DATA]` (session 16) | 10 processed daily CSVs (6,886,649,507 B), read-only, git-ignored, on **both** the Mac (`data/raw/cse_cic_ids2018/`, 6.7 GiB free after) and ada (`~/apt-ids-data/cse_cic_ids2018/`). origin_status official-live (anonymous S3, one source); per-file S3 multipart ETag recomputed = listing (10/10), Mac and ada SHA-256 manifests identical. `docs/evidence/cse_cic_ids2018_integrity.py` exit 0 (`--host mac`, `--host ada`; sidecars `results/logs/cse_cic_ids2018_integrity_{mac,ada}_db9f02f335fa231f.json`). 16,233,002 records = paper Table 2 sum **only if** the 59 repeated header lines are counted (data rows 16,232,943). See DEV-notes below |
| `data/raw/nsl_kdd/` | acquired `[VERIFIED-DATA]` | 4 `.txt` files, read-only; `docs/evidence/nsl_kdd_integrity.py` exit 0 (sidecar `results/logs/nsl_kdd_integrity_0e9e90d54ec8d71d.json`). `[VERIFIED-DATA]` class counts (session 9) equal the recalled ones. origin_status MIXED: Test+, Test-21, Train+_20Percent official-archived (Wayback of nsl.cs.unb.ca) + 4-5 GitHub copies; **Train+ mirror-corroborated only** (5 identical GitHub copies). Official 2019 `NSL-KDD.zip` never archived. Recalled line counts 125,973 / 22,544 **matched** (no recalled_mismatch). |
| `data/raw/unsw_nb15/` | acquired `[VERIFIED-DATA]` | official-live (anonymous SharePoint share linked from the official page). All 11 files are now on the Mac (the 4 raw CSVs were copied in session 13, SHA-256 equal to the provenance record; Mac free disk then 2.9 GiB) **and** on ada `/home2/sukhraj.singh/apt-ids-data/unsw_nb15/`. `docs/evidence/unsw_nb15_integrity.py` exit 0 (`--host mac`, `--host ada --base DIR`). Licence: academic use, no redistribution grant, cite 5 papers (README) |

## Next task

**M6 (the brief's name; `docs/ROADMAP.md`'s "M6" is the already-built DL baselines, so tick the honest-analysis boxes under M7/M8 or add a new heading): the honest-mode analyses, on ada, one scoped prompt per analysis if it does not fit one session.** (1) **Leakage ablation** separating the SMOTETomek-before-split effect from the test-prevalence change: same S2 frames, evaluate on test sets of equal prevalence (e.g. paper_mode-style balanced test vs natural test) with and without the leak, so that "honest minus paper_mode" is no longer a mix (all four datasets' logs already hold the fold/test counts). (2) **`Dst Port` / `Destination Port` ablation** (DEV-08): rerun with the port column removed, both modes, all four datasets (UNSW/NSL-KDD have no such column: say so; CIC-IDS2017 `Destination Port`, CSE `Dst Port`); it ranks 1st by MI on both CIC datasets. (3) **Hybrid-variant comparison note** (`hybrid_combo` vs `hybrid_proba_avg` vs RF/XGBoost, all four datasets, from existing logs; descriptive). Constraints as before: DEV entry first, scoped prompt in `sessions/`, clean tree, no tuning, `svm` cap and NOT RUN, no data committed, do NOT run `data_cic_ids2017.py --write-sidecar`.
Compute notes: **heavy runs go to ada** (the Mac has ~13 GiB free but little margin). ada: `module load u22/python/3.12.15` only inside a Slurm job on partition `u22` (account research, qos low; 2 CPUs / 8 GiB per job; **the QoS runs only two jobs at a time**, the rest queue `QOSMaxCpuPerUserLimit`); venv `~/venvs/apt_ids`, clone `~/apt-ids-m5b` (update with `git bundle create F main` (no `-q`), `scp`, then `git fetch F main:refs/heads/NAME; git checkout -B main NAME`), data `~/apt-ids-data/`, job script template `~/m5d_run.sbatch` (data SHA-256 check, unit tests, run; usage in its header). **One `--out-dir` and one Slurm `--output` per job, both OUTSIDE the clone, submitted from `~`.** Waiting: a `run_in_background` ssh loop ends at its 2 h timeout (not when jobs end): re-arm and re-check `squeue`. `svm` dominates wall time (capped Platt-scaling fits take 0.6-7.4 h each on CSE). Copy logs back with one `rsync --include='*/' --include='run_<ds>_*.json' --exclude='*'`. In zsh quote or avoid remote globs.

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
- `eval/roc.py` (ROC curve points for the figures), `bench/emit.py`, SHAP are not built. Run logs record `git.dirty`: commit report tooling before a run so it reads false.
- `results/logs/superseded/` holds the Mac `honest-B-s0` log of the first UNSW run (diagnostic only, DEV-30 Am. 1); `scripts/run_nsl_kdd.py` stays byte-identical to its M5 freeze (no run guard; `scripts/report_nsl_kdd.py` is the NSL-KDD reporter).
- Disk guard: built in session 25 (`bench/guard.py::check_free_space`, `--min-free-gib`, default 2.0; the generalized runner only: `scripts/run_nsl_kdd.py` stays frozen without it).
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
| `docs/ROADMAP.md` | the plan, M0–M11, checkboxes | ticked, rarely restructured |
| `RESULTS.md` | every benchmark ever run, one line each | append-only |
| `sessions/` | what happened in each session | append-only, one file per session |
| `docs/DEVIATIONS.md` | departures from the paper | append-only (amendments added under the original) |
| `docs/PAPER_NOTES.md` | the GAP/FLAW/FINDING inventory | stable; findings filled in as measured |
| `CLAUDE.md` | how to work here | near-stable |

If a fact could go in two of these, it goes in exactly one — the leftmost row that fits.
