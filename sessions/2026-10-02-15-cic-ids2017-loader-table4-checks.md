# Session 2026-10-02-15 — M2c: CIC-IDS2017 loader and pre-registered Table 4 / sampling-rule checks

**Milestone:** M2c · **Files read at start:** CLAUDE.md, PROJECT_STATE.md, session files 13 and 14 (12 only by name), `docs/ARCHITECTURE.md` (data layer), `docs/DEVIATIONS.md` (DEV-03, DEV-10, DEV-16 and Amendments, DEV-18 Amendment 2, DEV-19), `docs/PAPER_NOTES.md` / `docs/EXPERIMENTS.md` (CIC-IDS2017 rows), `docs/ROADMAP.md` (M2), provenance JSON, `cic_ids2017_integrity.py` (head), `data/{contract,sampling,nsl_kdd,unsw_nb15}.py`, their tests, `data_nsl_kdd_perfile.py` (read only), the paper PDF text (Table 4) · **Duration:** one session

---

## Start-of-session record (CLAUDE.md §4 step 4, §2b rule 4)

- `git status --short`: empty (clean). HEAD c1921cb. `ls -la .git | grep -i lock`: nothing. `pgrep -l git`: nothing.
- Pre-flight: `nsl_kdd_integrity.py`, `unsw_nb15_integrity.py`, `cic_ids2017_integrity.py` each run read-only, "exit 0 (all gates pass)"; tree still clean afterwards (they print "sidecar: not written").
- Q6 contract present: `LoadedDataset.metadata_columns` / `feature_columns()` / `raw_label_column`, `stratified_sample(within=, rounding=)`, `round_count`.
- Machine: Sukhraj.local, macOS 15.7.1 arm64, 8 GiB RAM (`hw.memsize` 8,589,934,592), free disk 13 GiB; nothing leaves the Mac.
- Sessions that exist: 00-14. The pending "UNSW raw-blank addendum" has not run (no such session file).

## Brief *(written before any work)*

**Task:** Write the CIC-IDS2017 loader (S0 only, `source_file`, header stripped, canonical classes) and run the pre-registered Table 4 / sampling-rule checks D0-D3.

**Exit condition:** (1) `src/apt_ids/data/cic_ids2017.py` + unit tests + one structure-only `data` test, `make lint && make test` pass; (2) commit 1 holds the loader, tests and the UNRUN `docs/evidence/data_cic_ids2017.py` with criteria D0-D3 in its docstring, and no measured per-class count anywhere; (3) the script is run once with `--write-sidecar`, the D1 verdict, BENIGN counts and sidecar path are shown, RESULTS.md lines appended, DEV-21 written, DEV-03 and DEV-16 amended, PROJECT_STATE rewritten (< 200 lines, Sessions +1), ROADMAP M2c ticked, commit 2.

**Out of scope:** CSE-CIC-IDS2018 (M2d), any cleaning/balancing/preprocessing (no SMOTETomek), the UNSW raw-blank addendum, any extra rule variant or widened range, copying data off the Mac.

**Prior context needed:** DEV-03 (+ Amendment), DEV-16 Amendment 3 (NSL-KDD per-file post-hoc), DEV-18 Amendment 2 (Q6 contract), the NSL-KDD/UNSW loaders as templates, F4 target for CIC-IDS2017 in DEV-10.

---

## Prompts *(verbatim, in order, no summarizing)*

```
1.
SESSION (next free NN in sessions/; count in PROJECT_STATE +1) — M2c: CIC-IDS2017 loader and pre-registered Table 4 / sampling-rule checks

AUTHORITY: CLAUDE.md §2 and §2b apply (rule 5 decision rights). The design decisions and criteria below are
fixed by the planner. A negative result is a finished, successful session: do NOT add variants, widen ranges
or retune to rescue a hypothesis. Follow-up ideas become open questions, not extra runs.

START: read CLAUDE.md, PROJECT_STATE.md, the newest three session files, docs/ARCHITECTURE.md (data layer as
amended by Q6), docs/DEVIATIONS.md (DEV-03, DEV-16 incl. the post-hoc per-file amendment, DEV-18, DEV-19),
docs/PAPER_NOTES.md and docs/EXPERIMENTS.md (CIC-IDS2017 rows, Table 4, F4 target values),
docs/evidence/provenance/cic_ids2017.json and cic_ids2017_integrity.py, the NSL-KDD and UNSW loaders and their
tests as templates, and data_nsl_kdd_perfile.py as the template for the sampling-rule script (read only: it is
frozen). Pre-flight: no git process, no locks, clean tree, HEAD is c1921cb or later, all integrity scripts exit
0 in read-only mode, the Q6 contract is present. Create the session file, write the Brief first, log THIS
prompt verbatim. Re-read Table 4 from the PDF yourself ([PDF-CHECKED]); take no Table 4 value from this prompt.
Resources: the full dataset is 2.83M rows x 79 columns; be memory-aware (counts via usecols/chunked reads,
hash-based dedupe), and record machine, Python and pandas versions in the sidecar. Copy nothing off the Mac.

PART 1 — LOADER (fixed design; src/apt_ids/data/cic_ids2017.py, follow the NSL-KDD/UNSW loader shape)
- load(config, seed) returns S0 only (concatenation of the eight CSVs in this fixed chronological order:
  Monday-WorkingHours, Tuesday-WorkingHours, Wednesday-workingHours, Thursday-WorkingHours-Morning-WebAttacks,
  Thursday-WorkingHours-Afternoon-Infilteration, Friday-WorkingHours-Morning,
  Friday-WorkingHours-Afternoon-PortScan, Friday-WorkingHours-Afternoon-DDos; files are under
  data/raw/cic_ids2017/MachineLearningCVE/). It ignores config.sample_frac (as the other loaders; document and
  test it). Uses the Q6 contract: source_file (file stem) in metadata_columns, raw_label_column="attack_type".
- Header: strip leading/trailing whitespace from every column name and change nothing else (original case and
  internal spaces stay, so names match the paper's figures). Record the full original-to-stripped mapping in
  DEV-21. If any names collide after stripping, or the file already holds repeated names (for example
  "Fwd Header Length" twice), disambiguate deterministically with pandas' ".1" suffix rule, keep BOTH columns,
  and list them in DEV-21. Do not drop columns.
- Output columns: the 78 feature columns (as stripped); `attack_type` = the raw Label string, stripped, exactly as
  in the file (the original Label column is replaced by it); `attack_category` = canonical class name in Table 4's
  naming, from a documented mapping (raw -> canonical; note any raw label that contains the Unicode replacement
  character U+FFFD or a dash variant; record the exact code points); `label` = binary int (0 = BENIGN,
  1 = anything else); `source_file`. label_column="label", category_column="attack_category". A label not in
  the mapping raises LoaderError. DEV-21 lists every mapping with its justification (the data plus Table 4).
- Values: do not clean. Keep NaN and +-inf (including the "Infinity" strings in the rate columns) as float
  values; no row filtering and no downcasting that changes values (state the dtype rule you choose and why).
- Tests (synthetic fixtures): leading spaces in headers, repeated header names, "Infinity" and NaN cells, a
  label with U+FFFD, trailing whitespace in a label, unknown label raises, mapping complete over the fixture
  labels, file order, source_file values, metadata_columns and feature_columns, label binary, natural_positive_rate,
  sample_frac ignored. Data-marked structure test (skips with an explicit reason if files are absent): columns,
  per-source_file row counts (Monday 529,918; Tuesday 445,909; Wednesday 692,703; Thursday morning 170,366;
  Thursday afternoon 288,602; Friday morning 191,033; Friday PortScan 286,467; Friday DDoS 225,745; total
  2,830,743) and category set subset of the Table 4 classes; it must not print or assert per-class counts.
- `make lint && make test` pass.

PART 2 — PRE-REGISTRATION (commit 1: loader, tests, docs/evidence/data_cic_ids2017.py UNRUN; message says
"pre-registered, not yet run"; no real per-class count may appear in the commit). The script follows the
CLAUDE.md §7 convention (read-only by default; --write-sidecar writes
results/logs/data_cic_ids2017_<first 16 hex of sha256(manifest hash + script sha256)>.json). Criteria go into its
docstring AND the session file.

Notation: T_c = Table 4 counts; N_c = global count of canonical class c in S0; N_{f,c} = count in source file f.
[RECALLED] counts (my memory, sums verified by me: they add to 2,830,743 and to each file's row count):
 global: BENIGN 2,273,097; DoS Hulk 231,073; PortScan 158,930; DDoS 128,027; DoS GoldenEye 10,293;
 FTP-Patator 7,938; SSH-Patator 5,897; DoS slowloris 5,796; DoS Slowhttptest 5,499; Bot 1,966; Web Attack
 Brute Force 1,507; Web Attack XSS 652; Infiltration 36; Web Attack Sql Injection 21; Heartbleed 11.
 per file: Monday BENIGN 529,918. Tuesday BENIGN 432,074, FTP-Patator 7,938, SSH-Patator 5,897. Wednesday BENIGN
 440,031, Hulk 231,073, GoldenEye 10,293, slowloris 5,796, Slowhttptest 5,499, Heartbleed 11. Thursday morning
 BENIGN 168,186, Brute Force 1,507, XSS 652, Sql Injection 21. Thursday afternoon BENIGN 288,566, Infiltration 36.
 Friday morning BENIGN 189,067, Bot 1,966. Friday PortScan BENIGN 127,537, PortScan 158,930. Friday DDoS BENIGN
 97,718, DDoS 128,027.
The script verifies these sums itself.

- D0 (informational, runs first): per-file and global counts by raw attack_type and by canonical category;
  equal / not equal against the recalled counts per cell; per-file counts of rows holding NaN or +-inf
  (informational: Tables 2-6 are pre-cleaning counts).
- D1 (verdict). f = 0.02. Four rules: scope {global, per-file} x rounding {half_up, half_even}, per canonical
  category, with the Q6 sampling rule (counts by arithmetic on the cell counts; classes that round to 0 are
  dropped, and a class missing from Table 4 counts as 0). EXACT iff every Table 4 class equals the rule's count.
  Report EXACT / NOT-EXACT per rule with per-class differences.
  Pre-registered prediction (written before any real count, from the recalled counts): each attack class sits in
  one file, so global and per-file agree on all attack classes; no 0.02 x count lies on a .5 tie, so the two
  roundings coincide; the scopes differ only in BENIGN: per-file 45,461, global 45,462. So: Table 4 BENIGN =
  45,461 -> per-file EXACT, global NOT-EXACT; = 45,462 -> global EXACT, per-file NOT-EXACT; anything else ->
  all NOT-EXACT. State in the output, in these words, that a per-file win rests on ONE discriminating integer:
  it is moderate, not strong, confirmation of the post-hoc NSL-KDD finding.
- D2 (informational, no verdict): scan f in [0.0100, 0.0400] step 0.0001 for each scope x rounding; list the f
  intervals with an exact 100% match with Table 4, and say whether (scope, 0.02) is the only exact match
  inside each scope.
- D3 (informational, no verdict): deterministic baselines for later work. With the rule(s) EXACT in D1 (if none,
  per-file half_up), report the sampled total n and attack share; then (a) dedupe-first-then-sample and (b)
  sample-then-dedupe (seeds 0-19), where dedupe removes exact duplicates over feature_columns() plus label,
  first occurrence kept, after dropping rows with NaN or +-inf (counts reported). Also report 2 x (BENIGN count
  after each pipeline) and the gap of each pipeline's n and share to the F4 target for CIC-IDS2017 (n in
  [89,051, 89,053], prevalence .502; take the exact fraction from docs). State the gaps as unexplained and
  carried to M3 (hypothesis H-ST: SMOTETomek). Do NOT run SMOTETomek or any balancing here.
Outputs: verdict lines for D1, the informational tables for D0/D2/D3, a sidecar with the data file SHA-256s, the
script SHA-256, versions, machine and all numbers; exit 0 whatever the verdicts, 1 only if the script itself
fails.

PART 3 — RUN AND RECORD (commit 2)
- Run with --write-sidecar. Show the D1 verdict, the BENIGN counts, and the sidecar path.
- Append `measured` lines to RESULTS.md (one per verdict or key number, existing format).
- DEV-21 (new): CIC-IDS2017 schema and loading (header stripping and collisions, canonical class mapping with
  code points, value handling, source_file order). Amend DEV-03 with the Table 4 reconciliation and DEV-16's
  post-hoc amendment with the per-file replication status. Tags exact: [VERIFIED-DATA] only for what the script
  measured; recalled counts "confirmed" or "corrected".
- PROJECT_STATE.md (rewrite, under 200 lines, Sessions +1): Q1 (CIC-IDS2017 part) closed per D1; H-ST updated
  with the D3 arithmetic; add any new open question. Next task: planner chooses M2d (CSE-CIC-IDS2018:
  ungated public S3, 6.41 GiB; check free disk first) or the pending UNSW raw-blank addendum if it has not run
  yet (state which sessions exist in sessions/). Tick the M2c box in docs/ROADMAP.md.
- Finish the session file (What was done, Findings, Numbers, Handover, Checklist, decisions on your own).
  `make lint && make test`; commit 2 with explicit paths; tree clean; nothing under data/ staged.

FINAL REPORT (max 25 lines): D0 summary (cells equal vs not, surprises), D1 verdict per rule with the BENIGN
numbers and any other differences, D2 summary, D3 n/share and gaps, header collisions found, mappings added, test
counts, both commit hashes, tree state, machine, decisions on your own, anything unexpected.
```

---

## Pre-registered criteria D0-D3

The authoritative text is the docstring of `docs/evidence/data_cic_ids2017.py` at commit 1 (the script had not been run on the real data; it was exercised only on synthetic fixtures in `tests/unit/test_data_cic_ids2017_script.py`). It restates PART 2 of prompt 1 and adds only the operational definitions below.

- Table 4 `[PDF-CHECKED]` (re-read from the PDF text of page 9, no value taken from the prompt): Benign 45,461; DoS Hulk 4,621; PortScan 3,179; DDoS 2,561; DoS GoldenEye 206; FTP-Patator 159; SSH-Patator 118; DoS slowloris 116; DoS Slowhttptest 110; Bot 39; Web Attack-Brute Force 30; Web Attack-XSS 13; Infiltration 1; total 56,614 (sums verified). Sql Injection and Heartbleed are absent.
- D0: informational. Per file / global counts by raw `attack_type` and canonical category versus the recalled counts (equal / not equal per cell, including the file row counts and the total); per-file number of rows with NaN or +-inf.
- D1 (verdict): f = 0.02; scope {global, per-file} x rounding {half_up, half_even} via `round_count`; EXACT iff every class (Table 4's 13 plus the two absent ones at 0) matches. Pre-registered prediction: scopes differ only in Benign (per-file 45,461 / global 45,462); Table 4 Benign 45,461 -> per-file EXACT and global NOT-EXACT; 45,462 -> the reverse; else all NOT-EXACT. A per-file win rests on ONE discriminating integer: moderate, not strong, confirmation of the post-hoc NSL-KDD finding.
- D2: informational. k = 100..400 (f step 0.0001) per scope x rounding: exact-match f intervals; is (scope, 0.02) the only exact f within each scope.
- D3: informational. Rules EXACT in D1 (none: per-file half_up; rules with identical counts run once). Operational definitions added by me: *cleaning* = drop rows with NaN or +-inf in a feature, then drop exact duplicates over `feature_columns()` plus the binary `label`, first occurrence in S0 order kept, across files (metadata never in the key); rows compared by 128-bit blake2b digests of their float64 bytes (-0.0 normalised). (a) clean S0 then sample (counts by arithmetic, checked against `stratified_sample` seed 0); (b) sample S0 with `stratified_sample` (seeds 0-19) then clean. Reported: n, attack share, Benign and 2 x Benign, gaps to n in [89,051, 89,053] and to prevalence 13,417/26,716 = .50221 (Figure 19: TP 13,410 + FN 7 of 26,716). Gaps are unexplained, carried to M3 (H-ST). No balancing.
- Sidecar: data SHA-256s, script SHA-256, versions, machine, all numbers; exit 0 whatever the verdicts.

## What was done

All AI-generated (Claude Code), no human edits yet.

- `src/apt_ids/data/cic_ids2017.py` (new): `load(config, seed)` (S0 only, `raw_dir/MachineLearningCVE/`), `read_header` (strip + `.1`
  de-duplication, `HeaderInfo`), `mangle_duplicates`, `read_file` (one day file, used by the checks script), `normalise_label`,
  `LABEL_TO_CATEGORY` (15 raw labels -> canonical names). Preallocated float64 array, files read one at a time.
- `tests/unit/test_cic_ids2017.py` (16 tests), `tests/unit/test_data_cic_ids2017_script.py` (9 tests, synthetic only),
  `tests/integration/test_cic_ids2017_real.py` (1 `data` test, structure only).
- `docs/evidence/data_cic_ids2017.py` (new): D0-D3, pre-registered in commit d9a38c0, run once afterwards.
- Docs: DEV-21 (new), DEV-03 Amendment 2, DEV-16 Amendment 4, ARCHITECTURE (`cic_ids2017.py` row), EXPERIMENTS (Target 2 note),
  PAPER_NOTES (two small amendments), ROADMAP (M2c and the loader line ticked), RESULTS.md (+9 lines), PROJECT_STATE (rewritten, 159 lines).
- Sidecar `results/logs/data_cic_ids2017_b13971f0deee8c64.json` (committed in commit 2).

## Decisions made on my own (CLAUDE.md §2b rule 5)

1. **`config.raw_dir` = `data/raw/cic_ids2017`** (the provenance record's directory); the loader appends `MachineLearningCVE/`. The prompt gave
   the files' location that way; NSL-KDD/UNSW loaders read `raw_dir` directly, so this is a small difference, documented in DEV-21.
2. **dtype rule:** every feature float64 in every file (one dtype across files; only float holds NaN/inf; exact for the integers present),
   parsed with `float_precision="round_trip"`. `attack_type`, `attack_category`, `source_file` are category dtype.
3. **Canonical names:** `Benign` (Table 4's capitalisation); the web attacks `Web Attack-Brute Force`, `Web Attack-XSS` (Table 4) and
   `Web Attack-Sql Injection` (my pattern-based name for a class Table 4 lacks). Only the observed U+FFFD spelling is accepted; an en dash
   or any other variant raises `LoaderError` (none occurs in the data).
4. **D3 operational definitions** (written into the committed docstring): cleaning = drop NaN/inf rows, then dedupe on `feature_columns()` +
   binary `label` across files, first occurrence kept; (a) clean then sample (counts by arithmetic, cross-checked against `stratified_sample`
   for seed 0), (b) sample then clean over seeds 0-19; rows compared by 128-bit blake2b digests of float64 bytes (-0.0 normalised). Rules with
   identical counts (half_up / half_even) are run once. A blake2b collision over 2.8M rows has probability ~1e-26.
5. **Before commit 1** I looked at the header and the *distinct* Label strings per file (no counts) to design the mapping; the structure-only
   `data` test ran before commit 1 (row totals, column lists, category subset). No per-class count existed before the script ran.
6. **Run once with `--write-sidecar`** (the script's read-only mode was not run first; no re-run). Three small ad-hoc read-only measurements
   after the run (max finite magnitude, NaN vs inf cell counts, label whitespace) are tagged `[OBSERVED-ADHOC]` in DEV-21, not in the sidecar.
7. DEV-21 positions: the file repeats ` Fwd Header Length` at 1-based columns 35 and 56.

## Findings

- **D0: the recalled counts were all right** (46/46 cells: 15 global classes, per-file classes, file rows, total). Every attack class sits in
  one file. 2,867 rows hold NaN or +-inf, all in `Flow Bytes/s` / `Flow Packets/s` (per file: 437 / 264 / 1,297 / 135 / 207 / 122 / 371 / 34).
- **D1: per-file EXACT (both roundings), global NOT-EXACT (Benign 45,462 vs 45,461).** The pre-registered prediction held in all three
  components. One integer discriminates: moderate, not strong, confirmation of the post-hoc NSL-KDD finding (DEV-16 Amendment 4).
- **D2:** per-file matches Table 4 only at f = 0.02 on [0.0100, 0.0400]; global matches nowhere.
- **D3 (information):** cleaning drops 2,867 NaN/inf rows and 307,078 further duplicates (clean and unique 2,520,798 of 2,830,743). S1 n = 56,614,
  share .1970. (a) n = 50,416, 2 x Benign = 83,802. (b) n = 54,746-54,914, 2 x Benign = 89,418-89,626. Target n in [89,051, 89,053], prevalence
  .50221. In (b) 2 x Benign is 365-573 rows above the window; all gaps unexplained, carried to M3 (H-ST). Not a test of H-ST.
- Unexpected: the repeated `Fwd Header Length` column in the stored header (Q10); the stratified_sample "dropped cells" warning is logged on every
  call (20 seeds x several rules) and floods stderr; harmless, but a quieter mode might be wanted.
- Dead ends / traps: (1) `pd.read_csv(header=0)` would silently mangle the repeated name with `.1` anyway; the loader names columns itself so
  the rule is explicit and tested. (2) A first test fixture put 2 rows in a file it had overwritten (fixture bug, not loader). (3) ruff format
  re-wrapped the script to 768 lines; `make lint` still does not cover `docs/evidence/`.

## Numbers

All appended to RESULTS.md (9 lines). Tests: 162 unit + 5 `data`-marked (167 collected). Sidecar `data_cic_ids2017_b13971f0deee8c64.json`;
commit 1 `d9a38c0`. Machine: Sukhraj.local, macOS 15.7.1 arm64, 8 GiB RAM, Python 3.14.0, pandas 3.0.6, numpy 2.5.3; run 40 s, peak RSS 1.5 GB.

## Deviations opened or changed

DEV-21 (new: CIC-IDS2017 schema and loading). DEV-03 Amendment 2 (Table 4 reconciled). DEV-16 Amendment 4 (per-file replication status).

---

## Handover

**State after:** `cic_ids2017.load()` works on the real files; recalled counts are `[VERIFIED-DATA]`; Table 4 is reproduced exactly at S1 by per-file
f = 0.02; Q1 is closed; the NSL-KDD per-file rule is supported by a pre-registered replication; the CIC-IDS2017 post-sampling size is still unexplained.

**Next task:** planner chooses M2d (CSE-CIC-IDS2018 chunked loader and the Table 3 exact-count test, f = 0.002, both scopes and both roundings
pre-registered; check free disk, ada-side run or freed Mac disk) or the pending UNSW raw-blank addendum (Q9) as its own pre-registered session.

**New blockers:** none.

**Questions opened / closed:** Q1 closed (CIC-IDS2017 part); Q10 opened (duplicated `Fwd Header Length`); Q4 keeps H-ST with the D3 arithmetic.

## Checklist

- [x] Start-of-session tree and .git lock check recorded; no out-of-band changes, or they are recorded and explained
- [x] `PROJECT_STATE.md` rewritten (not appended) and still under 200 lines (159)
- [x] `RESULTS.md` appended, one line per run (9 lines)
- [x] `docs/ROADMAP.md` boxes ticked (M2c and the loader line)
- [x] `docs/DEVIATIONS.md` updated (DEV-21, DEV-03 Am. 2, DEV-16 Am. 4)
- [x] Committed, message explains *why* (commit 2 hash in the final report)
