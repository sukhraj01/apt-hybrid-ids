# Session 2026-10-02-20 — M4a: split/splitters.py + finding F5 + lint-scope debt + UNSW raw metadata

**Milestone:** M3 remainder / M4a (planner label) · **Files read at start:** CLAUDE.md, PROJECT_STATE.md, docs/ROADMAP.md (M3/M4), docs/ARCHITECTURE.md (split, preprocess, D1/D6), DEV-23, DEV-19 Am. 2, session 19 file (tail), src/apt_ids/{preprocess,balance,data/contract,data/unsw_nb15} · **Duration:** _

---

## Start-of-session state (CLAUDE.md §2b rule 4)

`git status`: "On branch main, nothing to commit, working tree clean". `ls -la .git | grep -i lock`: no output (no lock files). Nothing out of place.

## Brief

**Task:** Build `split/splitters.py` (`paper_mode_split`, `honest_mode_folds`) with tests, and record the planner decisions (Q4 time-box, finding F5, D-SPLIT-PAPER, D-SPLIT-HONEST), the lint-scope debt and the UNSW raw-metadata debt that ride with it.

**Exit condition:** commits A (splitters + tests), B (lint scope + UNSW metadata), C (records) on main; `make lint` and `make test` pass; `make lint` covers src, tests and docs/evidence; tree clean; PROJECT_STATE.md rewritten (<= 200 lines) with the M4b next task.

**Out of scope:** `bench/harness.py`, models, any measurement, RESULTS.md, editing frozen evidence scripts, running `data_cic_ids2017.py --write-sidecar`, committing data.

## Prompts (verbatim)

```
1.
SESSION: M4a — split/splitters.py (paper_mode_split, honest_mode_folds) + finding record + lint-scope debt + UNSW raw metadata

Read first, in order: CLAUDE.md (§2, §2b rules 1-6, §7), PROJECT_STATE.md, docs/ROADMAP.md, docs/ARCHITECTURE.md, DEV-23 and the M3 session file, src/apt_ids/preprocess/*, src/apt_ids/balance/smote_tomek.py. Log this prompt verbatim in a new sessions/ file per repo convention.

DECISION RIGHTS: §2b rule 5 applies. Solve tactical problems yourself. Stop only for rule-5 stop conditions. NAMING RULE: if an identifier named here does not exist in the repo, find its definition by description in the session files; only if it truly does not exist, stop for that one item and say exactly what is missing. Never invent definitions.

PART A — record planner decisions and a finding (docs only)
1. Q4 TIME-BOXED: sampling/size forensics stops. Record in PROJECT_STATE.md: Q4 stays open as "paper n_final not reproduced; NEAR on CSE and CIC-IDS2017 sample-then-clean, REFUTED on NSL-KDD"; no new size-forensics session unless a new concrete clue (new source evidence) is logged first.
2. New finding F5 in the findings list: with imblearn-default SMOTETomek on the full cleaned data, the class share is exactly .5000 in all 50 real runs [VERIFIED-DATA, cite the two sidecars], while the paper reports test prevalence .463 (NSL-KDD) and .555 (UNSW-NB15) [PAPER-ARITHMETIC, cite the F4 check in docs/evidence/paper_arithmetic.py]. Conclusion to state: the paper's balancing step for those two datasets is not default SMOTETomek on the full data; its exact balancing procedure is under-specified. State the qualifier "imblearn defaults" explicitly. Do not claim more than that.
3. Planner decision D-SPLIT-PAPER: paper_mode split is the most literal reading of "70:30": a single shuffled, UNSTRATIFIED split, test_size=0.3 (sklearn semantics, test n = ceil(0.3 n)), seeded. Record as a DEV entry (paper under-specifies stratification).
4. Planner decision D-SPLIT-HONEST: honest_mode uses stratified k-fold (k=5 default, configurable) on the cleaned (S2) data with NO balancing before the split. Within each fold: fit all fitted steps (Pearson filter, MI top-30, scaler, one-hot categories) on the TRAIN fold only; SMOTETomek, if used, is applied to the TRAIN fold only; the test fold keeps its natural class distribution and is never resampled. Record as a DEV entry.

PART B — code (commit A): src/apt_ids/split/splitters.py (+ __init__ exports)
- paper_mode_split(...): takes the S3 balanced frame/matrix and returns train/test index sets (and the arrays if that matches the existing API style); per D-SPLIT-PAPER. Row filters and balancing are NOT done here; run order lives in bench/harness.py later.
- honest_mode_folds(...): yields per fold the train/test index sets from stratified k-fold on S2; deterministic given seed; no balancing, no fitting here (the caller fits on the train indices; document this contract in the docstring).
- A small typed result object for a split (indices, seed, sizes, class counts per side) so reports and run logs can record it.
- Tests (synthetic data only): indices disjoint and exhaustive; test size == ceil(0.3 n) for paper_mode_split; same seed -> same split, different seed -> different; honest folds: each row in exactly one test fold, class proportions preserved per fold within 1 row per class, no balancing applied; a SPY test with a recording transformer proving fit() is called only with train-fold rows in honest mode (assert no test index ever reaches fit); leakage invariant test that metadata_columns/source_file/raw_label_column never appear in matrices; paper_mode order test documenting that filters -> SMOTETomek -> split -> fit-on-train is the only order available through the public helpers.
- mypy strict, ruff clean, all 370 existing tests still pass.

PART C — debt (commit B)
1. Extend make lint to docs/evidence/ via per-file-ignores in pyproject (line length etc.) for scripts that are frozen (data_nsl_kdd.py, data_nsl_kdd_perfile.py; their SHA-256 sit in committed sidecars, so DO NOT edit them) and fix real findings in the non-frozen evidence scripts, including the line-length findings in unsw_nb15_integrity.py and the new H-ST script. T20 (print) findings in evidence scripts: use an explicit per-file ignore with a comment, not a code change that alters sidecar hashes. After the change `make lint` must pass and cover src, tests and docs/evidence.
2. unsw_nb15.load_raw: make the six identifier columns (srcip, dstip, sport, dsport, stime, ltime) metadata_columns per the Q7 decision in DEV-19; add tests; do not touch the frozen evidence scripts and do not change partition-path behaviour. If this changes a config hash golden test, migrate it deliberately and note it in the session file.

PART D — records (commit C, may be merged into B if trivial)
RESULTS.md untouched unless a measured number is produced (none expected). Update docs/ROADMAP.md (tick M4a items), DEV entries for D-SPLIT-PAPER and D-SPLIT-HONEST, PROJECT_STATE.md rewritten (<=200 lines) with the next task written in it (M4b: model registry + the 14 models incl. Q3 decision on the DL baselines, planner will decide Q3 before it). Tree clean at end. Never commit data; no personal data or tokenised URLs; do NOT run data_cic_ids2017.py --write-sidecar.

REPORT (short): commit hashes; test count; what changed in lint scope; decisions you made yourself; anything you stopped for.
```

## Decisions made in-session (rule 5)

- **Frozen set for lint (conflict inside the brief, resolved on the brief's stated principle).** The brief names only `data_nsl_kdd.py` / `data_nsl_kdd_perfile.py` as frozen but also says to fix line-length findings in the H-ST script, whose SHA-256 is in two committed sidecars. I recomputed every sidecar `script_sha256` against the file on disk: MATCH for data_cic_ids2017, data_cse_cic_ids2018, data_hst_smotetomek, data_nsl_kdd, data_nsl_kdd_perfile, data_unsw_nb15, data_unsw_nb15_raw_blanks; DIFF (already edited since the sidecar was written) for cic_ids2017_integrity, cse_cic_ids2018_integrity, nsl_kdd_integrity, unsw_nb15_integrity. Editing a MATCH script would break the hash trail the brief says must not change (and the H-ST one is pre-registered), so all MATCH scripts get per-file ignores; real findings are fixed only in DIFF scripts and paper_arithmetic.py (no sidecar). The H-ST E501 fix asked for in the brief was therefore NOT made; its findings are ignored per file with a comment.
- **Commit order.** The DEV-24/DEV-25 entries and F5 were committed before the splitter code (DEVIATIONS rule: entry before code), as a docs commit ahead of "commit A". Four commits in all: docs (afc02d1), splitters (1e6fb17), lint + UNSW metadata (2777bda), records.
- **Finding F5 location.** The F1-F4 list lives in the session-01 file and `paper_arithmetic.py` check names; F5 is recorded as a `[FINDING]` bullet in `docs/PAPER_NOTES.md` §3.2 (summary-table count 6 -> 7) with the qualifier "imblearn defaults". UNSW-NB15 was not run through SMOTETomek (the 50 runs are NSL-KDD 20, CIC-IDS2017 20, CSE 10), so for UNSW F5 rests on the library property plus the paper's .555, and says so.
- **Signature.** `paper_mode_split(y, seed, test_size=0.3)` and `honest_mode_folds(y, seed, k=5)` (seed required, one seed per call); ARCHITECTURE's older `train_frac` / `seeds` signature was updated.
- **ROADMAP.** There is no "M4a" in ROADMAP (M4 is feature selection); the splitter item under M3 was ticked.

## What was done

- `src/apt_ids/split/{__init__,splitters}.py`, `tests/unit/test_splitters.py` (21 tests): AI-generated.
- `pyproject.toml` per-file ignores, `Makefile` (`ruff check src tests docs/evidence`); five evidence scripts reformatted and their findings fixed (cic_ids2017_integrity, cse_cic_ids2018_integrity, nsl_kdd_integrity, unsw_nb15_integrity, paper_arithmetic): output of each re-run (mac) byte-identical to before; exit codes 0. 6 `zip` calls given explicit `strict` (5 True where lengths are equal by construction, 1 False for the intended pairwise `names, names[1:]`). Module docstrings re-wrapped only. AI-generated.
- `unsw_nb15.load_raw` -> identifiers + `source_file` are `metadata_columns`; one test updated deliberately (feature count 47 -> 41, identifiers no longer features), one added. No config field touched: no golden-hash migration.
- Docs: DEV-24, DEV-25, DEV-19 Am. 3, PAPER_NOTES F5, ARCHITECTURE `split/`, ROADMAP, PROJECT_STATE (rewritten, under 200 lines).

## Findings

- Of 11 evidence scripts, 7 still match their sidecar `script_sha256` (frozen in effect) and 4 integrity scripts already differed (edited after their sidecars were written, i.e. before this session). Recorded so the next session does not re-derive it.
- Dead ends: none. First attempt at a one-line `sed` edit failed (quoting) and was redone with the edit tool; an `&&` chain stopped early once, skipping the DEV append, caught by a count check before committing.
- The frozen UNSW scripts' K1/K2 notion ("identifiers inside feature_columns") no longer matches the loader (DEV-19 Am. 3).

## Numbers

None measured. 392 tests pass (370 + 21 splitters + 1 UNSW); `pytest tests/integration -m data`: 8 passed on the Mac data.

## Deviations opened or changed

- DEV-24 (paper_mode split), DEV-25 (honest_mode split), DEV-19 Amendment 3 (load_raw metadata).

---

## Handover

**State after:** `split/splitters.py` exists and is tested; `make lint` covers src, tests, docs/evidence; UNSW raw identifiers are metadata; F5 and the Q4 time-box are recorded.

**Next task:** M4b: `models/base.py` (`Classifier` protocol), a model registry and the 14 models (10 baselines, RF+XGBoost hybrid with the DEV-09 OR aggregation implemented by us, CNN/ANN/MLP per DEV-05), after the planner decides Q3; if Q3 is unanswered build the 11 non-DL models and stop for Q3.

**New blockers:** Q3 (planner decision) gates the DL part only.

**Questions opened / closed:** Q4 time-boxed (still open); Q7 loader debt closed. Nothing opened.

## Checklist

- [x] Start-of-session tree and .git lock check recorded; no out-of-band changes, or they are recorded and explained
- [x] `PROJECT_STATE.md` rewritten (not appended) and still under 200 lines
- [x] `RESULTS.md` appended, one line per run (none: nothing measured)
- [x] `docs/ROADMAP.md` boxes ticked
- [x] `docs/DEVIATIONS.md` updated if the paper was departed from
- [x] Committed, message explains *why*
