# Project State

> **Current truth only.** Not a history. History lives in `sessions/` and `RESULTS.md`.
> **Hard cap: 200 lines.** If this file exceeds it, the fix is to *delete resolved content*,
> not to add a summary. See the maintenance rule at the bottom.

**Last updated:** 2026-10-01 · **Milestone:** M0 — scaffold, audited against the PDF in session 3 ·
**Sessions completed:** 3

---

## One-line status

M0 docs are done. Session 3 independently re-read the paper PDF (now `docs/paper/`): **0 of 422
checked numbers disagreed** with the repo (392 table cells, 30 matrix/AUC values), 81/81
`paper_arithmetic.py` checks still pass, and three wording errors were fixed (DEV-08/PAPER_NOTES
SHAP rank, ALGORITHMS stage 4 one-hot, PAPER_NOTES tag tally). **No implementation code exists.**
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

## What is built

| Layer | State | Notes |
|---|---|---|
| Documentation scaffold (`CLAUDE.md`, `docs/*`, `README.md`) | done, amended | `docs/ARCHITECTURE.md` has a known issue (below) |
| `docs/evidence/paper_arithmetic.py` | done | stdlib; reads `RESULTS.md` `paper_reported` rows; constants `[PDF-CHECKED]` |
| `docs/paper/saini2023-hybrid-ensemble-apt.pdf` | filed, unmodified | CC BY-NC-ND (its p.1); verify claims against it |
| `PROJECT_STATE.md`, `RESULTS.md`, `sessions/` | done | `RESULTS.md`: 56 table rows + DL/F1 flag rows + UNSW-KNN F1 flag |
| Directory tree, `__init__.py`/`.gitkeep` placeholders | done | all `src/apt_ids/*` empty packages |
| `pyproject.toml`, `Makefile` | **not started** | M1 |
| Everything in `src/apt_ids/` | **not started** | M1–M7 per `docs/ROADMAP.md` |
| Dataset download (`data/raw/`) | **not started** | |

## Next task

Fix docs/ARCHITECTURE.md so honest_mode is implementable without violating the dependency
direction (move splitting upstream of balance; scaler, correlation filter and MI selector
fit on the training fold only), and clear the remaining housekeeping: M0 session stub
(sessions/2026-10-01-00-m0-scaffold.md; prompts not captured, leave a marked placeholder
for the user); README CIC-IDS2017 URL typo (unb.ac.ca -> unb.ca) and 'All four attack
classes' wording.

(After that: M1 — `pyproject.toml`, `Makefile` with `setup`/`test`/`lint`, `src/apt_ids/util/`.)

## Blockers

None for the next task or M1. **Will block M2**: no dataset is downloaded and `make data` does not
exist; the user must source CSE-CIC-IDS2018, CIC-IDS2017, NSL-KDD, UNSW-NB15 manually (usage terms).

## Open questions

| # | Question | Blocks | Resolve by |
|---|---|---|---|
| Q1 | CIC-IDS2017 `frac`: leading hypothesis **0.02** (6 classes match via `[EXTERNAL]` counts, 9 `[RECALLED]`); NSL-KDD ≈ 40% of Train+∪Test+ (DEV-16, `[RECALLED]`) | M2 exit | confirm against the real files at M2 |
| Q2 | Does imblearn's default `SMOTETomek` reproduce CSE's 25,971/25,971 from Table 3's 32,464 rows? | M3 exit | measured once `balance/smote_tomek.py` exists |
| Q3 | Is a from-scratch CNN/ANN/MLP (DEV-05) acceptable as "reasonable defaults", or does it need its own justification section? | M6 design, M8 report | ask the user/instructor before M6 |
| Q4 | NSL-KDD (prevalence .463) and UNSW-NB15 (.555) test sets are ≥ 9σ off 0.5, so they were not balanced as described; UNSW Table 6 (61,472 + 19,488) cannot yield ≈ 23.6k positives. Why? | M2/M3 for those two datasets | open; no explanation offered, do not invent one |
| Q5 | Which `combo` version did the paper use? (0.1.3 source was read; the paper gives none) | M5 | re-verify `predict()` semantics against the pinned version at M5 |
| Q6 | Fig 7 (p11, session 3, visual read ±~100 rows) shows the pre-balancing bars at ≈26.4k (class 0) and ≈4.6k (class 1), not Table 3's 26,969 / 5,495. If the benign count entering SMOTETomek is ≈26.4k, the "998 Tomek pairs per class" derivation (26,969 − 25,971) in PAPER_NOTES §3 and `paper_arithmetic.py` does not hold. Unresolved; no doc changed | M3 exit (Q2) | measure at M2/M3 after cleaning + dedup; do not assume |

## Carried debt

- `docs/ARCHITECTURE.md` honest_mode/dependency-direction issue and the housekeeping list in
  "Next task" (PAPER_NOTES tally and DEV-08 / ALGORITHMS stage 4 wording are now done).
- Unrelated to numbers, the `docs/ROADMAP.md` boxes were not touched in session 3 (out of scope).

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
