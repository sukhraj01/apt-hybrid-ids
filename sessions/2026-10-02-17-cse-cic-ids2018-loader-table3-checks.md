# Session 2026-10-02-17 — M2d (part 2): CSE-CIC-IDS2018 chunked streaming loader and pre-registered Table 3 / sampling-rule checks

**Milestone:** M2d · **Files read at start:** CLAUDE.md, PROJECT_STATE.md, session 16 file (15 and 13 by their headers and the handover blocks), `docs/ARCHITECTURE.md` (data layer), `docs/DEVIATIONS.md` (DEV-03, DEV-16 incl. amendments, DEV-18 incl. Amendment 2, DEV-21), `docs/PAPER_NOTES.md` / `docs/EXPERIMENTS.md` (CSE-CIC-IDS2018 rows), `docs/evidence/provenance/cse_cic_ids2018.json`, `docs/evidence/cse_cic_ids2018_integrity.py` sidecar (Mac), `data/{contract,sampling,cic_ids2017}.py`, `util/{config,serialization,logging,seeding}.py`, `tests/unit/{test_sampling,test_cic_ids2017,test_data_cic_ids2017_script}.py`, `tests/integration/test_cic_ids2017_real.py`, `docs/evidence/data_cic_ids2017.py` (template, read only), the paper PDF pages 7, 8, 11 (Tables 2, 3 and Fig 7, rendered and read by me) · **Duration:** one session

---

## Start-of-session record (CLAUDE.md §4 step 4, §2b rule 4)

- `git --no-optional-locks status --short`: empty (clean). HEAD 97b60d3 (previous commit). `ls -la .git | grep -i lock`: nothing. `pgrep -l git`: nothing.
- Pre-flight: `cse_cic_ids2018_integrity.py`, `cic_ids2017_integrity.py`, `unsw_nb15_integrity.py`, `nsl_kdd_integrity.py` each run read-only: exit 0; `docs/evidence/paper_arithmetic.py`: ALL 82 CHECKS PASSED. Tree still clean afterwards.
- Q6 contract present (`LoadedDataset.metadata_columns`, `feature_columns()`, `raw_label_column`, `stratified_sample(within=, rounding=)`, `round_count`).
- Machine: Sukhraj.local, macOS 15.7.1 arm64, 8 GiB RAM (`hw.memsize` 8,589,934,592), Python 3.14.0, pandas 3.0.6, numpy 2.5.3; free disk 7.7 GiB. Data present on the Mac.
- Out of place, recorded per §2b rule 4: the session prompt says "PROJECT_STATE.md (incl. Q10 closure and Q11)", but PROJECT_STATE.md lists **Q10 as still open** (no session closed it; session 15 opened it). Treated as open; not fixed here (no brief says to). Also: sessions 00-16 exist and the pending "UNSW raw-blank addendum" (Q9) has not run (no such session file).

## Brief *(written before any work)*

**Task:** Write the CSE-CIC-IDS2018 chunked streaming loader (with the shared selection rule and a streaming sampler) and run the pre-registered Table 3 / sampling-rule checks D0-D3.

**Exit condition:** (1) `src/apt_ids/data/cic_ids2018.py` (`iter_source_chunks`, guarded `load`), `sampling.py` (`select_cell_positions`, `sample_per_file_streaming`, aggregated drop message), `DatasetConfig.max_memory_gib`, unit tests (incl. row-for-row streaming equivalence) and one data-marked structure test; `make lint && make test` pass. (2) Commit 1 holds code, tests, docs and the UNRUN `docs/evidence/data_cse_cic_ids2018.py` with D0-D3 criteria in its docstring and in this file; message says "pre-registered, not yet run"; no real per-class count anywhere in it. (3) The script runs once with `--write-sidecar`; D1 verdict, per-rule status, runtime and sidecar path shown; `RESULTS.md` lines appended; DEV-22 written, DEV-18 and DEV-16 amended; PROJECT_STATE rewritten (< 200 lines, Sessions 17); ROADMAP M2d ticked; commit 2 with explicit paths, tree clean, nothing under `data/` staged.

**Out of scope:** SMOTETomek or any balancing (M3), dedupe-before-sample (infeasible at this size), any extra rule variant or widened range, the UNSW raw-blank addendum, Q10 closure, copying data anywhere, `preprocess/`.

**Prior context needed:** DEV-03 Am. 2 / DEV-16 Am. 3-4 (per-file rule on NSL-KDD and CIC-IDS2017), DEV-18 Am. 2 (contract), DEV-21 (CIC-IDS2017 loader as template), session 16 facts (headers, 59 repeated header lines, CRLF files).

---

## Prompts *(verbatim, in order, no summarizing)*

```
1.
SESSION (next free NN in sessions/; count in PROJECT_STATE +1) — M2d: CSE-CIC-IDS2018 chunked streaming loader and pre-registered Table 3 / sampling-rule checks

AUTHORITY: CLAUDE.md §2 and §2b apply (rule 5 decision rights). The design decisions and criteria below are
fixed by the planner. A negative result is a finished, successful session: do NOT add variants, widen ranges or
retune to rescue a hypothesis. Follow-ups become open questions, not extra runs.
RESOURCES: about 16.2M rows; the Mac has 8 GiB of RAM and the largest file is 4.05 GB (about 7.9M rows). Nothing
may hold a whole file or the whole dataset in memory: chunked streaming only. The data is on the Mac
(data/raw/cse_cic_ids2018/) and on ada. Default to the Mac; if a full pass is impractically slow there or the
machine is under memory pressure, run on ada instead (sync code, never data or git state; venv there; record the
choice). Record machine, Python and pandas versions and peak RSS in the sidecar.

START: read CLAUDE.md, PROJECT_STATE.md (incl. Q10 closure and Q11), the newest three session files, docs/ARCHITECTURE.md
(data layer), docs/DEVIATIONS.md (DEV-03, DEV-16 incl. the per-file amendment, DEV-18..DEV-21), docs/PAPER_NOTES.md and
docs/EXPERIMENTS.md (CSE-CIC-IDS2018 rows, Tables 2 and 3, Fig 7 values, F4 targets), the provenance JSON, integrity
script and sidecar of the CSE-CIC-IDS2018 acquisition (file names, headers, repeated-header counts, line-ending facts),
the NSL-KDD / UNSW / CIC-IDS2017 loaders and tests, and data_cic_ids2017.py as the template for the checks script
(read only). Pre-flight: no git process, no locks, clean tree, the previous commit is HEAD (97b60d3 or later), all
integrity scripts exit 0 read-only, the Q6 contract is present. Create the session file, write the Brief first, log THIS
prompt verbatim. Re-read Tables 2 and 3 and Fig 7 from the PDF yourself ([PDF-CHECKED]); take no table value from
this prompt.

PART 1 — PLANNER DECISIONS (record in DEV-22; the sampling items also in a DEV-18 amendment)
1. Chunked streaming contract. The module exposes iter_source_chunks(config, chunk_rows) yielding
   (source_file, frame chunk) in a fixed chronological file order (document it; use the on-disk file stems, including
   the bucket's own spelling of the Tuesday file), rows in file order within each file, repeated header lines removed
   and counted. load(config, seed) = concatenation of all chunks, GUARDED: if the estimated in-memory size exceeds
   config.max_memory_gib (new field, default 6.0) it raises LoaderError with the estimate and a pointer to the
   streaming sampler. It must never run out of memory silently.
2. Shared selection rule. A helper select_cell_positions(seed, group, cls, n_cell, k) returns the sorted positions
   (within the cell, in original row order) of k rows chosen without replacement, using a numpy Generator seeded from a
   stable SHA-256 of a canonical byte string of (seed, group, cls) (never Python's hash()). BOTH
   stratified_sample(within=...) and the streaming sampler use it. This changes which rows the existing within= path
   picks, never its counts. State that, and keep the Q6 Table 5 regression green.
3. Streaming sampler. sampling.py gains sample_per_file_streaming(chunk_source, by, frac, seed, rounding). Pass 1
   counts rows per (file, class) reading only the label column in chunks, with the same artifact-row removal; k per cell
   comes from the Q6 rounding and zero-drop rules; pass 2 streams the full chunks, keeps a running per-cell counter and
   retains the rows whose cell position is in the selected set; the result is the sampled frame in file order plus a
   per-cell report. Memory is bounded by the chunk size plus the sample. It must return IDENTICAL rows to
   stratified_sample(within="source_file") on the same data; property-test the equivalence row-for-row on synthetic data
   with tiny chunk sizes, including cells that span chunk boundaries and chunk sizes that do not divide the file.
4. Dropped-cell reporting: replace the per-cell stderr warning that floods every call by ONE aggregated message per
   call (logging at INFO) with the number of dropped cells and the first few; adjust tests.
5. Columns. S0 columns = the columns present in every file (match by stripped name). The four extra identifier columns
   that the acquisition found in one file (flow id, source IP, source port, destination IP) are not loaded; DEV-22
   records names and file. Timestamp stays a string and goes into metadata_columns with source_file. Other names:
   strip whitespace only. If files disagree on spelling or order of common columns, match by name, document the
   mapping, keep the first file's order.
6. Rows. Lines equal to the header line inside a data stream (59 found by the acquisition) are file artifacts: drop,
   count per file, report, record in DEV-22. No other cleaning: keep NaN and +-inf, no value-changing downcasts (state
   your dtype rule). Mixed CRLF/LF line endings (one file) must parse identically to LF.
7. Labels: attack_type = raw Label string stripped; attack_category = canonical class in Table 3's naming through a
   documented mapping (a raw label not in the mapping raises LoaderError); label = binary (0 = Benign, 1 = other);
   raw_label_column="attack_type", label_column="label", category_column="attack_category".
8. Tests (synthetic fixtures, small): chronological order, header disagreements (extra columns dropped and recorded,
   reordered columns matched by name), repeated header artifacts dropped and counted, mixed CRLF/LF, Timestamp as
   metadata string, NaN/Infinity kept, unknown label raises, memory guard raises with the estimate, streaming vs
   in-memory row-for-row equivalence, counts as expected, sample_frac ignored by load(), feature_columns excludes
   metadata. Data-marked structure test (explicit skip reason if files are absent) reads headers and a bounded number
   of rows only, or uses the counts recorded in the acquisition sidecar; it must not print or assert per-class counts.
   `make lint && make test` pass.

PART 2 — PRE-REGISTRATION (commit 1: code, tests, docs/evidence/data_cse_cic_ids2018.py UNRUN; message says
"pre-registered, not yet run"; no real per-class count may appear in the commit). The script follows CLAUDE.md §7
(read-only by default; --write-sidecar writes results/logs/data_cse_cic_ids2018_<first 16 hex of sha256(manifest hash +
script sha256)>.json). Criteria go into its docstring AND the session file.
Notation: T_c = Table 3 counts; N_{f,c} = count of canonical class c in file f; N_c = global count.
- D0 (informational, runs first): per-file and global counts by raw attack_type and canonical category from a
  streaming pass over the label column only; the repeated-header artifact counts; compare with Table 2's per-class
  counts (equal / not equal per cell) and with any other per-class totals recorded in the docs. Also report data rows
  versus the paper's two stated totals (16,233,002 from the Table 2 sum, 16,228,322 as stated in the text; the
  acquisition found 16,232,943 data rows plus 59 header lines) and, informationally, which class absorbs the 59
  artifact lines if Table 2 per-class counts reconcile only when they are added.
- D1 (verdict). f = 0.002. Four rules: scope {global, per-file} x rounding {half_up, half_even}, per canonical
  category, counts by arithmetic on the cell counts (zero-rounding classes dropped; a class missing from Table 3 counts
  as 0). EXACT iff every Table 3 class equals the rule's count. Ties ARE possible (0.002 x n is k+0.5 when n equals
  250 mod 500), so the roundings may differ: report all four. The 59 artifact lines form a pseudo-class that rounds to
  0 under every rule (1, 25, 33 and 59 all give 0), so the artifact treatment cannot change D1; state this in the output.
  Pre-registered expectation (no winner predicted): F3a says global rounding on the true per-class totals
  reproduces Table 3 exactly, and the per-file rule reproduced Table 5 and Table 4 exactly on NSL-KDD and
  CIC-IDS2017. These coincide only if each class lives in one file or the differences cancel. Report which rules are
  EXACT: global only / per-file only / both (the data cannot discriminate; say so) / neither (record the closest
  misses with per-class differences, as information only).
- D2 (informational, no verdict): scan f in [0.0010, 0.0040] step 0.00001 for each scope x rounding; list the f intervals
  with an exact match and say whether (scope, 0.002) is the only exact point inside each scope.
- D3 (informational, no verdict): the paper's order is sample, then clean. With the rule(s) EXACT in D1 (if none,
  per-file half_up), for seeds 0-19: sample with the streaming sampler, drop rows with NaN or +-inf, remove exact
  duplicates over feature_columns() plus label (first occurrence kept), and report cleaned n, benign and attack counts,
  attack share and 2 x benign. Compare with Fig 7 (about 26.4k benign and 4.6k attack after cleaning, from the docs) and
  with the F4 window for this dataset (n in [51,941, 51,943], prevalence .498; exact fractions from docs). State the
  gaps as unexplained, carried to M3 (hypothesis H-ST). Do NOT run SMOTETomek or any balancing, and do NOT run
  dedupe-before-sample (infeasible at this size; say that).
Outputs: the D1 verdict, the informational tables, a sidecar with data file SHA-256s, script SHA-256, versions, machine,
peak RSS and all numbers; exit 0 whatever the verdicts, 1 only if the script itself fails.

PART 3 — RUN AND RECORD (commit 2)
- Run with --write-sidecar. Show the D1 verdict, per-rule status, runtime and the sidecar path.
- Append `measured` lines to RESULTS.md (existing format).
- DEV-22 (new): CSE-CIC-IDS2018 schema and loading (common-column rule and the dropped columns, header artifacts,
  Timestamp as metadata, mapping with sources, chunked streaming contract). Amend DEV-16's per-file replication status
  and the Table 3 entry (F3a). Tags: [VERIFIED-DATA] only for what the script measured.
- PROJECT_STATE.md (rewrite, under 200 lines, Sessions +1): Table 3 status per D1; H-ST arithmetic for all three
  datasets in a few lines; Q11 status; pending sessions (the UNSW raw-blank addendum if it has not run: check sessions/);
  next task: planner chooses between that addendum and M3 (preprocess + balance, including the H-ST test with the real
  SMOTETomek, Q2). Tick M2d in docs/ROADMAP.md only if the loader and checks are done.
- Finish the session file; `make lint && make test`; commit 2 with explicit paths; tree clean; nothing under data/ staged.

FINAL REPORT (max 25 lines): D0 summary (including the Table 2 reconciliation), D1 per-rule status (EXACT/NOT-EXACT
with differences), D2 summary, D3 cleaned n/benign/attack/share ranges versus Fig 7 and F4, header irregularities
handled, mappings added, test counts, both commit hashes, tree state, machine, runtime and peak RSS, decisions on your
own, anything unexpected.
```

---

## Pre-registered criteria (fixed before the real run; the full text is the docstring of `docs/evidence/data_cse_cic_ids2018.py`, committed unrun in commit 1)

Notation: T_c = Table 3 counts `[PDF-CHECKED]` (re-read from the PDF page 8 in this session: 13 classes, sum 32,464; Brute Force-XSS and SQL Injection absent); N_{f,c} = count of canonical class c in file f; N_c = global count. Table 2 `[PDF-CHECKED]` (page 7): per-file record counts and class cells (each file's cells add up to its record count; the records add up to 16,233,002; checked by the script). Fig 7 `[PDF-CHECKED]` (page 11): the figure prints no values; bar heights read as about 26.4k Benign and about 4.6k attack (the docs' reading).

- **D0 (informational, first).** One label-only streaming pass: per file and global counts by raw attack_type and canonical category, header lines per file; per-cell equal / not equal against Table 2; per-file data rows and data rows + header lines against Table 2's record counts; data rows and data rows + header lines against 16,233,002 (Table 2 sum) and 16,228,322 (text); global class counts against the sum of Table 2's cells and the docs' totals (Brute Force-XSS 230, SQL Injection 87, all classes 16,232,943); for each file with header lines, Table 2's own "Label" cell against the measured header lines, and which classes' Table 2 counts exceed the measured ones by exactly that number.
- **D1 (verdict).** f = 0.002; scope {global, per-file} x rounding {half_up, half_even}, per canonical category, counts by arithmetic on the cell counts (Q6 rounding, zero-rounding classes dropped, a class missing from Table 3 = 0). EXACT iff every Table 3 class equals the rule's count. All four rules reported with per-class differences; the cells on an exact .5 tie listed (n = 250 mod 500); the header-line pseudo-class (1, 25, 33, 59) shown to round to 0 under every rule. Outcome by scopes with an EXACT rule: global only / per-file only / both (the data cannot discriminate the scopes) / neither (closest misses recorded as information). Pre-registered expectation, no winner predicted: as written in the prompt (F3a; per-file reproduced Table 5 and Table 4; coincide only if each class lives in one file or the differences cancel). D1-ref (information): the same rules on Table 2's own printed cells.
- **D2 (informational).** f = k/100000, k = 100..400, each scope x rounding: f intervals with an exact match; is (scope, 0.002) the only exact point inside each scope.
- **D3 (informational).** Rule(s) EXACT in D1 (none: per-file half_up; identical counts run once). Seeds 0-19, one read of the data via `sample_streaming_seeds`: sample, drop NaN/+-inf rows, drop exact duplicates over feature_columns() + label (first kept; Timestamp and source_file never in the key), report cleaned n, Benign, attack, share, 2 x Benign, per seed and as ranges, against Fig 7 (about 26,400 / 4,600) and F4 (n in [51,941, 51,943], prevalence 7,759 / 15,583 = 0.49791 from the Figure 16 matrix: TP 7,631 + FN 128 of 15,583). Gaps are UNEXPLAINED, carried to M3 (H-ST). No SMOTETomek, no balancing, no dedupe-before-sample (infeasible at this size).

## Facts established before the run (no per-class count of the real data among them)

- The 15 raw label strings (distinct strings only, no counts: `tr -d '\r' | awk -F, '{print $NF}' | sort -u` per file, merged) are exactly: Benign, Bot, Brute Force -Web, Brute Force -XSS, DDOS attack-HOIC, DDOS attack-LOIC-UDP, DDoS attacks-LOIC-HTTP, DoS attacks-GoldenEye, DoS attacks-Hulk, DoS attacks-SlowHTTPTest, DoS attacks-Slowloris, FTP-BruteForce, Infilteration, SQL Injection, SSH-Bruteforce, plus the artifact string `Label`. The mapping of DEV-22 was fixed from these and Tables 2/3 before any count was computed.
- Paper arithmetic only (not data): applying the four rules to Table 2's own printed cells (D1-ref) reproduces Table 3 under all four, with no cell on a tie (`d1_ref()`; this is F3a restated, and the script prints it).
- Timing probe on the real data (shapes and seconds only): a full-column parse of 200,000 rows takes about 1.7 s, a label-only parse about 0.3 s; so a full pass is about 2.5 min and a label pass about 30 s on the Mac. The loader's size estimate for the default guard is far above 6 GiB (the guard refuses, tested on the real files by the `data` test).
- `make lint` does not cover `docs/evidence/`; the script was checked with `ruff check --select F,B,I,UP` (clean; long docstring lines and `print` are as in the earlier evidence scripts).

## Design decisions made during the session (rule 5, "Decisions on my own")

- `sample_streaming_seeds` (several seeds in one read) and `sample_global_streaming` were added beside the required `sample_per_file_streaming`: D3 needs 20 seeds over a 6.9 GB source, and D3 must also work if only the global scope is EXACT. One implementation (`_stream_sample`) serves all three; equivalence with `stratified_sample` is property-tested for each.
- `iter_source_chunks` takes `columns=` and `stats=` keyword arguments beyond the required `(config, chunk_rows)`: the samplers' pass 1 must read the label column only, and header-line counts must be reported.
- Header lines are detected as byte-equal lines (header line with LF, CRLF or no terminator) before parsing, in a Python loop that also checks each record's comma count; the parse then uses pandas' C reader on the joined bytes. Cost: about 10 s of extra Python per full pass.
- The default guard compares an estimate of the concatenation PEAK (rows x 715 B x 2), not of the final frame, because chunks and result coexist while concatenating.
- Mapping names follow Table 3 (decision 7); where Table 3 and the files differ, the mapping table in DEV-22 says which.
- The data-marked tests copy the first 1,000 data lines of each real file into a temporary directory instead of loading whole files, and read the label column of the three small files that hold header lines; row and artifact counts come from the acquisition sidecar.

---

## Run (commit 2)

`.venv/bin/python docs/evidence/data_cse_cic_ids2018.py --write-sidecar`, Mac (Sukhraj.local, macOS 15.7.1 arm64, 8 GiB, Python 3.14.0, pandas 3.0.6, numpy 2.5.3): exit 0, 217 s (SHA-256 check 4 s, label pass 30 s, D3 sampling + cleaning 183 s), peak RSS 1.16 GiB. Sidecar `results/logs/data_cse_cic_ids2018_7e468b110b270cf6.json`. Data hashes equal the provenance record. Ada was not needed.

## Findings

- **D0:** 31/31 cells (28 class cells, 3 Label cells) equal Table 2; 15/15 global class totals equal the sums of Table 2's cells and the docs' XSS 230 / SQL 87. Data rows 16,232,943, header lines 59 (1 / 33 / 25), records 16,233,002 = Table 2 sum; per file, rows + header lines = Table 2's record count in all ten. The text's 16,228,322 is 4,621 below the data rows. No class absorbs the header lines (Table 2's class cells exclude them; its Label cells equal them).
- **D1 (verdict):** all four rules EXACT (13/13, total 32,464); outcome "both": the data cannot discriminate global from per-file. Scopes and roundings coincide; no tie cell; the header-line pseudo-class rounds to 0. D1-ref (paper arithmetic on Table 2's cells) gave the same, as noted before the run. D2: f = 0.002 is the only exact grid point in each scope x rounding.
- **D3:** S1 n = 32,464 (share .1693) for every seed and rule; cleaned n 30,612-30,698, Benign 26,094-26,193, attack 4,485-4,534, share .1464-.1477; NaN/inf rows 176-217, duplicates 1,565-1,650. Fig 7 reading (about 26.4k / 4.6k): mean gap -251 / -92 (within the reading's uncertainty, which is a few hundred). F4: 2 x Benign 245-445 above the window, share .35 below the prevalence. Unexplained; carried to M3 (H-ST).
- **Q11 answered** (above). **Dead ends / surprises:** none in the run. During testing: a data test's first draft assumed 1,000 rows per file, but `Thursday-01-03` has a header line within its first 1,000 lines, so the test derives expected rows independently from the copied bytes.
- Not run, by design: SMOTETomek, any balancing, dedupe-before-sample (infeasible at 16.2M rows), any extra rule.

## Numbers

Seven `measured` lines appended to `RESULTS.md` (sidecar id `data_cse_cic_ids2018_7e468b110b270cf6`).

## Deviations opened or changed

DEV-22 (new, design in commit 1, measured part in commit 2); DEV-18 Amendment 3 (selection rule, streaming sampler, aggregated drop message); DEV-16 Amendment 5 (CSE cannot discriminate the scopes); `docs/PAPER_NOTES.md` F3a marked confirmed; golden config hash migration 2.

---

## Handover

**State after:** All four datasets have loaders and pre-registered S1 checks. CSE-CIC-IDS2018 is streamed (guarded `load`, `iter_source_chunks`, streaming samplers equal to `stratified_sample` row for row); Table 3 is reproduced exactly at S1 (both scopes, both roundings); post-cleaning and balanced sizes remain unexplained for all three datasets with a target (H-ST).

**Next task:** The planner chooses between (a) the UNSW raw-blank addendum (Q9), as its own pre-registered session, and (b) M3, `preprocess/` + `balance/` with the pre-registered H-ST test using the real SMOTETomek (Q2, Q4); (b) needs the planner's answers to Q7, Q8 and Q10 first.

**New blockers:** none.

**Questions opened / closed:** Q11 closed. Q10 remains open (the session prompt said it was closed; PROJECT_STATE and the session files say otherwise; nothing closed it).

## Checklist

- [x] Start-of-session tree and .git lock check recorded; Q10 discrepancy recorded
- [x] `PROJECT_STATE.md` rewritten (edited in place to current truth), under 200 lines
- [x] `RESULTS.md` appended, one line per measurement (7)
- [x] `docs/ROADMAP.md` M2d ticked
- [x] `docs/DEVIATIONS.md` DEV-22, DEV-18 Am. 3, DEV-16 Am. 5
- [x] Committed, message explains why (commit 1 5834ea8, commit 2 below)

## Decisions on my own

See "Design decisions made during the session" above, plus: ran on the Mac (a full pass takes minutes, RSS 1.2 GiB); `make lint` does not cover `docs/evidence/`, so the script was checked with a narrower ruff selection.
