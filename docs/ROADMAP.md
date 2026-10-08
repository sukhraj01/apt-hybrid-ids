# Roadmap

Status legend: `[ ]` not started · `[~]` in progress · `[x]` done

**Current state: M0-M9 done, and the final consistency pass (session 32, called "M10" in its brief) done; the project is complete pending the owner's review and the publication decisions (`docs/OPEN_ITEMS.md`).**

---

## M0 — Scaffold `[x]`

- [x] Directory tree
- [x] `CLAUDE.md`
- [x] `docs/PAPER_NOTES.md`, `NOTATION.md`, `ALGORITHMS.md`, `ARCHITECTURE.md`,
      `DEVIATIONS.md`, `EXPERIMENTS.md`, `ROADMAP.md`
- [x] `README.md`, `.gitignore`
- [x] `PROJECT_STATE.md`, `RESULTS.md` pre-populated with every `paper_reported` number
- [x] `sessions/_TEMPLATE.md`
- [x] Empty package tree (`src/apt_ids/{util,data,preprocess,balance,features,models,eval,bench}`)
      with `__init__.py`; `tests/{unit,integration}`, `configs/`, `scripts/`,
      `data/{raw,processed}`, `results/{tables,figures,logs}` with `.gitkeep`
- [ ] `pyproject.toml`, `Makefile` — deferred to M1 (CLAUDE.md §5 documents the contract they
      must satisfy; no implementation code lands in M0)

**Exit:** clone → every doc cross-references cleanly (symbols in NOTATION.md match references in
ALGORITHMS.md match module names in ARCHITECTURE.md; every DEVIATIONS.md ID is cited from
PAPER_NOTES.md; every EXPERIMENTS.md number has a RESULTS.md line). **Met.**

---

## M1 — Project skeleton `[x]`

- [x] `pyproject.toml` — `scikit-learn`, `xgboost`, `imbalanced-learn`, `shap`, `pandas`, `numpy`,
      `matplotlib`, `pyyaml`, `pytest`, `ruff`, `mypy`
- [x] `Makefile` — `setup`, `test`, `lint` targets only (the rest land with the modules they run)
- [x] `src/apt_ids/util/` — `config.py`, `logging.py`, `seeding.py`, `serialization.py`
- [x] Tests for `util/`
- [x] `make setup` works, `make test` green (util tests only, not an empty suite)

**Exit:** clone → `make setup` → `make test` passes.

---

## M2 — Data layer `[ ]`

- [ ] `data/cic_ids2018.py` — Table 2's 10-file load, `frac=0.002` chunked stratified sampling,
      the `02-20-2018.csv`-only column drop (§3.2)
- [x] `data/cic_ids2017.py` — S0-only loader (DEV-21); Table 4 reproduced exactly by per-file f = 0.02 (DEV-03 Amendment 2)
- [x] `data/nsl_kdd.py`, `data/unsw_nb15.py`
  - [x] M2a — NSL-KDD loader, stratified sampler, pre-registered checks D0-D3 (session 09); per-file check E1-E3 (session 10)
  - [x] Q6 contract (session 12): `source_file`, `metadata_columns`, `feature_columns()`, `stratified_sample(within=, rounding=)`, S0-only loaders
  - [x] M2b — UNSW-NB15: official page check, acquisition under §2b rules 5-6, loader
    - acquisition done (session 11); loader (partition + raw sources, DEV-19) and pre-registered checks D0-D2 done (session 13): recalled counts confirmed, Table 6 NOT reproduced (D1 NOT-FOUND), H-nobalance REFUTED (D2). Still open: which source `paper_mode` uses (Q8), identifier columns (Q7)
  - [x] M2c — CIC-IDS2017 acquisition (session 14, `[VERIFIED-DATA]`), loader (DEV-21) and pre-registered checks D0-D3 (session 15)
    - Table 4 reproduced EXACTLY at S1 by per-file scope, f = 0.02, both roundings; global scope misses by one Benign row; the DEV-16 Amendment 3 prediction held (DEV-03 Amendment 2, DEV-16 Amendment 4). Post-sampling size not explained (H-ST, M3)
  - [x] M2d — CSE-CIC-IDS2018 acquisition (session 16, `[VERIFIED-DATA]`), chunked streaming loader (DEV-22), shared selection rule + streaming sampler (DEV-18 Am. 3) and pre-registered checks D0-D3 (session 17)
    - Table 3 reproduced EXACTLY at S1 by all four rules (global and per-file, both roundings): the data cannot discriminate the scopes (DEV-16 Am. 5). Table 2 matches the data in 31/31 cells; the 59 header lines are the only gap to the stated rows. Balanced n (F4) not explained (H-ST, M3)
- [ ] All four loaders share one return contract (`docs/ARCHITECTURE.md` §data)
- [ ] Tests: schema per dataset, achieved sample counts vs. Tables 2–6, natural positive rate
      computed and logged for every dataset (feeds DEV-14 later)

**Exit:** every loader runs against real downloaded data (`make data`, manual + checksum) and
produces the row/column counts documented in `docs/EXPERIMENTS.md` or an explicit, logged
divergence.

---

## M3 — Preprocessing + balancing `[ ]`

- [x] `preprocess/rows.py` (stateless row filters) and `preprocess/features.py` (one-hot, Pearson, MI top-k, scaler), session 19; replaces the planned `cleaning.py`/`labels.py`/`scaling.py` (binary labels are made by the loaders); `ConstantColumnDropper` not built
- [x] `balance/smote_tomek.py` (session 19) — `fit_resample` only, no `mode` parameter; the `paper_mode`/`honest_mode` run order lives in `bench/harness.py` (DEV-01, ARCHITECTURE D3)
- [x] Required `preprocess/` test (Q10, DEV-21 Am. 1; `tests/unit/test_preprocess_leakage.py`): both `Fwd Header Length` columns survive S0; exactly one survives
      preprocess (the Pearson > 0.90 filter); the test asserts it
- [x] `split/splitters.py` — `paper_mode_split` (DEV-24, DEV-02), `honest_mode_folds` (DEV-25, DEV-13), session 20; `tests/unit/test_splitters.py` covers partition, `ceil(0.3 n)`, seed determinism, per-fold stratification, a spy proving only train rows reach `fit`, and metadata never in matrices. D6 (ii) and (iv) are proven at the harness, not here
- [x] Session 20 debt: `make lint` covers `src`, `tests` and `docs/evidence` (frozen hash-matched scripts carry per-file E501 ignores); `unsw_nb15.load_raw` marks the six identifiers as `metadata_columns` (Q7)
- [ ] Tests: binary-label aggregation correctness, `paper_mode` balance-before-split order is
      verifiably different data from `honest_mode`'s balance-after-split (needs `bench/harness.py`), CSE-CIC-IDS2018's
      balanced count lands near 25,971/25,971 (Figure 7): **measured** (H-ST, DEV-23): classes equal, 25,736-25,934 per class, 37-235 below; not asserted in a test yet
- [ ] Tests, leakage invariants (`docs/ARCHITECTURE.md` D6): (i) every fitted step's learned
      state is unchanged when held-out rows are perturbed; (ii) in `honest_mode` no held-out row
      index reaches the resampler; (iii) after row cleaning zero duplicate rows remain; (iv) for
      the same seed `paper_mode` and `honest_mode` yield different train/test row sets

**Exit:** for CSE-CIC-IDS2018, `paper_mode`'s balanced-then-split pipeline produces equal class
counts after SMOTETomek (S3), a balanced `n` near 51,942 and a test set near 15,583 (S4), each
within a tolerance recorded in `docs/EXPERIMENTS.md` — not exact, because the cleaning outcome is
unknown (`docs/ARCHITECTURE.md` D5; DEV-02's empirical check).

---

## M4 — Feature selection `[ ]`

- [ ] `features/correlation.py` — Pearson >90% drop, documented scan-order convention
- [ ] `features/mutual_info.py` — top-30 (CSE-CIC-IDS2018/CIC-IDS2017), extended per DEV-04 to
      NSL-KDD/UNSW-NB15
- [ ] Tests: CSE-CIC-IDS2018 lands near "40 features after correlation, top 30 by MI" (§3.2);
      CIC-IDS2017 near "36 features, top 30"

**Exit:** `features/mutual_info.py`'s top-3 for CSE-CIC-IDS2018 and CIC-IDS2017 roughly match the
paper's own (Target 5, `docs/EXPERIMENTS.md`), with any divergence explained, not hidden.

---

## M5 — Baseline models + hybrid `[ ]`

- [x] `models/base.py` — the `Classifier` protocol (+ `InputGuard`; session 21)
- [x] `models/registry.py` — all 10 non-hybrid, non-DL models, library defaults (DEV-05; `baselines.py` became part of the registry; session 21)
- [x] `models/hybrid.py` — `HybridCombo` (combo 0.1.3, OR rule) and `HybridProbaAvg` (DEV-27, DEV-28; session 21)
- [x] `eval/metrics.py`, `eval/run_classifier.py` (session 22, DEV-29); [x] curve points for the figures (`eval.metrics.curve_grids`, M7a, DEV-34; no separate `eval/roc.py`)
- [x] Tests: `eval.metrics` against Eq. 1–6 on hand-constructed confusion matrices (including a
      regression test that would have caught DEV-07 — Eq. 4 applied to P=93.84/R=99.66 must not
      equal R)

- [x] First end-to-end run, NSL-KDD, all 15 models, `paper_mode` (3 seeds) + `honest_mode` arms U/B (5 folds), session 22 (45 `measured` lines in `RESULTS.md`; CSE-CIC-IDS2018, CIC-IDS2017, UNSW-NB15 not yet run)
- [x] Second end-to-end run, UNSW-NB15 (partition C2, Table 6 not reproduced), all 15 models, `paper_mode` (3 seeds) + `honest_mode` arms U/B (5 folds), session 23, DEV-30 + Amendment 1 (libsvm 10^8 iteration cap; 45 `measured` lines in `RESULTS.md`; CSE-CIC-IDS2018 and CIC-IDS2017 not yet run)
- [x] Third end-to-end run, CIC-IDS2017 (78-feature `MachineLearningCVE` S0, `Destination Port` still a feature, no `Protocol` column), all 15 models, `paper_mode` (3 seeds) + `honest_mode` arms U/B (5 folds), all on ada, session 24, DEV-31 (45 `measured` lines; `svm` capped in 7 of 13 runs/folds)
- [x] Fourth end-to-end run, CSE-CIC-IDS2018 (streamed S1, f = 0.002 per file, explicit `Protocol` one-hot, `Dst Port` still a feature), all 15 models, `paper_mode` (3 seeds) + `honest_mode` arms U/B (5 folds), all on ada, session 25, DEV-32 (45 `measured` lines; `svm` capped in 3/3 `paper_mode` runs, 1/5 arm U folds, 5/5 arm B folds). **All four dataset runs are done.**

**Exit:** `paper_mode` run on CSE-CIC-IDS2018 produces 11 of Table 7's 14 model rows (everything
except CNN/ANN/MLP, which wait for M6) with accuracy within a documented tolerance of the paper's
values, or a logged, understood divergence per model.

---

## M6 — Deep-learning baselines `[ ]`

- [x] `models/deep.py` — CNN, ANN, MLP (PyTorch, DEV-26, 200 epochs; session 21)
- [x] Kept as an optional dependency group (`dl` extra); `make setup` installs `.[dev,dl]` because the DL
      tests run in `make test` (DEV-26, session 21)
- [ ] Tests: CNN/ANN/MLP produce *different* metrics per dataset (the direct test of DEV-06's
      finding — if ours come out identical across datasets too, something in M2–M4 is broken,
      not confirmation of the paper)

**Exit:** all 14 rows of one table (Table 7, CSE-CIC-IDS2018) reproducible end-to-end in
`paper_mode`.

---

## M6b — Honest-mode analyses `[x]`

- [x] DEV-33 (design frozen before any code or number; session 26)
- [x] `bench/ablation.py`, `bench/analysis.py`, `bench/m6b_report.py`, `scripts/run_m6b.py`, `scripts/report_m6b.py`; `balance.smote_tomek_marked`, `split.synthetic_fold_assignment` / `prevalence_matched_indices`, `eval.balanced_accuracy` / `run_classifier_views` (655 tests)
- [x] Leakage decomposition (D_synth, D_leak, D_bal, D_prev) on all four datasets, nine models, fold seeds {0, 1, 2} (`mlp`: 0)
- [x] Prevalence-matched view P and the natural-vs-P sanity check
- [x] `Dst Port` / `Destination Port` ablation (CIC-IDS2017, CSE-CIC-IDS2018) and the single-feature check
- [x] Hybrid-variant comparison from the existing `paper_mode` logs
- [x] H0 / H1 cross-check against the M5 arms U / B

**Exit:** `results/analysis/m6b_*.csv` committed, `measured` lines in `RESULTS.md`, findings tables in `sessions/2026-10-06-26-m6b-honest-mode-analyses.md`.

---

## M7 — Full reproduction + honest re-evaluation `[ ]`

- [x] `bench/harness.py` (+ `study.py`, `runlog.py`, `report.py`; session 22) ; [x] `bench/emit.py` (+ `tables.py`, `figures.py`, `curves.py`; M7a, session 27, DEV-34)
- [x] M7a: Tables 7-11 equivalents (Markdown, LaTeX, CSV, per-cell provenance and a traceability test) and the log-derived / curve-based figures (3-9, 11-14, 16-24, 27); fixed-grid ROC / PR curve logging (`eval.metrics`, `scripts/run_curves.py`, 8 `curves_*` logs, sanity gate vs the M5 logs). One command: `python scripts/emit_m7a.py`
- [x] M7a-r (session 28, DEV-35): NSL-KDD and UNSW-NB15 `paper_mode` (+ NSL-KDD honest arms) re-run on ada, Mac logs superseded, tables / figures / gate regenerated (gate 8 of 8 exact)
- [x] M7b (session 29, DEV-36): `features/` (SHAP wrapper, ranking helpers), 8 SHAP logs from ada (gate 8 of 8 exact), `results/tables/shap_*`, 32 figures (Figs 25-26 equivalents + extensions), printed-precision trace check; regenerate with `python scripts/emit_m7a.py`
- [ ] `make repro` — all four datasets, `paper_mode`, emits Tables 7–10 reproductions +
      Figures 3–27 content (confusion matrices, ROC curves, MI/SHAP bar charts)
- [ ] `make honest` — DEV-01/02/13/14 combined: leakage-safe split, stratified k-fold with
      multiple seeds, PR-AUC at natural prior, `Dst Port`/`Destination Port` ablation (DEV-08)
- [ ] `docs/EXPERIMENTS.md` fully populated with measured-vs-paper_reported for all four datasets
- [ ] `RESULTS.md` has a `measured` line for every `paper_reported` line already present

**Exit:** `make repro && make honest` runs clean on all four datasets; every Target in
`docs/EXPERIMENTS.md` has both a `paper_reported` and a `measured` row in `RESULTS.md`.

---

## M8 — Report `[x]` (skeleton; the owner writes the prose)

- [x] Documentation skeleton from committed evidence only (session 30, DEV-37): `README.md`, `REPRODUCING.md`, `docs/FINDINGS.md` (audit, non-reproductions, paper_mode vs paper, honest-mode decomposition, `Dst Port`, hybrid variants, limitations), `docs/AUTHORSHIP.md`, `docs/OPEN_ITEMS.md`
- [x] LaTeX report skeleton `docs/report/` (prose placeholders marked TODO-owner; compiles with tectonic; no TeX Live on the Mac or ada)
- [x] `scripts/build_docs.py` (generated blocks) and `scripts/check_docs.py` / `make check-docs` (blocks, claims registry `docs/doc_claims.csv`, links, paths, LaTeX syntax, privacy)
- [ ] Owner: review, write the abstract and prose, decide on LICENSE / push / visibility / publication (`docs/OPEN_ITEMS.md`, `docs/AUTHORSHIP.md` section 3)

**Exit:** report compiles clean, every claimed number traces to a `RESULTS.md` line or a committed table / log. **Met for the skeleton:** every number in the documents is generated or registered; the report prose is the owner's.

---

## M9 — Cross-day generalization and repair study (CIC-IDS2017) `[x]`

- [x] DEV-38 (design frozen before any code or number; session 31)
- [x] Code: `split/cross_day.py`, `eval.metrics.{tpr_at_fpr,per_group_recall}`, `eval/thresholds.py`, `bench/crossday*.py`, `scripts/run_m9.py`, `configs/m9_crossday.yaml`, tests
- [x] Spec freeze (run list, units, expected config hashes) and the counts-only plumbing check on ada
- [x] Nine unit runs on ada (X0, X1, X2 x seeds 0-2), `results/analysis/m9_*.csv`, four figures, `RESULTS.md` lines
- [x] FINDINGS section "Cross-day generalization (M9)"

**Exit:** hypotheses H-port, H-weight, H-threshold labelled by the DEV-38 rules; H-gap and H-or reported; every number traces to a committed log.

---

## Final consistency pass (session 32; called "M10" in its brief, not the stretch M10 below) `[x]`

- [x] README headline for M9, `docs/AUTHORSHIP.md` per-session table, `docs/OPEN_ITEMS.md`, `REPRODUCING.md` (M9 commands, compute, Slurm note), `docs/report/` M9 section skeleton
- [x] Checks: `make check-docs` (number trace, links, paths, LaTeX syntax, privacy), lint, mypy, full tests, privacy scan over all tracked files (result in the session file; the known H11 items remain, owner decision D12)
- [x] Fix found on the way: the generated figure table of `REPRODUCING.md` now counts the `m9_fig*` files (`gen_figures`, with a test)

**Exit:** no new experiment, no new number; documents, registry and roadmap agree with the committed M9 results.

---

## Stretch milestones (ADD, not required for M0–M8)

### ADD candidate (unscheduled) — SMOTE after scaling
Run `honest_mode` with the resampler after the scaler (not the paper's relative order, `docs/ARCHITECTURE.md` D4); not implemented.

### M12 — Dst-Port / shortcut-feature audit, generalized `[ ]` *(formerly the stretch "M9"; renumbered in session 31 because M9 now names the cross-day study)*
Extend DEV-08's single-feature ablation to a systematic leave-one-feature-out sweep over the
top-10 MI/SHAP features per dataset, to see whether the shortcut-learning pattern is specific to
port numbers or broader.

### M10 — Offline adversarial robustness `[ ]`
Feature-space perturbation analysis only, per DEV-11's policy boundary (CLAUDE.md §2) — no
traffic generation, no live target, ever.

### M11 — Multiclass attack-family breakdown `[ ]`
`preprocess/labels.py` already preserves the pre-aggregation multiclass label (DEV-04's design
note, `docs/ARCHITECTURE.md`); this milestone trains the hybrid model on it directly, to recover
the per-attack-type performance the paper's binary aggregation discards.
