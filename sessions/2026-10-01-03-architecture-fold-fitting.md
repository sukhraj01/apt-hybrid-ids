# Session 2026-10-01-03 — Make honest_mode implementable on paper (architecture fold-fitting)

**Milestone:** M0 (docs amendment, pre-M1) · **Files read at start:** `PROJECT_STATE.md`,
`docs/ARCHITECTURE.md` (full), `docs/DEVIATIONS.md` (full, incl. DEV-01/02/10/13/14/15),
`docs/PAPER_NOTES.md` §3, targeted greps of `docs/ALGORITHMS.md`, `docs/NOTATION.md`,
`docs/ROADMAP.md`, `docs/EXPERIMENTS.md`, `CLAUDE.md` · **Duration:** one session

---

## Brief *(written before any work)*

**Task:** Fix `docs/ARCHITECTURE.md` so `honest_mode` is implementable without violating the
dependency direction (splitting moves upstream; every fitted step is fitted on the training fold
only), define where each paper count sits in the pipeline, and correct the two derivations that
rest on the false premise that Tables 2–6 are post-cleaning counts. Docs only, no code.

**Exit condition:**
- `python docs/evidence/paper_arithmetic.py` exits 0.
- `grep -rn "eval\.cv" docs CLAUDE.md` empty except deliberate quoted "was" text in an Amendment;
  `grep -rn "998" docs` empty.
- ARCHITECTURE.md has no path where an upstream module imports `eval`.
- `git diff HEAD~1 --stat` touches only: CLAUDE.md, PROJECT_STATE.md, README.md, the named docs,
  `docs/evidence/paper_arithmetic.py`, the two session files.
- One commit, not pushed.

**Out of scope:** any code or new directory under `src/`; downloading data; re-reading the PDF;
changing any `paper_reported` value; ROADMAP changes beyond edit 7; `RESULTS.md`.

**Prior context needed:** DEV-01/02/10/13/14/15, `docs/ARCHITECTURE.md`, PAPER_NOTES §3.2, audit
finding Q6 (from session 3).

---

## Prompts *(verbatim, in order, no summarizing)*

```
1.
SESSION 4 — Make honest_mode implementable on paper: fix docs/ARCHITECTURE.md's dependency direction and fold-fitting design, define where each paper count sits in the pipeline, and correct two derivations that rest on a false premise. Docs only, no code.

START (per CLAUDE.md §4)
1. Read PROJECT_STATE.md.
2. Context ladder: this task touches balance/features and the pipeline order, so read
   docs/ARCHITECTURE.md in full, docs/DEVIATIONS.md DEV-01/02/10/13/14/15, docs/PAPER_NOTES.md §3.2,
   and grep docs/ALGORITHMS.md, docs/NOTATION.md, docs/ROADMAP.md, CLAUDE.md for "eval.cv",
   "balance(", "mode" and "998". Do not read README.md except where edit 9 says.
3. `git status` (expect clean). Create sessions/2026-10-01-03-architecture-fold-fitting.md from
   sessions/_TEMPLATE.md. Fill the Brief. Paste THIS ENTIRE PROMPT verbatim under "Prompts".

THE TWO PROBLEMS

P1. Dependency direction is violated by the design. ARCHITECTURE.md declares
    util <- data -> preprocess -> balance -> features -> models -> eval, with splitting in
    eval/cv.py, and says nothing upstream may import eval. But honest_mode needs `balance` to
    run AFTER a split. It also needs the scaler, the Pearson filter and the MI selector fitted
    on the training fold only, and the docs only mention the resampler. Left as is, honest_mode
    keeps leaking through feature selection and scaling.

P2. Two derivations rest on a false premise (audit finding Q6). Tables 2-6 are PRE-cleaning
    counts: the paper removes duplicates, NaN and infinities before balancing, and Fig 7's
    pre-balancing bars read about 26.4k benign / 4.6k attack, not Table 3's 26,969 / 5,495.
    - "26,969 - 25,971 = 998 Tomek pairs" (PAPER_NOTES §3, docs/evidence/paper_arithmetic.py)
      is invalid. SMOTE equalises to the POST-cleaning benign count N_b (about 26.4k), so the
      pair count is N_b - 25,971, unknown, probably 400-450. What survives: both balanced
      classes are equal (25,971 each), which fits TomekLinks(sampling_strategy='all') removing
      one sample of each class per pair. [RECALLED, imblearn defaults, verify at M1].
    - F4's claim that UNSW "Table 6 is probably not the data that was split" assumed Table 6 is
      the input to SMOTETomek. Deduplication could shrink 80,960 rows to about 42.6k. What
      survives untouched is the PREVALENCE anomaly (test positives .463 NSL, .555 UNSW vs about
      .50 expected after SMOTETomek). Replace the size argument with a [HYPOTHESIS]:
      H-nobalance: for NSL-KDD and UNSW-NB15 the paper's final n is just the deduplicated
      size, with no class-balancing effect. Falsifiable at M2/M3: apply the paper's cleaning to
      the real data; if the row count lands in NSL n in [57,771, 57,773] and UNSW n in
      [42,601, 42,603] with NO resampling, H-nobalance is supported. If not, it is rejected.

DESIGN DECISIONS (write these into ARCHITECTURE.md as decisions, with rationale; do not
re-open them)

D1. Splitting moves upstream. New package src/apt_ids/split/ (module splitters.py:
    paper_mode_split, honest_mode_folds), depending only on util. eval/cv.py is removed from the
    design; eval keeps metrics, roc, run_classifier. DO NOT create the directory (docs only);
    M3 creates it.

D2. Two kinds of step, one contract.
    - STATELESS row filters (drop exact-duplicate rows, rows with NaN/inf, Timestamp column):
      applied BEFORE the split in both modes. Reason: duplicate rows straddling a split are
      themselves leakage; dropping rows learns nothing from labels.
    - FITTED steps (learn from data): constant-column dropper, Protocol one-hot encoder (Fig 8
      shows Protocol_6/Protocol_0), Pearson correlation filter (learns the drop list), MI
      selector (learns the ranking), scaler (mean/std), resampler, classifier. Contract:
      fit(X_train, y_train) then transform(X); the resampler exposes fit_resample and is applied
      to the TRAINING data only, never to validation/test.

D3. balance/ loses its `mode` parameter. balance.smote_tomek exposes fit_resample only. The
    ORDER of operations lives in bench/harness.py, which is where CLAUDE.md §7 says the
    paper/honest parameter belongs. Update every doc that cites `balance.smote_tomek.balance(X,
    y, mode)`.

D4. The two orders of operations:
    paper_mode (Figure 1 order): stateless row filters -> SMOTETomek on the FULL data -> split
      70:30 -> fit encoder / constant-drop / corr filter / MI selector / scaler on the TRAIN
      split -> fit model on train -> evaluate on test.
      The paper never states where selection/scaling are fitted; Fig 1 and the §3.2 bullet order
      put them after splitting, so fit them on the train split. Record as new DEV-17 (FILL).
    honest_mode: stateless row filters -> split (stratified k-fold, multiple seeds) -> PER FOLD,
      fit on the TRAIN fold only, in the paper's own relative order: encoder / constant-drop ->
      SMOTETomek (train fold only) -> corr filter -> MI selector -> scaler -> model; evaluate on
      the untouched validation fold at its natural prior.
      Keeping the paper's relative order (SMOTETomek on unscaled features) is deliberate: it
      isolates the leakage fix (DEV-01) as the ONLY change, so any paper_mode vs honest_mode gap
      is attributable. Put this as an Amendment under DEV-01. List "SMOTE after scaling" as a
      candidate ADD in docs/ROADMAP.md's stretch section (one line), not implemented.

D5. Count bookkeeping. Name the stages and log per-class counts at each:
    S0 raw files | S1 after stratified sampling (the level of Tables 2-6) | S2 after cleaning
    (the level of Fig 7) | S3 after SMOTETomek (paper_mode only) | S4 after the split.
    Achieved-vs-paper comparisons are made at the matching stage only:
      S1 vs Tables 3-6 (CSE-CIC-IDS2018: must be EXACT, per F3a; the others are hypotheses),
      S2 vs Fig 7 (approximate, read from bars),
      S3/S4 vs 51,942 and the test sizes (tolerance, NOT exact, because the cleaning outcome is
      unknown).

D6. Leakage invariant tests (spec only): (i) every fitted step's learned state is identical
    whether or not held-out rows are present (perturb held-out rows, state unchanged);
    (ii) in honest_mode no held-out row index reaches the resampler; (iii) after row cleaning
    zero duplicate rows remain, so none can straddle a split; (iv) for the same seed,
    paper_mode and honest_mode produce different train/test row sets.

EDITS
 1. docs/ARCHITECTURE.md: redraw the dependency diagram with split/ upstream; rewrite the
    balance/, features/, eval/ sections and add the stage list S0-S4 and the two orders D4.
    State explicitly: dependency rule unchanged ("nothing upstream imports eval").
 2. Replace the identifier `eval.cv` with `split.splitters` in place everywhere it appears
    (ARCHITECTURE, ALGORITHMS, NOTATION, DEVIATIONS DEV-01/02/13, ROADMAP M3, CLAUDE.md §3
    layout: add split/, shorten the eval/ line). Identifier replacement only, no semantic change;
    list the files changed in the session file.
 3. Replace `balance.smote_tomek.balance(X, y, mode)` per D3 everywhere it appears.
 4. DEVIATIONS.md: Amendment under DEV-01 (D4 honest order); NEW DEV-17 FILL (D4 paper_mode
    fit location); Amendment under DEV-10 replacing the UNSW size argument with H-nobalance and
    its test; remove "998 pairs" reasoning wherever it appears.
 5. PAPER_NOTES.md §3 and docs/evidence/paper_arithmetic.py: remove the 998 derivation. Keep
    the check "both balanced classes are equal (25,971 each)". Re-run the script: it must still
    pass, with the 998 check deleted or rewritten as "N_b - 25,971 is unknown; bounded by Fig 7".
    Do not weaken any other check.
 6. docs/EXPERIMENTS.md: Target 1 keeps "Table 3 reproduced EXACTLY" but labelled "at stage S1";
    add "final balanced n and test size are matched within tolerance, not exactly".
 7. docs/ROADMAP.md: ONLY (a) the M3 exit condition (replace "within a few rows of 15,583" with
    a tolerance on S3/S4 plus equal class counts), (b) the D6 tests added to M3's test list,
    (c) the one-line ADD candidate in the stretch section. Touch nothing else.
 8. PROJECT_STATE.md: rewrite (not append), under 200 lines, Sessions completed: 4. Close Q6.
    Reword Q2 ("from the CLEANED counts, not Table 3; expect equal classes near 25,971, not
    exact"). Add H-nobalance to Q4 with its M2 test. Next task = "M1 — project skeleton"
    exactly as already written in docs/ROADMAP.md, plus: "after installing deps, add one test
    that verifies sklearn train_test_split n_test = ceil(0.3 n) and imblearn SMOTETomek's
    default sampling_strategy / TomekLinks behaviour; on pass, promote those [RECALLED] tags
    to [VERIFIED]."
 9. Housekeeping: (a) create sessions/2026-10-01-00-m0-scaffold.md from the template: facts you
    can establish (scaffold produced earlier on 2026-10-01 by a Claude Code session; list the
    files from the baseline commit), prompts NOT captured: put a clearly marked placeholder
    "PROMPTS NOT CAPTURED - user to fill in" and invent nothing; (b) README.md: change
    "unb.ac.ca" to "unb.ca" in the CIC-IDS2017 URL, and "All four attack classes per dataset"
    to "All attack classes in each dataset". No other README edit.

EXIT CONDITIONS (all checkable)
 - `python docs/evidence/paper_arithmetic.py` exits 0.
 - `grep -rn "eval\.cv" docs CLAUDE.md` returns nothing except inside quoted "was" text you
   deliberately keep in an Amendment block; `grep -rn "998" docs` returns nothing.
 - ARCHITECTURE.md no longer contains a path where an upstream module imports eval.
 - `git diff HEAD~1 --stat` touches ONLY: CLAUDE.md, PROJECT_STATE.md, README.md, the docs
   named above, docs/evidence/paper_arithmetic.py, the two session files. No src/, tests/,
   configs/, pyproject.toml, Makefile, RESULTS.md.
 - One commit, message explains why. Not pushed.

OUT OF SCOPE
 Any code or new directory under src/; downloading data; re-reading the PDF (nothing here
 needs it); changing any paper_reported value; any ROADMAP change beyond edit 7.

END OF SESSION (CLAUDE.md §4)
 Complete the session file (AI-generated marks, dead ends, handover). The Next task line is the
 M1 line from edit 8.
```

---

## What was done

All files below are **AI-generated** (Claude Code); none human-edited yet.

- `docs/ARCHITECTURE.md` — new dependency diagram (`split/` upstream, depends only on `util`),
  new section "Pipeline stages, step kinds, and the two orders" (D1–D6, stages S0–S4), new
  `split/` section, rewritten `preprocess/` (stateless vs fitted; adds `encoding.py`),
  `balance/` (no `mode`), `features/` (fit/transform classes, fitted per fold), `eval/` (no
  `cv.py`), `bench/` rows.
- `docs/DEVIATIONS.md` — Amendment under DEV-01 (honest order); Amendment 2 under DEV-10
  (H-nobalance + test; old UNSW bullet marked superseded, text kept); new **DEV-17** (FILL).
- `docs/PAPER_NOTES.md` §3 — withdrew the Tomek-pair derivation and the "SMOTETomek cannot
  produce ~23.6k from 61,472" clause (amendment notes, not silent deletion).
- `docs/evidence/paper_arithmetic.py` — the 998 check replaced by "both balanced classes equal
  (2 x 25,971 == 51,942)" and "N_b - 25,971 unknown; Table 3 only an upper bound"; one label
  edited (UNSW 23.6k check, condition unchanged). 81 -> 82 checks, all pass, exit 0.
- `docs/EXPERIMENTS.md` Target 1 (labelled "at stage S1", tolerance note); `docs/ROADMAP.md`
  (M3 exit, D6 tests, ADD candidate, plus the identifier rename on the `split/splitters.py` line).
- `PROJECT_STATE.md` rewritten (Sessions completed 4; Q6 closed; Q2/Q4 reworded).
- `sessions/2026-10-01-00-m0-scaffold.md` created (prompts NOT captured; placeholder for the user).
- `README.md` — the two requested edits only.

**Identifier replacement `eval.cv` -> `split.splitters` (edit 2), files changed:** `docs/ARCHITECTURE.md`
(rewritten), `docs/ALGORITHMS.md`, `docs/NOTATION.md`, `docs/DEVIATIONS.md` (DEV-01/02/13),
`docs/ROADMAP.md` (M3), `CLAUDE.md` (§3 layout: added `split/`, shortened `eval/`; also reworded
the `preprocess/` and `balance/` layout lines to match D2/D3).

## Findings

- The honest-mode leak was wider than the resampler: Pearson drop list, MI ranking and scaler all
  learn from rows. Fixed in the design only (D2).
- **Dead end / scope note:** the previous `balance(X, y, mode)` design could not be saved by moving
  the call site; `balance` importing `eval` for the split was the root cause, so splitting had to
  move upstream rather than add a back-import.
- Open implementation detail recorded, not decided: an all-NaN column vs. the row-level NaN filter
  (ARCHITECTURE D2 note); resolve at M2/M3 against real files.
- "UNSW 23.6k positives" arithmetic check in `paper_arithmetic.py` is still true arithmetic but no
  longer supports a size conclusion; only its label changed.
- H-nobalance is a hypothesis with a stated falsifier; nothing was measured.

## Numbers

None. Docs only; nothing run except `docs/evidence/paper_arithmetic.py` (no `RESULTS.md` rows).

## Deviations opened or changed

- DEV-01 — Amendment: honest_mode order, every fitted step fit on the train fold, paper order kept.
- DEV-10 — Amendment 2: size argument withdrawn; H-nobalance and its M2/M3 test.
- DEV-17 — NEW (FILL): `paper_mode` fits selection and scaling on the train split.
- DEV-02 / DEV-13 — identifier rename only.

---

## Handover

**State after:** `docs/ARCHITECTURE.md` specifies an implementable `honest_mode` with no
upstream-imports-eval path; counts have named stages; two false derivations are withdrawn.

**Next task:** M1 — project skeleton: `pyproject.toml`, `Makefile` with `setup`/`test`/`lint`,
`src/apt_ids/util/` (as written in `docs/ROADMAP.md`). After installing deps, add one test that
verifies sklearn `train_test_split` gives `n_test = ceil(0.3 n)` and imblearn `SMOTETomek`'s
default `sampling_strategy` / `TomekLinks` behaviour; on pass, promote those `[RECALLED]` tags to
`[VERIFIED]`.

**New blockers:** none.

**Questions opened / closed:** Q6 closed. Q2 reworded (cleaned counts, equal not exact). Q4 now
carries H-nobalance and its M2 test.

**Known stale line left on purpose:** ROADMAP M3 "`balance/smote_tomek.py` — both `paper_mode` and
`honest_mode`" (session scope forbade touching it); recorded in PROJECT_STATE carried debt.

## Checklist

- [x] `PROJECT_STATE.md` rewritten (not appended) and still under 200 lines (~122)
- [x] `RESULTS.md` appended — N/A, no runs
- [x] `docs/ROADMAP.md` boxes ticked — N/A, only edit-7 items touched
- [x] `docs/DEVIATIONS.md` updated if the paper was departed from
- [ ] Committed, message explains *why*
