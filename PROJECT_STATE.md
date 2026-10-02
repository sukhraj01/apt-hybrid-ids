# Project State

> **Current truth only.** Not a history. History lives in `sessions/` and `RESULTS.md`.
> **Hard cap: 200 lines.** If this file exceeds it, the fix is to *delete resolved content*,
> not to add a summary. See the maintenance rule at the bottom.

**Last updated:** 2026-10-02 · **Milestone:** M1 done; M2a done (NSL-KDD, sessions 9-10); M2b done (UNSW-NB15 acquired s11, loader + checks D0-D2 s13); M2c acquisition done (s14); loader contract Q6 closed (s12) · **Sessions completed:** 14

---

## One-line status

M0 docs are done and the M1 skeleton exists: `make setup`, `make test`, `make lint` work;
`src/apt_ids/util/` (config, logging, seeding, serialization) is implemented and tested; versions
are pinned in `constraints.txt` (resolved versions: see the session-04 file). Two library
behaviours the docs only recalled are now `[VERIFIED]` by `tests/unit/test_library_assumptions.py`.
NSL-KDD raw files are acquired and `[VERIFIED-DATA]` (session 8); its loader, the stratified sampler
and pre-registered data checks D0-D3 exist and ran (session 9); a post-hoc per-file sampling rule
reproduces Table 5 exactly (session 10, still to be confirmed on CIC-IDS2017). UNSW-NB15 was acquired from its official, ungated host (session 11); its loader (partition and raw
sources) and pre-registered checks D0-D2 exist and ran (session 13): the recalled class counts are
confirmed, Table 6 is **not reproduced** by any rule in the fixed family, and H-nobalance is refuted for
UNSW as it was for NSL-KDD. `.git` is verified intact (fsck clean, no lock
files); `CLAUDE.md` §2b now holds the owner's working agreement (scoped prompts, read-only planning
chats, no workarounds, record anomalies first, decision rights, data provenance rule) and §4 step 4 requires a tree/lock check recorded
at every session start.

## What the docs say that is easy to miss (read `docs/DEVIATIONS.md` amendments)

- **DEV-09 / DEV-15:** the paper's hybrid is combo's *hard-label* mean thresholded at 0.5 (an OR
  for two estimators) `[SOURCE-READ]`, and its "AUC" is `(TPR+TNR)/2` on hard labels
  `[PAPER-ARITHMETIC]`. `paper_mode` default = OR; soft voting is a variant. We implement the OR
  ourselves at M5 (no `combo` dependency).
- **DEV-06 / DEV-07:** CNN/ANN/MLP rows are internally impossible; a second Eq. 4 error (UNSW KNN).
- **DEV-02/03/10/16:** CSE Table 3 is exactly `round(0.002 x class total)` (M2 acceptance test);
  CIC-IDS2017 is probably `frac 0.02` (partly `[RECALLED]`). NSL-KDD Table 5 = per-file
  round-half-up(0.4 n) summed over Train+ and Test+, **exact** `[VERIFIED-DATA]` but POST-HOC.
  The sklearn `ceil(0.3 n)` rule behind DEV-10's n ranges is `[VERIFIED]`; that the paper used
  `train_test_split` is still an assumption.
- **DEV-14:** test sets are not all ~50/50 (NSL .463, UNSW .555); neither is explained by deduplication (Q4).
- **DEV-19:** UNSW-NB15 has two sources (`DatasetConfig.source` = `"partition"` | `"raw"`, required); raw has
  3 boundary-repeat rows dropped, 5 column aliases, blank numeric cells, hex ports; `attack_category` has ten
  names (`Backdoors` -> `Backdoor`, whitespace stripped).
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
| `src/apt_ids/data/` | NSL-KDD (M2a) and UNSW-NB15 (M2b) done; contract settled (session 12) | `LoadedDataset` (+`raw_label_column`, `metadata_columns`, `feature_columns()`), `LoaderError`, `stratified_sample(..., within=, rounding=)`, `nsl_kdd.load`, `unsw_nb15.load` / `read_raw` / `load_raw` (S0 only, `source_file` metadata; DEV-18 Am. 2, DEV-19). `DatasetConfig.source` added (golden config hash migrated, `tests/unit/test_serialization.py`). Other 2 loaders not started. Loaders never sample: callers apply `stratified_sample(within="source_file")` |
| `docs/evidence/data_nsl_kdd.py` | done, ran once | D0-D3 pre-registered in commit 14cffb7, sidecar `results/logs/data_nsl_kdd_9a5aae96ebc45771.json`; 107 unit tests + 2 `data`-marked tests (structure; Table 5 via `within="source_file"`), in `tests/integration/`, run with `pytest tests/integration -m data` |
| `docs/evidence/data_nsl_kdd_perfile.py` | done, ran once | E1-E3 pre-registered in commit 7cedbdf, sidecar `results/logs/data_nsl_kdd_perfile_ed44a12351a2742b.json`; E1 EXACT (post-hoc rule) |
| `docs/evidence/data_unsw_nb15.py` | done, ran once | D0-D2 pre-registered in commit a5369c9, sidecar `results/logs/data_unsw_nb15_87aca3c544ef6aad.json` (Mac); D0 30/30 cells equal, D1 NOT-FOUND, D2 REFUTED (DEV-10 Am. 3). 142 unit tests + 4 `data`-marked tests (`tests/integration/`, structure only) |
| `data/raw/cic_ids2017/` | acquired `[VERIFIED-DATA]` (session 14) | `_source/MachineLearningCSV.zip` + 8 CSVs in `MachineLearningCVE/`, read-only, git-ignored; origin_status official-gated, one source, no publisher checksum. `docs/evidence/cic_ids2017_integrity.py` exit 0 (sidecar `results/logs/cic_ids2017_integrity_1581bc0c97259e7a.json`): all hashes/structure OK, 2,830,743 data rows = recalled, all utf-8, one identical 79-column header. Mac only (ada has no copy) |
| Every other `src/apt_ids/*` package | **not started** | empty packages; M2b-M7 per `docs/ROADMAP.md` |
| `data/raw/nsl_kdd/` | acquired `[VERIFIED-DATA]` | 4 `.txt` files, read-only; `docs/evidence/nsl_kdd_integrity.py` exit 0 (sidecar `results/logs/nsl_kdd_integrity_0e9e90d54ec8d71d.json`). `[VERIFIED-DATA]` class counts (session 9) equal the recalled ones. origin_status MIXED: Test+, Test-21, Train+_20Percent official-archived (Wayback of nsl.cs.unb.ca) + 4-5 GitHub copies; **Train+ mirror-corroborated only** (5 identical GitHub copies). Official 2019 `NSL-KDD.zip` never archived. Recalled line counts 125,973 / 22,544 **matched** (no recalled_mismatch). |
| `data/raw/unsw_nb15/` | acquired `[VERIFIED-DATA]` | official-live (anonymous SharePoint share linked from the official page). All 11 files are now on the Mac (the 4 raw CSVs were copied in session 13, SHA-256 equal to the provenance record; Mac free disk then 2.9 GiB) **and** on ada `/home2/sukhraj.singh/apt-ids-data/unsw_nb15/`. `docs/evidence/unsw_nb15_integrity.py` exit 0 (`--host mac`, `--host ada --base DIR`). Licence: academic use, no redistribution grant, cite 5 papers (README) |

## Next task

**CIC-IDS2017 loader and pre-registered checks (M2c).** `data/cic_ids2017.py` (S0 only, `source_file` metadata,
header names kept as stored, 65 of 79 names carry leading spaces) plus a pre-registered, UNRUN checks script
committed before it runs. Pre-registered prediction already in `docs/ROADMAP.md` / DEV-16 Am. 3: per-file scope
(`stratified_sample(within="source_file")`) at `frac` 0.02 reproduces Table 4; global scope does not. Test both
scopes x both rounding rules (round-half-up and sklearn-style), report all four. Label/class distributions have
NOT been computed yet; the first look at them is that session's pre-registered check.

Alternative, independent: **M2d CSE-CIC-IDS2018** (Table 3 exact target; public S3, 6.41 GiB, ada-side run).
Decisions the planner owes before `preprocess/`/`balance/`: **Q7** and the **UNSW source for `paper_mode`** (Q8).
Working ada host: `ssh -o BatchMode=yes -o ConnectTimeout=15 sukhraj.singh@ada-gw1.iiit.ac.in`; files quota 3000,
space quota 25000M. In zsh write `${H}:path` for scp targets. Mac to ada transfer is slow (~170 KB/s scp).
Mac free disk at end of session 14: 13 GiB (`df -h data`).

## Blockers

None. (CIC-IDS2017's registration gate was passed by the owner in session 14.)

### Official pages observed 2026-10-01 (session 11, nothing downloaded)

| Dataset | Page | Availability | Mechanism | Licence | Wayback |
|---|---|---|---|---|---|
| CIC-IDS2017 | unb.ca/cic/datasets/ids-2017.html live | **gated** (registration; owner registered, session 14) | download.php answers 403 without the registered session | "publicly available for researchers", cite ICISSP 2018 paper | page yes (2017-12 .. 2026-09) |
| CSE-CIC-IDS2018 | unb.ca/cic/datasets/ids-2018.html live | **live, ungated** | `aws s3 sync --no-sign-request s3://cse-cic-ids2018/`; unauthenticated listing works: 10 processed CSVs, 6.41 GiB | redistribute/mirror allowed with citation + link to AWS page | page yes (2018-09 .. 2026-07) |

## Open questions

| # | Question | Blocks | Resolve by |
|---|---|---|---|
| Q1 | CIC-IDS2017 `frac`: leading hypothesis **0.02** (6 classes match via `[EXTERNAL]` counts, 9 `[RECALLED]`). NSL-KDD part **closed**: Table 5 is reproduced exactly by per-file round-half-up(0.4 n) summed over Train+ and Test+ (session 10, E1 EXACT `[VERIFIED-DATA]`); the rule is POST-HOC (derived after the global test missed by 1 in two classes) and is confirmed only when CIC-IDS2017's per-day files are tested at M2c with scope = per file against scope = global (DEV-16 Amendment 3) | M2 exit | CIC-IDS2017 at M2c |
| Q2 | Does imblearn's default `SMOTETomek`, run on the **cleaned** CSE counts (S2, not Table 3), give two equal classes near 25,971? Equal is now `[VERIFIED]` on synthetic data; the exact count is unknown | M3 exit | measured once `balance/smote_tomek.py` exists |
| Q3 | Is a from-scratch CNN/ANN/MLP (DEV-05) acceptable as "reasonable defaults", or does it need its own justification section? | M6 design, M8 report | ask the user/instructor before M6 |
| Q4 | NSL-KDD (.463) and UNSW-NB15 (.555) test prevalence is >= 9 sigma off 0.5. `[HYPOTHESIS]` H-nobalance (final `n` = deduplicated size, no balancing) is **REFUTED for NSL-KDD** (sessions 9-10: n 59,292-59,406, share .48) **and for UNSW-NB15** (session 13, D2: 24 pipelines over the partition and raw sets, n 53,456 to 1.09M vs target 42,601-42,603, shares .01-.68 vs .555; DEV-10 Am. 3). The prevalence anomaly is unexplained. Open `[HYPOTHESIS]` **H-ST**: the residual is produced by SMOTETomek on the sampled set; test at M3, pre-registered, no earlier | M3 for H-ST | H-ST at M3 |
| Q5 | Which `combo` version did the paper use? (0.1.3 source was read; the paper gives none) | M5 | re-verify `predict()` semantics at M5 |
| Q7 | UNSW-NB15 raw source: keep or drop the identifier columns `srcip, sport, dstip, dsport, stime, ltime`? They stay ordinary columns in S0 (they may be shortcut features, cf. DEV-08; `sport`/`dsport` are strings with hex and `-`). The partition source has none of them | `preprocess/` | planner, before M3 |
| Q8 | Which UNSW source should `paper_mode` use, `partition` or `raw`? Evidence (D0/D1, session 13): partition = 175,341 + 82,332 rows, attack share .6806 / .5506 (combined .6391), no NaN, 10 categories; raw = 2,540,044 rows, attack share .1265, 57% of rows have a blank in `ct_flw_http_mthd` / `ct_ftp_cmd` / `is_ftp_login` (the pre-registered NaN rule drops 1,452,842 rows, leaving attack share .02). Table 6 (80,960 rows, Generic > Normal) matches neither: D1 NOT-FOUND for C1-C4. Table 6 is an S1-like count of unknown origin | M3 | planner |
| Q9 | Is dropping every row with a blank in a sparse numeric column (the C4 NaN rule) a faithful reading of the paper's "remove NaN"? Not tested; follow-up only as a separately pre-registered session | M3 | planner |

## Carried debt

- `make lint` covers only `src` and `tests`, not `docs/evidence/` (e.g. unsw_nb15_integrity.py has ruff line-length findings). Evidence scripts are read-only by default (`--write-sidecar`); the three frozen pre-registered scripts `data_nsl_kdd.py` / `data_nsl_kdd_perfile.py` / `data_unsw_nb15.py` are exempt (their SHA-256s are recorded in committed sidecars, so they cannot be edited) and always write their sidecar.
- Run-log writer and `environment_info()` (library versions per run, promised by EXPERIMENTS.md)
  are not built; add at M2/M7.
- Unfixed noise: shap emits `PendingDeprecationWarning`s on import (matplotlib colormap API); harmless.

## Risks

| Risk | Impact | Mitigation |
|---|---|---|
| CIC-IDS2017/NSL-KDD/UNSW sampling is only a hypothesis (DEV-03/10/16, Q1/Q4) | `paper_mode` numbers for those datasets may not land on Tables 8-10 | `docs/EXPERIMENTS.md` reports achieved-vs-paper counts; CSE Table 3 is the only exact-match target |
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
