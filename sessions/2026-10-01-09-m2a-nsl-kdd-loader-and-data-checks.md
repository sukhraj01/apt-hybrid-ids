# Session 2026-10-01-09 — M2a: NSL-KDD loader, sampling, and pre-registered data checks

**Milestone:** M2a · **Files read at start:** CLAUDE.md, PROJECT_STATE.md, sessions/_TEMPLATE.md, session 08 (tail), docs/ARCHITECTURE.md (D5, `util/`, `data/`), docs/DEVIATIONS.md (DEV-10, DEV-16, DEV-17), docs/EXPERIMENTS.md (Target 3), docs/ROADMAP.md (M2/M3), docs/evidence/provenance/nsl_kdd.json, docs/evidence/nsl_kdd_integrity.py, src/apt_ids/util/*, pyproject.toml, Makefile, paper PDF Table 5 · **Duration:** _

---

## Brief *(written before any work)*

**Task:** Build the NSL-KDD loader and stratified sampler, pre-register the D0-D3 data checks, then run them once against the real files and record the verdicts.

**Exit condition:**
- `make lint && make test` pass (mypy strict, ruff); the `data`-marked integration test has been run once for real and reported.
- Commit 1 (code, tests, `docs/evidence/data_nsl_kdd.py`, UNRUN, pre-registered) contains no real-data class counts.
- Commit 2: the script has been run once; sidecar `results/logs/data_nsl_kdd_<16 hex>.json` exists; `measured` lines in RESULTS.md (one per criterion outcome); DEV-18 added; DEV-16 amended with D0-D3 outcomes; PROJECT_STATE.md rewritten (<200 lines); ROADMAP M2a ticked and M3 `balance` line fixed.
- The criteria are fixed: a REFUTED outcome is a finished, successful session; no variants, no range widening.

**Out of scope:** UNSW-NB15 and the other two datasets; cleaning/balancing/splitting modules (M3); any model; any retuning of the pre-registered criteria.

**Prior context needed:** DEV-16 (NSL recalled counts), DEV-10 Amendment 2 (H-nobalance, Q4), ARCHITECTURE D5 (stages S0/S1/S2), session 08 (acquisition and provenance).

---

## Start-of-session checks (recorded BEFORE any change)

- `git --no-optional-locks status --short`: empty (clean). `ls -la .git | grep -i lock`: empty.
- `ps aux | grep "[g]it "`: one hit, `ugrep` (the IDE's search tool, a false positive on the pattern); no git process.
- `git log --oneline | head -3`: 543c4ee, b744886, 9569511 (543c4ee is the required baseline).
- `data/raw/nsl_kdd/`: 4 accepted files (+ `_candidates/`), read-only. `python docs/evidence/nsl_kdd_integrity.py` exit 0 (sidecar `results/logs/nsl_kdd_integrity_0e9e90d54ec8d71d.json`).
- `PROJECT_STATE.md`: 125 lines. Next free session number: 09.
- Side effect of my own pre-flight: re-running the integrity script rewrote `run_at_utc` in the tracked sidecar `results/logs/nsl_kdd_integrity_0e9e90d54ec8d71d.json`; reverted with `git checkout -- <file>` before commit (timestamp-only diff).

## Table 5 check against the PDF

`pdftotext` of `docs/paper/saini2023-hybrid-ensemble-apt.pdf`, Table 5 "Dataset records for NSL-KDD dataset": Normal 30,821; DoS 21,354; Probe 5630; R2L 1500; U2R 101. Sum 59,406. These equal the values quoted in DEV-16, so there is no difference to record. The constants T_c in the script are tagged `[PDF-CHECKED]`.

---

## Prompts *(verbatim, in order, no summarizing)*

```
1.
SESSION (next free NN in sessions/; count in PROJECT_STATE +1) — M2a: NSL-KDD loader, sampling, and pre-registered data checks

AUTHORITY AND STYLE
CLAUDE.md §2 and §2b apply, including rule 5 (decision rights). Solve tactical problems yourself and
keep going: paths, flags, typing errors, fixture design, small doc inconsistencies in files you are
already touching (list them in the session file). Stop only for the categories in rule 5. One
more reserved decision for THIS session: the pre-registered criteria below are fixed. If a result
comes out negative (REFUTED), that is a finished, successful session. Do NOT add variants, widen
ranges or retune to rescue a hypothesis. Record follow-up ideas as open questions instead.

START
1. Read CLAUDE.md, PROJECT_STATE.md, the newest two session files, docs/ARCHITECTURE.md (data
   layer, the loader contract, stage names S0 raw / S1 sampled / S2 cleaned), docs/ALGORITHMS.md,
   docs/DEVIATIONS.md (DEV-03, DEV-15, DEV-16, DEV-17), docs/PAPER_NOTES.md and docs/EXPERIMENTS.md
   (Tables 2-6 and the NSL-KDD rows), docs/evidence/provenance/nsl_kdd.json, the integrity script,
   src/apt_ids/util/*, pyproject.toml, Makefile.
2. Pre-flight: no git process, no lock files, clean status, `git log --oneline | head -3` shows
   543c4ee or later, data/raw/nsl_kdd/ has the accepted files and
   `python docs/evidence/nsl_kdd_integrity.py` exits 0. Fix small things yourself and log them.
3. Create the session file, write the Brief first, log THIS prompt verbatim.
4. Read Table 5 (NSL-KDD per-class counts) from the paper PDF in docs/paper/ and cross-check it
   against docs/. Use the PDF value if they differ, record the difference, and tag the constants
   [PDF-CHECKED]. Do not take any count from my recall.

PART 1 — CODE (src/apt_ids/data/, follow docs/ARCHITECTURE.md; my sketch is the fallback where it
is silent. If they disagree, ARCHITECTURE wins; note the difference in the session file)
- contract.py: frozen dataclass LoadedDataset(frame, label_column, category_column,
  natural_positive_rate); exception LoaderError.
- sampling.py: stratified_sample(frame, by, frac, seed). For each class c take exactly
  round(frac * N_c) rows without replacement, using the project seeding util. Use Python's
  round-half-to-even only if documented; otherwise use an explicit, tested rounding rule and
  state which one in the docstring and DEV note. Classes that round to 0 are dropped and the call
  reports which. The input frame is not mutated. frac must be in (0, 1], otherwise LoaderError.
  Counts must not depend on the seed. Only which rows are chosen does.
- nsl_kdd.py: read_nsl_kdd_file(path): exactly 43 comma-separated fields per line, no header; the 41
  standard KDD feature names, then `label`, then `difficulty`; correct dtypes; a wrong field count
  raises LoaderError with the line number. load(config, seed): concatenate KDDTrain+ then KDDTest+
  (plain concatenation, no set-union, no provenance column), drop `difficulty`, add
  `attack_category` in {normal, DoS, Probe, R2L, U2R} via the standard attack-type mapping, and
  add the binary label per the contract (0 = normal, 1 = any attack). natural_positive_rate is
  computed from the data. An unknown label raises LoaderError. The mapping is [RECALLED]. Build it
  from the label set actually present in the files plus public documentation (KDD Cup attack-type
  list, Tavallaee et al.). Every label you assign must carry a documented source in the DEV-18
  entry. The category is used only for stratification/reporting, never for the paper's binary
  label.
- Tests (tests/unit, synthetic fixtures only, no real data): sampling counts, no replacement,
  seed reproducibility, counts independent of seed, zero-rounding drop, non-mutation, bad frac;
  reader: wrong field count, header present, bad dtype; loader: concatenation order, difficulty
  dropped, mapping complete over the fixture labels, unknown label raises, binary label and
  natural_positive_rate correct. Add one real-data integration test marked `data` that skips with an
  explicit reason when the files are absent. It asserts structure only (columns, category set,
  row count equals the integrity script's total) and must not print or assert per-class counts.
  Register the marker. `make lint && make test` must pass (mypy strict, ruff). Also run that
  integration test once for real and report it.

PART 2 — PRE-REGISTRATION (write BEFORE any class count is computed from real data)
Write the criteria below into the session file AND the docstring of docs/evidence/data_nsl_kdd.py,
implement the script, and commit code + tests + script UNRUN as commit 1 (the message says
"pre-registered, not yet run"). Commit 1 must contain no real-data class counts.

Notation: S0 = Train+ concatenated with Test+; T_c = paper Table 5 count for category c.
- D0 (informational, runs first): per-category AND per-label counts of S0, for Train+ and Test+
  separately, compared with the RECALLED counts in DEV-16 (Train+ 67,343 / 45,927 / 11,656 / 995 / 52
  for normal/DoS/Probe/R2L/U2R; Test+ 9,711 / 7,458 / 2,421 / 2,754 / 200). Report equal / not equal
  per cell. The per-label counts exist so the mapping can be audited.
- D1 (exact): with f = 0.4, does round(f * N_c) equal T_c for ALL five categories, where N_c are the
  S0 counts? EXACT if yes, otherwise NOT-EXACT with the per-class differences.
- D2 (H40): let F = { f in [0.30, 0.50], grid step 0.0001 : |round(f * N_c) - T_c| <= 1 for every c }.
  H40 SUPPORTED if 0.4 is in F. Otherwise REFUTED. Report F as intervals, plus the f values (if any)
  that give an exact match.
- D3 (H-nobalance, Q4, NSL-KDD only): target total n in [57,771, 57,773] (the balanced-n range
  from DEV-16/F4) and attack share within +-0.01 of 8,031/17,332 = 0.4634. Variants, by exact-duplicate
  removal on all 41 feature columns plus the label (document the exact rule): V1 = dedupe S0, then
  stratified_sample at f = 0.4 by attack_category; V2 = stratified_sample at f = 0.4, then dedupe.
  Seeds 0-19 (V1 sampling counts are seed-independent by construction, but run all seeds anyway and
  say so). A "hit" is a (variant, seed) whose n and share are both in range.
  Outcome per variant: SUPPORTED if hits >= 10/20; WEAK if 1-9/20; REFUTED if 0/20.
  Report the n distribution and the share for each variant.
Fixed output: a verdict line per criterion, the sidecar
results/logs/data_nsl_kdd_<first 16 hex of sha256(manifest hash + script sha256)>.json (the
manifest hash is the one the integrity script uses; the sidecar also records the SHA-256 of the
data files, the script's SHA-256, the Python and pandas versions, the seeds, and all D0-D3
numbers), and exit code 0 whatever the verdicts. Exit 1 only if the script itself fails.

PART 3 — RUN AND RECORD (commit 2)
- Run the script. Show the verdicts and the sidecar path.
- Append `measured` lines to RESULTS.md, one per criterion outcome, following that file's existing
  line format exactly.
- DEV-18 (new): NSL-KDD schema: `difficulty` dropped, the 5-category mapping with its sources,
  the rounding rule, concatenation instead of union.
- DEV-16: an Amendment block with the measured outcomes of D0-D3. Use the tags [VERIFIED-DATA]
  and [RECALLED] precisely: a recalled count that the data confirmed gets confirmed, one that it
  contradicted gets corrected.
- PROJECT_STATE.md: rewrite (under 200 lines). Sessions +1. M2a done. Update the NSL-KDD portions of
  Q1 and Q4 with the verdicts. The next task is the acquisition of UNSW-NB15 under §2b rules 5 and 6
  (check its official page first), then its loader. Change that if the findings call for it.
- docs/ROADMAP.md: add M2a-M2d sub-lines under M2 and tick M2a. While you are in that file, fix the
  stale M3 line for balance/smote_tomek.py (it should not say "both paper_mode and honest_mode":
  `balance` has no mode parameter, the run order lives in bench/harness.py) and list that as a
  small decision.
- Finish the session file: What was done, Findings, Numbers, Handover, Checklist, and the list of
  decisions you made on your own.
- `make lint && make test` again. Commit 2 with explicit paths only. Verify nothing under data/
  is staged and the tree is clean. Attribution lines as the harness specifies.

FINAL REPORT (max 30 lines): the D0 table (Train+/Test+ per category vs recalled), D1 verdict with the
per-class diffs if any, D2 verdict and F, D3 per-variant hits/20 and the n/share ranges, the
mapping labels you had to add and their sources, test counts, both commit hashes, tree state, the
decisions you made on your own, and anything unexpected. No recap of steps.
```

---

## Pre-registration (written BEFORE any class count is computed from real data)

Notation: S0 = KDDTrain+ concatenated with KDDTest+ (plain concatenation); T_c = paper Table 5 count for category c `[PDF-CHECKED]`: normal 30,821, DoS 21,354, Probe 5,630, R2L 1,500, U2R 101.

- **D0 (informational, runs first):** per-category and per-label counts of S0, Train+ and Test+ separately, compared with the `[RECALLED]` DEV-16 counts (Train+ 67,343 / 45,927 / 11,656 / 995 / 52 for normal/DoS/Probe/R2L/U2R; Test+ 9,711 / 7,458 / 2,421 / 2,754 / 200). Equal / not equal per cell. Per-label counts exist so the mapping can be audited.
- **D1 (exact):** with f = 0.4, does `round(f * N_c) == T_c` for all five categories (N_c = S0 counts)? EXACT if yes, otherwise NOT-EXACT with per-class differences. Rounding rule: round-half-up, `floor(f * N_c + 0.5)`, computed on exact decimal arithmetic (see `sampling.py` docstring).
- **D2 (H40):** F = { f in [0.30, 0.50], grid step 0.0001 : |round(f * N_c) - T_c| <= 1 for all c }. H40 SUPPORTED if 0.4 is in F, otherwise REFUTED. Report F as intervals, plus f values (if any) that match exactly.
- **D3 (H-nobalance, Q4, NSL-KDD only):** target n in [57,771, 57,773] and attack share within +-0.01 of 8,031/17,332 = 0.4634. Dedup rule: exact duplicates over all 41 feature columns plus `label`, keeping the first occurrence (the `difficulty` column and the derived category are not part of the key). V1 = dedupe S0, then `stratified_sample` at f = 0.4 by `attack_category`. V2 = `stratified_sample` at f = 0.4, then dedupe. Seeds 0-19 (V1 counts are seed-independent by construction; all seeds are run anyway). A hit is a (variant, seed) with n and share both in range. Per variant: SUPPORTED if hits >= 10/20; WEAK if 1-9/20; REFUTED if 0/20. Report the n distribution and the share.
- **Fixed output:** a verdict line per criterion; sidecar `results/logs/data_nsl_kdd_<first 16 hex of sha256(manifest_sha256 + script_sha256)>.json`; exit 0 whatever the verdicts; exit 1 only if the script itself fails.

This text is also the docstring of `docs/evidence/data_nsl_kdd.py`.

---

## What was done
*(filled at the end)*

## Findings
*(filled at the end)*

## Numbers
*(filled at the end)*

## Deviations opened or changed
*(filled at the end)*

---

## Handover
*(filled at the end)*

## Checklist

- [ ] Start-of-session tree and .git lock check recorded; no out-of-band changes, or they are recorded and explained
- [ ] `PROJECT_STATE.md` rewritten (not appended) and still under 200 lines
- [ ] `RESULTS.md` appended, one line per run
- [ ] `docs/ROADMAP.md` boxes ticked
- [ ] `docs/DEVIATIONS.md` updated if the paper was departed from
- [ ] Committed, message explains *why*
