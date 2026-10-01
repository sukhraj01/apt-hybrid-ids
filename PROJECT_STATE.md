# Project State

> **Current truth only.** Not a history. History lives in `sessions/` and `RESULTS.md`.
> **Hard cap: 200 lines.** If this file exceeds it, the fix is to *delete resolved content*,
> not to add a summary. See the maintenance rule at the bottom.

**Last updated:** 2026-10-01 · **Milestone:** M0 — scaffold; architecture made implementable in session 4 ·
**Sessions completed:** 4

---

## One-line status

M0 docs are done. Session 3 re-read the paper PDF (`docs/paper/`): 0 of 422 checked numbers disagreed
with the repo. Session 4 (docs only) fixed `docs/ARCHITECTURE.md`: splitting moved upstream into
`split/`, every fitted step is fitted on the training fold only, and the paper's counts are tied to
named stages S0–S4. `paper_arithmetic.py`: 82/82 checks pass. **No implementation code exists.**
Nothing downloaded, run, or measured.

## What the docs now say that the M0 text did not (read `docs/DEVIATIONS.md` amendments)

- **DEV-09 / DEV-15:** the paper's hybrid is combo's *hard-label* mean thresholded at 0.5 (an OR
  for two estimators) `[SOURCE-READ]`, and its "AUC" is `(TPR+TNR)/2` on hard labels
  `[PAPER-ARITHMETIC]`. `paper_mode` default = OR; soft voting is a variant; comparing both is a
  candidate contribution.
- **DEV-06 / DEV-07:** CNN/ANN/MLP rows are internally impossible; a second Eq. 4 error (UNSW KNN).
- **DEV-02/03/10/16:** CSE Table 3 is exactly `round(0.002 × class total)` (M2 acceptance test);
  CIC-IDS2017 is probably `frac 0.02` and NSL-KDD ≈ 40% of Train+∪Test+ (both partly `[RECALLED]`).
- **DEV-14:** test sets are not all ~50/50 (NSL .463, UNSW .555).
- **Architecture (D1–D6, `docs/ARCHITECTURE.md`):** `split/splitters.py` is upstream of everything
  fitted and depends only on `util`; `eval/cv.py` is gone; `balance` has no `mode` (only
  `fit_resample`); the run order lives in `bench/harness.py`. Row filters are stateless and run
  before the split in both modes. `honest_mode` order per fold: encoder/const-drop -> SMOTETomek ->
  corr filter -> MI selector -> scaler -> model (DEV-01 amendment). `paper_mode` fits selection and
  scaling on the train split (DEV-17, FILL).
- **Counts:** Tables 2–6 are **pre-cleaning** (stage S1); Fig 7 is post-cleaning (S2). Only CSE
  Table 3 at S1 is an exact target; S3/S4 are tolerance targets.

## What is built

| Layer | State | Notes |
|---|---|---|
| Documentation scaffold (`CLAUDE.md`, `docs/*`, `README.md`) | done, amended | `docs/ARCHITECTURE.md` fold-fitting design fixed in session 4 |
| `docs/evidence/paper_arithmetic.py` | done | stdlib; reads `RESULTS.md` `paper_reported` rows; constants `[PDF-CHECKED]` |
| `docs/paper/saini2023-hybrid-ensemble-apt.pdf` | filed, unmodified | CC BY-NC-ND (its p.1); verify claims against it |
| `PROJECT_STATE.md`, `RESULTS.md`, `sessions/` | done | `RESULTS.md`: 56 table rows + DL/F1 flag rows + UNSW-KNN F1 flag |
| Directory tree, `__init__.py`/`.gitkeep` placeholders | done | all `src/apt_ids/*` empty packages |
| `pyproject.toml`, `Makefile` | **not started** | M1 |
| Everything in `src/apt_ids/` | **not started** | M1–M7 per `docs/ROADMAP.md` |
| Dataset download (`data/raw/`) | **not started** | |

## Next task

M1 — project skeleton: `pyproject.toml`, `Makefile` with `setup`/`test`/`lint`,
`src/apt_ids/util/` (as written in `docs/ROADMAP.md`). After installing deps, add one test that
verifies sklearn `train_test_split` gives `n_test = ceil(0.3 n)` and imblearn `SMOTETomek`'s
default `sampling_strategy` / `TomekLinks` behaviour; on pass, promote those `[RECALLED]` tags to
`[VERIFIED]`.

## Blockers

None for the next task or M1. **Will block M2**: no dataset is downloaded and `make data` does not
exist; the user must source CSE-CIC-IDS2018, CIC-IDS2017, NSL-KDD, UNSW-NB15 manually (usage terms).

## Open questions

| # | Question | Blocks | Resolve by |
|---|---|---|---|
| Q1 | CIC-IDS2017 `frac`: leading hypothesis **0.02** (6 classes match via `[EXTERNAL]` counts, 9 `[RECALLED]`); NSL-KDD ≈ 40% of Train+∪Test+ (DEV-16, `[RECALLED]`) | M2 exit | confirm against the real files at M2 |
| Q2 | Does imblearn's default `SMOTETomek`, run on the **cleaned** CSE counts (S2, not Table 3), give two equal classes near 25,971? Expect equal, not exact | M3 exit | measured once `balance/smote_tomek.py` exists |
| Q3 | Is a from-scratch CNN/ANN/MLP (DEV-05) acceptable as "reasonable defaults", or does it need its own justification section? | M6 design, M8 report | ask the user/instructor before M6 |
| Q4 | NSL-KDD (.463) and UNSW-NB15 (.555) test prevalence is ≥ 9σ off 0.5. `[HYPOTHESIS]` **H-nobalance**: their final `n` is just the deduplicated size, no balancing. **M2 test:** apply the paper's cleaning to the real data, no resampling; NSL `n ∈ [57,771, 57,773]` and UNSW `n ∈ [42,601, 42,603]` supports it, otherwise rejected (DEV-10 Amendment 2) | M2/M3 for those two datasets | open; do not invent another explanation |
| Q5 | Which `combo` version did the paper use? (0.1.3 source was read; the paper gives none) | M5 | re-verify `predict()` semantics against the pinned version at M5 |

## Carried debt

- `docs/ROADMAP.md` M3 line "`balance/smote_tomek.py` — both `paper_mode` and `honest_mode`" is
  slightly stale after D3 (balance has no mode); session 4 was barred from touching it. Fix when
  M3 starts.
- `docs/ROADMAP.md` boxes otherwise unticked (nothing implemented).

## Risks

| Risk | Impact | Mitigation |
|---|---|---|
| CIC-IDS2017/NSL-KDD/UNSW sampling is only a hypothesis (DEV-03/10/16, Q1/Q4) | `paper_mode` numbers for those datasets may not land on Tables 8–10 | `docs/EXPERIMENTS.md` reports achieved-vs-paper counts; CSE Table 3 is the only exact-match target |
| No seed/version anywhere in the paper | exact-number claims beyond trend and ranking are unfounded | stated as a ceiling in CLAUDE.md §4b and `docs/EXPERIMENTS.md` |
| Several amendments rest on `[RECALLED]` facts (sklearn `ceil` rule, imblearn Tomek default, dataset class counts) | a wrong recollection would propagate | each is tagged in place; verify at M1/M2 against pinned libraries and real files |
| The `ceil(0.3n)` split assumption underlies DEV-10's n ranges | ranges shift if the split differed | stated as an assumption in DEV-02/DEV-10 |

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
