# Project State

> **Current truth only.** Not a history. History lives in `sessions/` and `RESULTS.md`.
> **Hard cap: 200 lines.** If this file exceeds it, the fix is to *delete resolved content*,
> not to add a summary. See the maintenance rule at the bottom.

**Last updated:** 2026-10-01 · **Milestone:** M0 — scaffold, just completed ·
**Sessions completed:** 1

---

## One-line status

M0 is done: full documentation scaffold (`CLAUDE.md`, all seven `docs/` files, `README.md`,
`PROJECT_STATE.md`, `RESULTS.md` pre-populated with every `paper_reported` number from Tables
7–10, `sessions/_TEMPLATE.md`) and the empty `src/apt_ids/` package tree exist. **No
implementation code has been written.** Nothing has been downloaded, run, or measured yet.

---

## What is built

| Layer | State | Notes |
|---|---|---|
| Documentation scaffold (`CLAUDE.md`, `docs/*`, `README.md`) | done | M0; internally cross-checked (NOTATION↔ALGORITHMS↔ARCHITECTURE module names agree; every DEVIATIONS.md ID cited from PAPER_NOTES.md) |
| `PROJECT_STATE.md`, `RESULTS.md`, `sessions/_TEMPLATE.md` | done | `RESULTS.md` has 56 `paper_reported` rows (14 models × 4 datasets) plus DEV-06's duplicate-flag and DEV-07's error-flag rows |
| Directory tree, `__init__.py`/`.gitkeep` placeholders | done | `src/apt_ids/{util,data,preprocess,balance,features,models,eval,bench}` all empty packages |
| `pyproject.toml`, `Makefile` | **not started** | M1 |
| Everything in `src/apt_ids/` | **not started** | M1–M7, in dependency order per `docs/ROADMAP.md` |
| Dataset download (`data/raw/`) | **not started** | no `make data` exists yet; nothing downloaded |

## Next task

**Start M1 — project skeleton.** Write `pyproject.toml` (deps: `scikit-learn`, `xgboost`,
`imbalanced-learn`, `shap`, `pandas`, `numpy`, `pyyaml`, `pytest`, `ruff`, `mypy`), a `Makefile`
with `setup`/`test`/`lint` targets only, and `src/apt_ids/util/` (`config.py`, `logging.py`,
`seeding.py`, `serialization.py`) with tests. Exit condition: `make setup && make test` passes
with a real (not empty) test suite. See `docs/ROADMAP.md` M1 for the full checklist.

## Blockers

None for M1 (pure scaffolding/util work, no data dependency). **Will block M2**: none of the four
datasets are downloaded yet. `make data` does not exist yet either (it lands with M2, per
`docs/ROADMAP.md`) — the user will need to manually source CSE-CIC-IDS2018, CIC-IDS2017,
NSL-KDD, and UNSW-NB15 (`README.md` "Datasets" section once written) since all four require
accepting usage terms that cannot be automated.

## Open questions

| # | Question | Blocks | Resolve by |
|---|---|---|---|
| Q1 | What `frac` for CIC-IDS2017 best approximates Table 4's per-class counts, given the paper states no subsampling method (DEV-03)? | M2 exit | empirical search once the raw data is downloaded, documented in `docs/EXPERIMENTS.md` |
| Q2 | Does `imbalanced-learn`'s current `SMOTETomek` default `k_neighbors=5` still reproduce a ~25,971/25,971 CSE-CIC-IDS2018 balance (Figure 7), or does it need tuning to land close? | M3 exit | measured once `balance/smote_tomek.py` exists |
| Q3 | Is a from-scratch CNN/ANN/MLP architecture (DEV-05) expected by the instructor to be "reasonable defaults" or does it need its own justification section in the report? | M6 design, M8 report | ask the user/instructor before M6 if still open then |

## Carried debt

None yet — no code exists to accrue debt against.

## Risks

| Risk | Impact | Mitigation |
|---|---|---|
| CIC-IDS2017's undocumented subsampling (DEV-03) means our `paper_mode` numbers for that dataset may diverge from Table 8 regardless of how correctly everything else is implemented | could look like an implementation bug when it is a paper gap | `docs/EXPERIMENTS.md` reports achieved-vs-paper counts explicitly; report (M8) states this up front |
| No seed/version is given anywhere in the paper (`docs/PAPER_NOTES.md` §3) | any exact-number reproduction claim beyond "same trend, same ranking" is unfounded | CLAUDE.md §4b and `docs/EXPERIMENTS.md` state this as a known ceiling on reproducibility, not a bug to chase |
| DEV-06's finding (identical DL rows across tables) is an inference from the published numbers, not confirmed by the paper's own authors | if wrong, we'd be flagging a real (if startling) finding as an error | stated as "most likely explanation," with the exact numbers quoted, in `docs/PAPER_NOTES.md` and `docs/DEVIATIONS.md` — falsifiable once our own from-scratch DL models are trained (M6) |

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
| `docs/DEVIATIONS.md` | departures from the paper | append-only |
| `docs/PAPER_NOTES.md` | the GAP/FLAW/FINDING inventory | stable; findings filled in as measured |
| `CLAUDE.md` | how to work here | near-stable |

If a fact could go in two of these, it goes in exactly one — the leftmost row that fits.
