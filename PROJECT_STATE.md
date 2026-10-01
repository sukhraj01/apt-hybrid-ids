# Project State

> **Current truth only.** Not a history. History lives in `sessions/` and `RESULTS.md`.
> **Hard cap: 200 lines.** If this file exceeds it, the fix is to *delete resolved content*,
> not to add a summary. See the maintenance rule at the bottom.

**Last updated:** 2026-10-01 · **Milestone:** M1 done; M2a done (NSL-KDD loader + checks, session 9) · **Sessions completed:** 9

---

## One-line status

M0 docs are done and the M1 skeleton exists: `make setup`, `make test`, `make lint` work;
`src/apt_ids/util/` (config, logging, seeding, serialization) is implemented and tested; versions
are pinned in `constraints.txt` (resolved versions: see the session-04 file). Two library
behaviours the docs only recalled are now `[VERIFIED]` by `tests/unit/test_library_assumptions.py`.
NSL-KDD raw files are acquired and `[VERIFIED-DATA]` (session 8); its loader, the stratified sampler
and pre-registered data checks D0-D3 exist and ran (session 9). `.git` is verified intact (fsck clean, no lock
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
  CIC-IDS2017 is probably `frac 0.02` and NSL-KDD ~ 40% of Train+ u Test+ (both partly `[RECALLED]`).
  The sklearn `ceil(0.3 n)` rule behind DEV-10's n ranges is `[VERIFIED]`; that the paper used
  `train_test_split` is still an assumption.
- **DEV-14:** test sets are not all ~50/50 (NSL .463, UNSW .555).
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
| `src/apt_ids/data/` | NSL-KDD done (M2a) | `LoadedDataset` (frame, label/category columns, natural prior), `LoaderError`, `stratified_sample` (round-half-up, seed-independent counts), `nsl_kdd.load`; DEV-18. Other 3 loaders not started |
| `docs/evidence/data_nsl_kdd.py` | done, ran once | D0-D3 pre-registered in commit 14cffb7, sidecar `results/logs/data_nsl_kdd_9a5aae96ebc45771.json`; 94 unit tests + 1 `data`-marked structure test (`tests/integration/`, run with `pytest tests/integration -m data`) |
| Every other `src/apt_ids/*` package | **not started** | empty packages; M2b-M7 per `docs/ROADMAP.md` |
| `data/raw/nsl_kdd/` | acquired `[VERIFIED-DATA]` | 4 `.txt` files, read-only; `docs/evidence/nsl_kdd_integrity.py` exit 0 (sidecar `results/logs/nsl_kdd_integrity_0e9e90d54ec8d71d.json`). `[VERIFIED-DATA]` class counts (session 9) equal the recalled ones. origin_status MIXED: Test+, Test-21, Train+_20Percent official-archived (Wayback of nsl.cs.unb.ca) + 4-5 GitHub copies; **Train+ mirror-corroborated only** (5 identical GitHub copies). Official 2019 `NSL-KDD.zip` never archived. Recalled line counts 125,973 / 22,544 **matched** (no recalled_mismatch). Other 3 datasets: unacquired, official pages unchecked |

## Next task

M2b: UNSW-NB15. Check its official page first and acquire the data under `CLAUDE.md` §2b rules 5
and 6 (official host if available; otherwise licence recorded, >= 2 independent byte-identical
copies, provenance JSON with `origin_status`, integrity script). Then its loader under
`src/apt_ids/data/` using `LoadedDataset`/`stratified_sample`, with the Q4 UNSW test
(`n` in [42,601, 42,603], no balancing) written as a pre-registered criterion before any count is
computed. Session file: next free number after 09. If the official page is down and no second
independent copy exists, stop with a report (rule 5e) rather than substituting a look-alike.

Working ada host (acquisition is fast there, slow from the Mac): `ssh -o BatchMode=yes
-o ConnectTimeout=15 sukhraj.singh@ada-gw1.iiit.ac.in`. Ada files quota is 3000 files.

## Blockers

None. (Before acquiring the other three datasets, check their official pages first; not yet done.)

## Open questions

| # | Question | Blocks | Resolve by |
|---|---|---|---|
| Q1 | CIC-IDS2017 `frac`: leading hypothesis **0.02** (6 classes match via `[EXTERNAL]` counts, 9 `[RECALLED]`). NSL-KDD part **closed narrowly**: 0.4 of Train+ u Test+ is within 1 row of Table 5 in every class but exact in only 3 of 5 (normal +1, Probe +1 under round-half-up); F = {0.4} on the 0.0001 grid, no exact f (DEV-16 Amendment 2) | M2 exit | CIC-IDS2017 at M2c |
| Q2 | Does imblearn's default `SMOTETomek`, run on the **cleaned** CSE counts (S2, not Table 3), give two equal classes near 25,971? Equal is now `[VERIFIED]` on synthetic data; the exact count is unknown | M3 exit | measured once `balance/smote_tomek.py` exists |
| Q3 | Is a from-scratch CNN/ANN/MLP (DEV-05) acceptable as "reasonable defaults", or does it need its own justification section? | M6 design, M8 report | ask the user/instructor before M6 |
| Q4 | NSL-KDD (.463) and UNSW-NB15 (.555) test prevalence is >= 9 sigma off 0.5. `[HYPOTHESIS]` **H-nobalance** (final `n` = deduplicated size, no balancing). **NSL-KDD part REFUTED** (session 9, pre-registered): dedupe + 40% sampling gives n = 59,164 (V1) / 59,303-59,326 (V2), not 57,771-57,773; the .463 prevalence anomaly stays unexplained. **UNSW test (n in [42,601, 42,603]) still open** (DEV-10 Amendment 2, DEV-16 Amendment 2) | M2b for UNSW | pre-register and run at M2b; do not invent another explanation for NSL |
| Q5 | Which `combo` version did the paper use? (0.1.3 source was read; the paper gives none) | M5 | re-verify `predict()` semantics at M5 |

## Carried debt

- `RESULTS.md` still carries the prose line "None yet. First `measured` line lands with M2..." under
  "Measured (ours)"; it is stale but left because that file is append-only. Fix in a session that
  says so.
- `docs/ARCHITECTURE.md` `data/` section still says loaders return a tuple; the code returns the
  `LoadedDataset` dataclass (same three fields plus `category_column`). Fix when the second loader lands.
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
