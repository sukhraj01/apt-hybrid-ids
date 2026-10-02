# Session 2026-10-02-19 — M3: preprocess + balance (real SMOTETomek) + pre-registered H-ST test; records Q8, closes Q2

**Milestone:** M3 (partial: preprocess, balance; split/ and the honest_mode pieces stay open) · **Files read at start:** CLAUDE.md, PROJECT_STATE.md, docs/ROADMAP.md (M3), docs/DEVIATIONS.md (DEV-16, 18, 19, 21, 22 and the amendments), docs/ARCHITECTURE.md (preprocess, balance, data), `src/apt_ids/data/contract.py`, `data/sampling.py`, `data/nsl_kdd.py`, the pre-registration docstrings of `docs/evidence/data_nsl_kdd.py`, `data_cic_ids2017.py`, `data_cse_cic_ids2018.py`, the M2a-M2d session files by grep · **Duration:** one session

---

## Start-of-session record (CLAUDE.md §4 step 4, §2b rule 4)

- `git --no-optional-locks status --short`: empty (clean tree), branch `main`, HEAD `c36a95b`.
- `ls -la .git | grep -i lock`: no output (no lock files).
- Baseline: `pytest` 323 passed.
- Nothing out of place.

## Brief *(written before any work)*

**Task:** Build the stateless row filters, the fitted preprocess steps and the SMOTETomek wrapper, then run the pre-registered H-ST experiment through them; record Q8 and Q7, close Q2.

**Exit condition:**
1. DEV-19 has the Q8 and Q7 amendments; Q8 closed in PROJECT_STATE.md; Q10 test exists and passes.
2. `src/apt_ids/preprocess/{rows,features}.py` and `src/apt_ids/balance/smote_tomek.py` exist with the tests named in the prompt; `make lint` and `make test` clean; the original 323 tests still pass.
3. `docs/evidence/data_hst_smotetomek.py` committed with its pre-registration, unrun (commit B), then run on all three datasets with a sidecar (commit C).
4. RESULTS.md, a DEV entry, Q2 closed with the outcome, ROADMAP M3 ticks, PROJECT_STATE.md rewritten (<= 200 lines), tree clean.

**Out of scope:** `split/`, `bench/harness.py`, honest_mode run order, UNSW in H-ST, any change to loaders or to the frozen evidence scripts, `data_cic_ids2017.py --write-sidecar`, any committed data.

**Prior context needed:** DEV-01/02/16/18/19/21/22, DEV-18 Am. 2 decision 5 (dedupe key), the M2a/M2c/M2d D3 definitions.

---

## Prompts *(verbatim, in order, no summarizing)*

```
1.
SESSION: M3 — preprocess + balance (real SMOTETomek) + pre-registered H-ST test. Also records Q8 and closes Q2.

Read first, in order: CLAUDE.md (§2, §2b rules 1-6, §7), PROJECT_STATE.md, docs/ROADMAP.md (M3 section and checklist), docs/DEVIATIONS.md (DEV-16, DEV-18, DEV-19, DEV-21, DEV-22), the M2a-M2d session files, src/apt_ids/data/contract.py. Log this prompt verbatim in a new sessions/ file per repo convention.

DECISION RIGHTS: §2b rule 5 applies. Solve tactical problems yourself (dependencies, versions, memory, chunking). Stop only for rule-5 stop conditions. NAMING RULE: if this prompt names an identifier, variant or file that you cannot find in the repo, first look for its definition by description in the session files; only if it truly does not exist, stop for that one item under rule 5(d) and say exactly what is missing. Never invent a definition inside a pre-registration.

PART A — record planner decisions (docs only)
1. Q8 DECIDED: for UNSW-NB15, paper_mode uses the partition files (config.source="partition"). The raw source stays selectable as a sensitivity option only and is never used for headline numbers. Reasons: neither source reproduces Table 6 (D0/D1/D2/R1/R2 evidence in PROJECT_STATE.md); the partition candidates are nearest to the paper's n (smallest 53,456 vs F4 window 42,601-42,603); the raw set is ada-only and does not fit the Mac. All UNSW results must be labelled "Table 6 not reproduced". Add a DEV-19 Amendment, close Q8 in PROJECT_STATE.md.
2. Q7 DECIDED: raw identifier columns (srcip, dstip, sport, dsport, stime, ltime) are metadata_columns for UNSW, excluded from the model feature matrix and from dedupe keys on the partition path. Record in DEV-19. (D6 invariant: metadata_columns disjoint from the model feature matrix.)
3. Q10 is already closed in DEV-21 Amendment 1; just confirm the M3 test below exists.

PART B — code (commit A): src/apt_ids/preprocess/ and src/apt_ids/balance/
Follow the architecture in CLAUDE.md/ROADMAP: stages S0 raw, S1 sampled, S2 cleaned, S3 balanced, S4 split.
- preprocess/rows.py: STATELESS row filters only (dedupe on feature_columns() only, never on metadata/source_file/raw label; NaN/inf drop). Pure functions, deterministic, report rows dropped per filter. These run BEFORE the split in both modes.
- preprocess/features.py: FITTED steps, each with fit(train)/transform(x) and fitted state exposed: one-hot of Protocol where present (paper Fig 8), Pearson >0.90 drop, mutual-information top-30 selection, StandardScaler. Fit on the train split only; transforming test/val must use train-fitted state. No label-using step ever sees test rows.
- balance/smote_tomek.py: thin, typed wrapper around imblearn SMOTETomek with imblearn DEFAULT arguments except random_state; returns resampled X, y plus a report (n before/after per class, number of synthetic rows, number of Tomek links removed if obtainable). NO mode parameter. Run order (paper_mode vs honest_mode) is NOT implemented here; it will live in bench/harness.py later.
- Add imbalanced-learn to pyproject with a pinned minimum; record the installed version of imbalanced-learn, scikit-learn, numpy, pandas in the session file.
- Tests (must run on tiny synthetic frames, no real data): row filters; Pearson filter keeps exactly one of two perfectly correlated columns; MI selection returns k columns and is fit on train only; scaler fit on train only (assert test mean is not exactly 0); SMOTETomek wrapper reproducible for equal seed and changes with seed; leakage test that dedupe keys and the feature matrix exclude metadata_columns, source_file, raw_label_column; Q10 test: a CIC-IDS2017-shaped frame with both "Fwd Header Length" columns passes S0 with both present and exactly one survives the Pearson filter. mypy strict, ruff clean, make lint clean, all existing 323 tests still pass.

PART C — pre-registered H-ST experiment (commit B, UNRUN; then commit C results)
Script: docs/evidence/data_hst_smotetomek.py (read-only by default; --write-sidecar writes results/logs/<name>_<hash16>.json per §7; third-party deps allowed since it needs imblearn; it must call the Part B code, not reimplement it).

Hypothesis H-ST: the paper's final dataset size n_final and class share are explained by sample (per-file rule, established f) -> clean (stateless row filters) -> SMOTETomek on the full data -> 70:30 split. Arithmetic note for the docstring: n_final = 2*B - 2*L where B is the benign count after cleaning and L the number of Tomek links removed (each link removes one benign and one attack row), so SMOTETomek should land the share near .5.

Pre-register in the script docstring AND the session file BEFORE any real count is computed:
- Datasets: NSL-KDD (f=0.4), CIC-IDS2017 (f=0.02), CSE-CIC-IDS2018 (f=0.002). UNSW is excluded (source unresolved).
- Targets (F4): n_final windows NSL-KDD [57,771, 57,773], CIC-IDS2017 [89,051, 89,053], CSE [51,941, 51,943]; test-set attack prevalence .463 (NSL), .502 (CIC17), .498 (CSE).
- Cleaning variants: use exactly the cleaning variants already pre-registered in the M2a/M2c/M2d session files and DEV-16/21/22 (NSL-KDD V1 and V2; the CIC-IDS2017 and CSE cleaned-count variants of M2c D3 and M2d D3). List them by their existing names in the docstring.
- Feature-space variants for the SMOTETomek step (closed family of exactly two): FS_unscaled (numeric features as loaded plus encoded categoricals, no scaling before SMOTETomek, matching paper order: balance first, standardise after the split) and FS_scaled (StandardScaler fitted on the full cleaned frame before SMOTETomek, reported as a sensitivity check only).
- Seeds: sampling seed and SMOTETomek seed both from {0,1,2,3,4} (run all five, report min/max of n_final and share).
- Status per (dataset, cleaning variant, feature-space variant): SUPPORTED iff the [min,max] n_final range over the five seeds intersects the F4 window; NEAR iff the range is within 1% of the window but does not intersect it; REFUTED otherwise. Also report test-set prevalence under the 70:30 stratified split vs the target (report only).
- Also report for each cell: B, L (links removed, if obtainable), synthetic count, n_final. No other variants may be added after seeing results. A negative result is a finished session and is reported as negative.
Commit B: script + pre-registration, unrun, tree clean. Then run (CSE via the existing streaming loader and memory guard; run on the Mac, fall back to ada only if memory forces it, per rule 5), write sidecar, commit C.

PART D — records (commit C)
RESULTS.md append (measured vs paper_reported). A new DEV entry for H-ST outcome per dataset; Amendment to DEV-16 if relevant. Close Q2 with the outcome (supported / near / refuted, per dataset). Update docs/ROADMAP.md M3 checklist (tick what is built, leave honest_mode pieces and harness unticked). PROJECT_STATE.md rewritten (<=200 lines), tree clean at end. Never commit data; no personal data or tokenised URLs; do NOT run data_cic_ids2017.py --write-sidecar; frozen evidence scripts untouched.

REPORT (short): commit hashes; Q8/Q7/Q10/Q2 status; the H-ST table (per dataset x cleaning variant x feature space: n_final range, window, SUPPORTED/NEAR/REFUTED, share, B, L); library versions; decisions you made yourself; anything you stopped for.
```

### Interpretations fixed before any count (decisions on my own, rule 5; none changes a result definition)

1. **Naming rule check.** Found by description: NSL-KDD V1 = dedupe S0 then `stratified_sample` (f = 0.4, by `attack_category`); V2 = sample then dedupe (session 9 file, `data_nsl_kdd.py` D3). CIC-IDS2017 D3 (a) = clean then sample, (b) = sample then clean (`data_cic_ids2017.py` D3, session 15). CSE D3 = sample then clean, the only variant (dedupe-before-sample "infeasible", `data_cse_cic_ids2018.py` D3, session 17). The sampling rule per file is `stratified_sample(within="source_file")`, half_up, established f (0.4 / 0.02 / 0.002). Nothing named in the prompt is missing.
2. **Dedupe key.** The prompt says "feature_columns() only, never metadata/source_file/raw label". `feature_columns()` itself excludes the binary label, but DEV-18 Am. 2 decision 5 and M2c/M2d D3 key on features + the **binary** label, and ARCHITECTURE says "feature_columns() plus the raw label" (wording that contradicts the prompt and decision 5 in saying "raw"). I use **feature_columns() + the binary label column**, never the raw label, category, metadata or source_file. Consequence: for NSL-KDD the M2a V1/V2 key was the 41 features + the raw attack-type string, so the V1/V2 duplicate counts here can be slightly lower than session 9's 610 (two rows with equal features, equal binary label, different attack type are now one). The H-ST V1/V2 are the same *orders* (clean-then-sample / sample-then-clean); the key follows rows.py. The run also reports the number of duplicates under the session-9 key as a diagnostic (not a variant).
3. **Seeds.** One seed s in {0,1,2,3,4} drives both the per-file sampling and SMOTETomek in the same run (5 runs per cell, not 25). Reported: min/max of n_final and share over the five.
4. **Encoded categoricals (FS_unscaled).** NSL-KDD's `protocol_type`, `service`, `flag` are one-hot encoded (the paper encodes only "Protocol" in Fig 8, but imblearn needs numbers); CIC-IDS2018's numeric `Protocol` is one-hot encoded (Fig 8: `Protocol_6`, `Protocol_0`); CIC-IDS2017 has no categorical column. The encoder is label-free and fitted on the full cleaned frame (the experiment balances before any split, as the paper did).
5. **FS_scaled** = FS_unscaled followed by StandardScaler fitted on the full cleaned frame (sensitivity check).
6. **70:30 split** for the prevalence report: `sklearn.model_selection.train_test_split(test_size=0.3, stratify=y, random_state=seed)` on the SMOTETomek output (report only, no verdict).
7. **Tomek links L** are derived, not read from imblearn: SMOTE (default `sampling_strategy="auto"`) brings the minority class to the majority count B_s; the default `TomekLinks(sampling_strategy="all")` removes both members of each link, one per class; so L = B_s - (class count after). The wrapper reports this and a unit test checks it against SMOTE and TomekLinks run separately.

## Pre-registration of H-ST (fixed here and in the script docstring BEFORE any real count is computed)

**H-ST.** The paper's final dataset size n_final and class share are explained by: sample (per-file stratified rule, f = 0.4 / 0.02 / 0.002, half_up) -> clean (rows.py: drop NaN/inf rows, drop duplicates on features + binary label) -> SMOTETomek (imblearn defaults) on the full data -> 70:30 split. Arithmetic: n_final = 2B - 2L (B = benign count after cleaning, L = Tomek links removed), so the share is expected near .5.

**Cells.** NSL-KDD: V1, V2. CIC-IDS2017: D3(a) clean-then-sample, D3(b) sample-then-clean. CSE-CIC-IDS2018: D3 sample-then-clean. Each x {FS_unscaled, FS_scaled}: 10 cells, 5 seeds each. UNSW excluded.

**F4 windows.** n_final: NSL-KDD [57,771, 57,773]; CIC-IDS2017 [89,051, 89,053]; CSE [51,941, 51,943]. Test-set attack prevalence (report only): .463 / .502 / .498.

**Status per cell.** SUPPORTED iff [min, max] of n_final over the five seeds intersects the window; NEAR iff not intersecting but the range is within 1% of the window (distance from the window edge to the nearest range end <= 0.01 x the window's nearer edge); REFUTED otherwise.

**Reported per cell:** B (benign after cleaning), minority before SMOTETomek, synthetic count, L, n_final, share, test prevalence. No variant is added after the results are seen. A negative result is a finished session.

## What was done

AI-generated (Claude Code, this session); not yet human-edited.

- `docs/DEVIATIONS.md`: DEV-19 Amendment 2 (Q8: UNSW `paper_mode` = partition files; Q7: identifiers are metadata); DEV-16 Amendment 6 (pointer); new DEV-23 (H-ST outcome, table per dataset x variant x feature space). `docs/ARCHITECTURE.md`: `preprocess/` and `balance/` entries rewritten to the built layout, and the dedupe-key sentence corrected from "plus the raw label" to "plus the binary label". `docs/ROADMAP.md` M3 ticks; `docs/EXPERIMENTS.md` Q2 tolerance sentence.
- `src/apt_ids/preprocess/rows.py`, `preprocess/features.py`, `balance/smote_tomek.py` (commit f317215). `pyproject.toml`: `scikit-learn>=1.9`, `imbalanced-learn>=0.14` (installed 0.14.2) and a mypy override `ignore_missing_imports` for `sklearn.*`, `imblearn.*` (neither ships stubs; our own code stays strict).
- Tests (all synthetic, 34 new): `test_preprocess_rows.py`, `test_preprocess_features.py`, `test_balance_smote_tomek.py`, `test_preprocess_leakage.py` (incl. the Q10 test). `make lint` clean, mypy strict clean, 357 passed after commit A.
- `docs/evidence/data_hst_smotetomek.py` + `tests/unit/test_data_hst_script.py` (13 tests, synthetic only), commit cc64496 (unrun on real data), 370 tests pass. Real runs: NSL-KDD + CIC-IDS2017 in one invocation (sidecar `..._590ae2c1d6504c28`), CSE in a second (`..._e508e1d6117c326b`) because CSE verifies and streams 6.9 GB; the sidecar hash includes the dataset list, so there are two sidecars. Both Mac, exit 0.
- `RESULTS.md` (10 lines), PROJECT_STATE.md rewritten (158 lines), the stale memory note on Q10 updated.

### Library versions (installed in the project venv, Python 3.14.0)

imbalanced-learn 0.14.2, scikit-learn 1.9.1, numpy 2.5.3, pandas 3.0.6.

### Decisions on my own (rule 5)

1. Dedupe key = features + binary label (prompt said "feature_columns() only"; `feature_columns()` excludes the label, DEV-18 Am. 2 decision 5 and M2c/M2d D3 key on features + binary label; ARCHITECTURE's "raw label" wording was wrong and was corrected). Raw label, category, metadata never in the key (tested).
2. Seeds: one seed drives sampling and SMOTETomek together (5 runs per cell). 3. NSL-KDD V1/V2 sample per file here (session 9's sampled globally); 629 vs 610 S0 duplicates under the two keys (diagnostic only).
4. One-hot of the categoricals for FS_unscaled (NSL-KDD three string columns; CSE Protocol). 5. `L` is derived from class counts (SMOTE raises both classes to B, TomekLinks("all") removes one row per class per link); tested against explicit SMOTE + TomekLinks runs and checked equal on all 50 real runs.
6. Module layout `rows.py`/`features.py` per the prompt instead of ARCHITECTURE's cleaning/labels/encoding/scaling and `features/correlation.py`, `mutual_info.py`; ARCHITECTURE updated. No `ConstantColumnDropper` (not in the prompt).
7. mypy override for untyped third-party packages (above). 8. Two sidecars (above). 9. Left E501 findings in the new evidence script (not covered by `make lint`, carried debt); the script file was not changed after commit cc64496.

## Findings

- **H-ST is not supported on any dataset** (DEV-23): 0 of 10 cells SUPPORTED; NEAR = CIC-IDS2017 D3(b) (both feature spaces) and CSE (both); everything else REFUTED. NEAR is the pre-registered 1% rule, not an explanation.
- SMOTETomek (imblearn defaults) always ends with exactly equal classes (share .5000), so it cannot produce NSL-KDD's .463 or UNSW's .555; Q4's prevalence anomaly is not explained by balancing.
- NSL-KDD cannot reach the window with B about 30.8k (window / 2 = 28,886 < Table 5's pre-cleaning Normal 30,821); the paper's pipeline must differ in some other respect. Not a tested hypothesis.
- CSE Q2: equal classes of 25,736-25,934, 37-235 below 25,971. CIC-IDS2017 clean-then-sample (D3(a)) is far off (83.4k): the paper's order is sample-then-clean, consistent with Fig 1.
- FS_scaled gives fewer Tomek links (about 100-120 fewer) than FS_unscaled and a slightly larger n_final; scaling changes which points are nearest neighbours.
- Q10: on the real data the two `Fwd Header Length` columns are identical in Monday-WorkingHours (529,918 rows, `[OBSERVED-ADHOC]`, one of the eight files, not in a sidecar); the Pearson filter therefore drops the later column at |r| = 1.
- Dead ends: none. One own-test arithmetic error fixed before commit (a dropped-duplicate count, 29 not 30).

## Numbers

All also in `RESULTS.md` (10 lines) and DEV-23. Summary: see the DEV-23 table. Windows and prevalences are `paper_reported`; everything else `measured`.

## Deviations opened or changed

- DEV-19 Amendment 2 (Q8, Q7 decided). DEV-16 Amendment 6 (pointer, 629 vs 610). DEV-23 new (H-ST outcome).

---

## Handover *(written last)*

**State after:** preprocess and balance modules exist and are tested; H-ST is run and not supported; Q2, Q7, Q8, Q10 closed; Q4 stays open with no pre-registered hypothesis.

**Next task:** Build `split/splitters.py` (`paper_mode_split` 70:30 stratified, `honest_mode_folds` stratified k-fold; indices only, depends on `util` only) with unit tests for disjointness, stratification and same-seed determinism (ROADMAP M3).

**New blockers:** none.

**Questions opened / closed:** closed Q2, Q7, Q8 (Q10 was already closed; its test now exists). Q4 updated. Nothing opened.

## Checklist

- [x] Start-of-session tree and .git lock check recorded; no out-of-band changes, or they are recorded and explained
- [x] `PROJECT_STATE.md` rewritten (not appended) and still under 200 lines
- [x] `RESULTS.md` appended, one line per run
- [x] `docs/ROADMAP.md` boxes ticked
- [x] `docs/DEVIATIONS.md` updated if the paper was departed from
- [x] Committed, message explains *why*
