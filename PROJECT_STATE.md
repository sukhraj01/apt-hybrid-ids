# Project State

> **Current truth only.** Not a history. History lives in `sessions/` and `RESULTS.md`.
> **Hard cap: 200 lines.** If this file exceeds it, the fix is to *delete resolved content*,
> not to add a summary. See the maintenance rule at the bottom.

**Last updated:** 2026-10-01 · **Milestone:** M1 — project skeleton done (session 5 housekeeping; sessions 6-7 stopped data-acquisition attempts) · **Sessions completed:** 7

---

## One-line status

M0 docs are done and the M1 skeleton exists: `make setup`, `make test`, `make lint` work;
`src/apt_ids/util/` (config, logging, seeding, serialization) is implemented and tested; versions
are pinned in `constraints.txt` (resolved versions: see the session-04 file). Two library
behaviours the docs only recalled are now `[VERIFIED]` by `tests/unit/test_library_assumptions.py`.
No dataset code, no data, nothing benchmarked. `.git` is verified intact (fsck clean, no lock
files); `CLAUDE.md` §2b now holds the owner's working agreement (scoped prompts, read-only planning
chats, no workarounds, record anomalies first) and §4 step 4 requires a tree/lock check recorded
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
| Every other `src/apt_ids/*` package | **not started** | empty packages; M2-M7 per `docs/ROADMAP.md` |
| Dataset download (`data/raw/`) | **blocked** | NSL-KDD: official page withdrawn, no copy on ada; nothing downloaded |

## Next task

M2a — NSL-KDD only: `data/nsl_kdd.py` with the shared loader return contract (ARCHITECTURE
§data), unit tests on a tiny synthetic fixture, and a verification script that checks DEV-16
(about 40% of Train+ union Test+) and the Q4 H-nobalance cleaning test against the real files in
`data/raw/nsl_kdd/`.

Session numbering: sessions 6 and 7 (files `-06-` and `-07-data-acquisition-*`) both STOPPED without
acquiring data. After the blocker below is resolved, run an acquisition session first; the M2a session
file is then `sessions/2026-10-01-08-m2a-nsl-kdd.md` (or next free number).

## Blockers

**NSL-KDD has no official download (session 7, STOPPED at CLAUDE.md §2b rule 3).** Ada access is fine
(`ssh -o BatchMode=yes -o ConnectTimeout=15 sukhraj.singh@ada-gw1.iiit.ac.in`; `ada.iiit.ac.in` is the
retired node). But https://www.unb.ca/cic/datasets/nsl.html now says "We apologize, this dataset is no
longer available." and lists the files without links. No copy exists on ada (`$HOME`, `/share7`).
Nothing was downloaded; nothing remains on ada. Owner must choose and name a source: another
documented-origin source (the session prompt forbade mirrors, so the owner must amend it), files the
owner already holds, files from the paper's authors/institution, or dropping NSL-KDD (then say how
DEV-16/Q4 are handled). The page's licence permits mirroring with citation; that does not pick a source.
The other three datasets are unacquired and their official pages are unchecked.

## Open questions

| # | Question | Blocks | Resolve by |
|---|---|---|---|
| Q1 | CIC-IDS2017 `frac`: leading hypothesis **0.02** (6 classes match via `[EXTERNAL]` counts, 9 `[RECALLED]`); NSL-KDD ~ 40% of Train+ u Test+ (DEV-16, `[RECALLED]`) | M2 exit | confirm against the real files at M2 |
| Q2 | Does imblearn's default `SMOTETomek`, run on the **cleaned** CSE counts (S2, not Table 3), give two equal classes near 25,971? Equal is now `[VERIFIED]` on synthetic data; the exact count is unknown | M3 exit | measured once `balance/smote_tomek.py` exists |
| Q3 | Is a from-scratch CNN/ANN/MLP (DEV-05) acceptable as "reasonable defaults", or does it need its own justification section? | M6 design, M8 report | ask the user/instructor before M6 |
| Q4 | NSL-KDD (.463) and UNSW-NB15 (.555) test prevalence is >= 9 sigma off 0.5. `[HYPOTHESIS]` **H-nobalance**: their final `n` is just the deduplicated size, no balancing. **M2 test:** apply the paper's cleaning to the real data, no resampling; NSL `n` in [57,771, 57,773] and UNSW `n` in [42,601, 42,603] supports it, otherwise rejected (DEV-10 Amendment 2) | M2/M3 for those two datasets | open; do not invent another explanation |
| Q5 | Which `combo` version did the paper use? (0.1.3 source was read; the paper gives none) | M5 | re-verify `predict()` semantics at M5 |

## Carried debt

- `docs/ROADMAP.md` M3 line "`balance/smote_tomek.py` — both `paper_mode` and `honest_mode`" is
  stale after D3 (balance has no mode). Fix when M3 starts.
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
