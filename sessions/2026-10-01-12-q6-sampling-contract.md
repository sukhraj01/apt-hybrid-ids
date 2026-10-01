# Session 2026-10-01-12 — Close Q6: per-source sampling contract; integrity scripts read-only by default

**Milestone:** M2 (between M2a and M2b) · **Files read at start:** CLAUDE.md, PROJECT_STATE.md,
sessions/_TEMPLATE.md, docs/ARCHITECTURE.md (data/, D6), docs/DEVIATIONS.md (DEV-16 Am.3, DEV-18 + Am.),
src/apt_ids/data/*, tests/unit/test_nsl_kdd.py + test_sampling.py, tests/integration/test_nsl_kdd_real.py,
docs/evidence/{nsl_kdd,unsw_nb15}_integrity.py, data_nsl_kdd.py + data_nsl_kdd_perfile.py (read only) · **Duration:** _

---

## Pre-flight (recorded before any change, CLAUDE.md §2b rule 4)

- `git --no-optional-locks status --porcelain`: empty (tree clean, branch main, HEAD aa43b5d).
- `ls -la .git | grep -i lock`: empty (no lock files).
- Sessions completed per PROJECT_STATE: 11, so this is session 12.

## Brief

**Task:** Close Q6 by giving every loader's S0 a `source_file` metadata column and `stratified_sample` a
`within=`/`rounding=` contract, and make the two integrity scripts read-only unless `--write-sidecar`.

**Exit condition:** (1) planner decisions 1-5 recorded verbatim in the DEV-18 amendment; (2) contract,
sampler and NSL-KDD loader implement them, `make lint && make test` pass, new unit tests pass; (3) a
data-marked test reproduces Table 5 via `within="source_file", rounding="half_up"` from `load()` output
and the per-file row counts 125,973 / 22,544; (4) frozen scripts data_nsl_kdd.py / data_nsl_kdd_perfile.py
give numerically identical sidecar content in a throwaway worktree; (5) both integrity scripts leave
`git status --porcelain` empty on a default run (twice each); sidecars regenerated with the flag;
(6) docs, ROADMAP, PROJECT_STATE, CLAUDE.md §7 updated; committed with a clean tree.

**Out of scope:** the UNSW loader; any S2 cleaning code; modifying the frozen scripts or their
sidecars; fixing ruff findings in docs/evidence/; ticking any ROADMAP box not done.

**Prior context needed:** PROJECT_STATE Q6; DEV-18 Amendment; DEV-16 Amendment 3.

---

## Prompts *(verbatim)*

```
1.
SESSION (next free NN in sessions/; count in PROJECT_STATE +1) — Close Q6: per-source sampling contract (source_file + stratified_sample within/rounding) and make the integrity scripts read-only by default

AUTHORITY: CLAUDE.md §2 and §2b apply. The design decisions below were made by the planner and are
final. Do not redesign them. Implementation details, naming of helpers, test fixtures and typing fixes
are yours. Log each small decision in the session file.

START: read CLAUDE.md, PROJECT_STATE.md (Q6), the newest two session files, docs/ARCHITECTURE.md (data
layer), docs/DEVIATIONS.md (DEV-18 and its Q6 amendment), src/apt_ids/data/*, tests/unit/data tests,
docs/evidence/nsl_kdd_integrity.py, docs/evidence/unsw_nb15_integrity.py, docs/evidence/data_nsl_kdd.py
and data_nsl_kdd_perfile.py (the last two read only). Pre-flight as usual. Do not run the two integrity
scripts without flags until Part 3 has changed them; until then use only means that leave no
tracked-file churn. Create the session file, write the Brief first, log THIS prompt verbatim.

FROZEN FILES: do NOT modify docs/evidence/data_nsl_kdd.py or data_nsl_kdd_perfile.py. Their SHA-256s
are recorded in committed sidecars. Also leave their sidecars untouched.

PART 1 — PLANNER DECISIONS (record verbatim in the DEV-18 amendment; this closes Q6)
1. Every dataset loader returns S0 with a `source_file` column (category dtype; value = the file stem as
   it exists on disk, e.g. "KDDTrain+", "KDDTest+"), in original concatenation order.
2. LoadedDataset gains `metadata_columns: tuple[str, ...]` (default ()), which for NSL-KDD is
   ("source_file",). Metadata columns are never features, never part of a dedupe key, never seen by any
   model. LoadedDataset exposes ONE way to get the feature list (e.g. a `feature_columns()` method) that
   excludes label, category, raw-label (attack_type) and metadata columns. Downstream code must use it.
3. stratified_sample(frame, by, frac, seed, *, within=None, rounding="half_up"). `rounding` is
   "half_up" or "half_even", both on exact decimal arithmetic (no float noise). With `within=col`, the
   per-class count is round(frac * n) computed separately for each (group, class) cell, and results are
   concatenated in original row order. Counts never depend on the seed. Cells that round to 0 are
   dropped and reported at (group, class) granularity. A missing `within` column, or NaN in it, raises
   LoaderError. Document in the docstring: pandas DataFrame.sample(frac=) rounds with Python round()
   (half-even on floats), the paper's implementation is unknown, E2 showed the two rules coincide at
   0.4 on NSL-KDD (no tie is possible), and ties ARE possible at 0.02 and 0.002 (CIC-IDS2017 and
   CSE-CIC-IDS2018), so M2c/M2d will pre-register both rules.
4. load() stays S0-only. Sampling (S1) is never done inside a loader.
5. Row filters (dedupe etc.) compute their key from feature + label columns only, never metadata
   columns. This is a documented rule now; the code lands with preprocess. Add it to docs/ARCHITECTURE.md
   and to the leakage-invariant (D6) spec wherever D6 is described: "metadata_columns is disjoint from
   the model's feature matrix, and dedupe keys exclude it".

PART 2 — CODE AND TESTS (src/apt_ids/data/, tests/unit/)
- Implement items 1-3 in contract.py, sampling.py, nsl_kdd.py.
- Unit tests (synthetic fixtures): within-group counts per (group, class); counts identical across
  seeds; both rounding rules with tie cases (e.g. a cell of 25 at frac 0.02 -> half_up 1, half_even 0;
  a cell of 5 at frac 0.5 -> 3 vs 2); zero-rounding cells dropped and reported; non-mutation; missing
  or NaN `within` raises; frame order preserved; feature_columns excludes label/category/raw label/
  metadata; load() output has source_file with the right per-row values and metadata_columns set.
- Data-marked regression test on the real files (skips with an explicit reason if absent):
  stratified_sample(S0, by="attack_category", frac=0.4, within="source_file", rounding="half_up")
  reproduces Table 5 (30,821 / 21,354 / 5,630 / 1,500 / 101, [PDF-CHECKED], with a comment citing the
  E1 sidecar), and the per-source_file row counts are 125,973 and 22,544.
- Regression of the frozen scripts WITHOUT leaving tracked-file churn: confirm data_nsl_kdd.py and
  data_nsl_kdd_perfile.py still produce numerically identical verdicts/numbers after your changes (e.g.
  run them in a throwaway `git worktree` with data/raw symlinked, diff the numeric content of the
  sidecars against the committed ones ignoring timestamps/environment fields, then remove the
  worktree). Report the result.
- `make lint && make test` must pass.

PART 3 — INTEGRITY SCRIPTS: READ-ONLY BY DEFAULT
docs/evidence/nsl_kdd_integrity.py and docs/evidence/unsw_nb15_integrity.py (created by the preceding
UNSW-NB15 acquisition session) each rewrite their tracked sidecar (new timestamp) on every run, which
dirties the tree during pre-flight. Change BOTH the same way: the default run only checks, prints the
verdict and sets the exit code, and modifies nothing. A new `--write-sidecar` flag writes the sidecar.
Update each docstring. Then run each once WITH the flag to regenerate its sidecar (each script's own
SHA-256 changed, so the sidecars must be refreshed; these tracked changes are intended and go in the
commit), and run each twice WITHOUT the flag and show `git --no-optional-locks status --porcelain` is
empty each time. Add a one-line convention to CLAUDE.md §7: "Evidence scripts are read-only by default;
sidecars are written only with --write-sidecar." The two frozen pre-registered NSL-KDD scripts are
exempt (record why). New evidence scripts follow the convention.
Do NOT fix the ruff line-length findings in unsw_nb15_integrity.py here unless they fall inside lines
you are already changing; record "make lint does not cover docs/evidence/" as carried debt in
PROJECT_STATE.

PART 4 — DOCS AND COMMIT
- DEV-18 amendment (decisions 1-5 with a one-line rationale each, and the rejected alternatives:
  returning a dict of parts breaks the single-frame contract; sampling inside load() blurs S0/S1).
- docs/ARCHITECTURE.md: contract updated (metadata_columns, feature_columns, source_file, sampling
  signature, S0-only loaders, dedupe-key rule). docs/ALGORITHMS.md if it describes sampling.
- docs/ROADMAP.md: M2b-M2d lines gain "loader provides source_file; sampling uses within=; both
  rounding rules pre-registered" where relevant. Do NOT tick anything not done.
- PROJECT_STATE.md (rewrite, under 200 lines, Sessions +1): Q6 closed. Next task: UNSW-NB15 loader and
  pre-registered checks (M2b); the planner supplies the prompt. Remove debts this session cleared.
- Finish the session file: What was done, Findings, Handover, Checklist, decisions made on your own.
- One commit (or two if the sidecar regeneration reads better separated), explicit paths only, tree
  clean, nothing under data/ staged, attribution lines per the harness.

FINAL REPORT (max 20 lines): what changed in the contract, the test counts (unit and data-marked),
the Table 5 regression result, the frozen-script regression result, confirmation that neither integrity
script dirties the tree any more, commit hash(es), tree state, decisions made on your own, anything
unexpected.
```

## Decisions made on my own (running log)

- `LoadedDataset` carries the raw-label column as `raw_label_column: str | None = None` (the prompt
  named only metadata_columns; `feature_columns()` needs to know the raw label to exclude it).
- `source_file` is the LAST column of the frame (after `label`), categories in concatenation order.
- `nsl_kdd.load()` now IGNORES `config.sample_frac` (documented in its docstring, tested) rather than
  raising: `sample_frac` is a shared run-config field that the orchestrator applies, so raising would
  make a valid config unloadable. Alternative (raise `LoaderError`) rejected for that reason.
- `round_count(frac, n, rounding)` added beside the unchanged `round_half_up` (frozen scripts import
  `round_half_up` and call `stratified_sample` positionally; both signatures kept compatible).
- `StratifiedSample.counts` / `dropped` keys are class labels without `within`, `(group, class)` with it.
- Group and class iteration order is sorted-by-str; with `within=None` the RNG draw order equals the old
  code, so previous seeds give the same rows.
- Two commits: integrity scripts + sidecars + CLAUDE.md §7 first (so the read-only demonstration is run
  against committed sidecars), contract + docs second.
- UNSW ada sidecar regenerated on ada (script + provenance copied to a temp dir, run with `--host ada
  --write-sidecar`, sidecar copied back, temp dir removed; Python 3.9 there). Not left on ada.
- Frozen NSL-KDD scripts are exempt from the read-only convention because their SHA-256s are recorded in
  committed sidecars (they are pre-registered); editing them would invalidate those records.

## What was done *(AI-generated)*

- `src/apt_ids/data/contract.py`: `LoadedDataset` + `raw_label_column`, `metadata_columns`, `feature_columns()`.
- `src/apt_ids/data/sampling.py`: `within=`, `rounding=` ("half_up"/"half_even"), `round_count`; docstring
  records the pandas/paper rounding facts. `src/apt_ids/data/nsl_kdd.py`: `source_file`, S0-only.
- Tests: `tests/unit/test_sampling.py` (+13), `tests/unit/test_nsl_kdd.py` (sampling test replaced, +3),
  `tests/integration/test_nsl_kdd_real.py` (+ Table 5 regression via `within="source_file"`).
- `docs/evidence/nsl_kdd_integrity.py`, `unsw_nb15_integrity.py`: `--write-sidecar`, read-only default;
  3 sidecars regenerated. `CLAUDE.md` §7 convention.
- Docs: DEV-18 Amendment 2 (decisions 1-5 + rejected alternatives), ARCHITECTURE (`data/` contract, D6
  item 5), ROADMAP (M2b-d lines, contract line ticked), PROJECT_STATE rewritten (159 lines).
- ALGORITHMS.md describes sampling only as CSE `frac=0.002`; no change needed.

## Findings

- Tests: 107 unit tests pass (was 94), 2 `data`-marked tests pass. `make lint` (ruff, format, mypy) clean.
- Table 5 regression: `stratified_sample(S0, "attack_category", 0.4, within="source_file",
  rounding="half_up")` on the real `load()` output gives 30,821 / 21,354 / 5,630 / 1,500 / 101 (59,406),
  no dropped cells; per-source_file rows 125,973 / 22,544.
- Frozen-script regression: ran data_nsl_kdd.py and data_nsl_kdd_perfile.py (both exit 0) in a throwaway
  `git worktree` (HEAD + working-tree `src/`, `data/raw` symlinked), then removed it. Both sidecars equal
  the committed ones in every key (D0-D3, E1-E3, data and script SHA-256s, seeds, tags, pandas/python);
  only the `utc` timestamp differs. Tree untouched afterwards.
- The prompt's premise "each script's own SHA-256 changed, so the sidecars must be refreshed" does not
  hold: the two integrity sidecars do not record a script hash (their filename is the data manifest
  hash). The regenerated sidecars therefore differ from the old ones by `run_at_utc` only. Regenerated
  anyway as instructed.
- Read-only demonstration: after commit 1, each integrity script run twice with no flag, exit 0 each time,
  `git status --porcelain -- docs/evidence results` empty each time.
- `make lint` does not cover `docs/evidence/` (carried debt, PROJECT_STATE). I did not touch the ruff
  line-length findings there (my edits to that file were in lines I changed; the new lines are < 100).
- Dead ends: none. Shell note: in zsh `$O` holding ssh options is not word-split; pass options inline.

## Numbers

No benchmark runs this session (the Table 5 regression is a test, and reproduces the E1 numbers already
in RESULTS.md); nothing appended to RESULTS.md.

## Deviations opened or changed

DEV-18 Amendment 2 (planner decisions 1-5; closes Q6). DEV-18 "Concatenation" bullet updated to point to it.

---

## Handover

**State after:** every loader contract item is settled; NSL-KDD S0 carries `source_file`; the sampler does
per-(group, class) sampling under both rounding rules; the integrity scripts are read-only by default.

**Next task:** UNSW-NB15 loader and pre-registered checks (M2b); the planner supplies the prompt (see
PROJECT_STATE "Next task").

**New blockers:** none (CIC-IDS2017 acquisition still needs the owner, before M2c).

**Questions opened / closed:** Q6 closed. No new questions.

## Checklist

- [x] Start-of-session tree and .git lock check recorded; no out-of-band changes
- [x] `PROJECT_STATE.md` rewritten (not appended) and still under 200 lines (159)
- [x] `RESULTS.md` appended, one line per run (no runs this session)
- [x] `docs/ROADMAP.md` boxes ticked (only the contract line; nothing not done)
- [x] `docs/DEVIATIONS.md` updated (DEV-18 Amendment 2)
- [x] Committed, message explains *why*
