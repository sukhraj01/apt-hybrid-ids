# Session 2026-10-01-13 — M2b: UNSW-NB15 loader and pre-registered Table 6 / H-nobalance checks

**Milestone:** M2b · **Files read at start:** CLAUDE.md, PROJECT_STATE.md, session 12 file, template, `data/contract.py`, `data/nsl_kdd.py`, `data/sampling.py`, `tests/unit/test_nsl_kdd.py`, `tests/integration/test_nsl_kdd_real.py`, `docs/evidence/unsw_nb15_integrity.py` (head), provenance JSON (head), DEV-16, `NUSW-NB15_features.csv`, ReadMe.pdf · **Duration:** _

---

## Start-of-session record (CLAUDE.md §4 step 4, §2b rule 4)

- `git status`: clean (empty `--short` output). HEAD 6e166d0. `ls -la .git | grep -i lock`: nothing. `pgrep -l git`: nothing.
- Pre-flight: `nsl_kdd_integrity.py` (no flags) exit 0; `unsw_nb15_integrity.py --host mac` exit 0; tree clean after both.
- Q6 contract present: `LoadedDataset.metadata_columns`, `feature_columns()`, `raw_label_column`, `stratified_sample(within=, rounding=)`.
- Mac free disk at start: 4.4 GiB (the prompt said ~6.4; `df -h /`). Copying the four raw CSVs (586 MB) leaves
  about 3.8 GiB >= 3 GiB, so the raw set is copied to the Mac (decision, below) and SHA-256 checked against the provenance JSON.
- Mac -> ada link is slow (about 170 KB/s measured for scp), so the copy runs in the background while the loader is written.

## Brief *(written before any work)*

**Task:** Write the UNSW-NB15 loader (partition and raw sources) and run the pre-registered Table 6 (D0-D2) checks.

**Exit condition:** (1) `src/apt_ids/data/unsw_nb15.py` + unit tests + structure-only data tests, `make lint && make test` pass;
(2) commit 1 holds code, tests and the UNRUN `docs/evidence/data_unsw_nb15.py` with criteria D0-D2 in its docstring and no real per-class
count anywhere; (3) the script is run with `--write-sidecar`, verdicts shown, RESULTS.md lines appended, DEV-19 and the Table 6 / H-nobalance
amendment written, PROJECT_STATE rewritten (< 200 lines), ROADMAP ticked, commit 2.

**Out of scope:** CIC-IDS2017/2018 loaders, any balancing/preprocessing, the Q7 decision on identifier columns, choosing the source (partition vs
raw) for `paper_mode`, any extra hypothesis variant (a negative result is a finished result).

**Prior context needed:** DEV-16, DEV-18 (+ Amendment 2), the NSL-KDD loader as template, PROJECT_STATE Next task.

---

## Prompts *(verbatim, in order, no summarizing)*

```
1.
SESSION (next free NN in sessions/; count in PROJECT_STATE +1) — M2b: UNSW-NB15 loader (partition and raw sources) and pre-registered Table 6 / H-nobalance checks

AUTHORITY: CLAUDE.md §2 and §2b apply, including rule 5 (decision rights). Solve tactical problems
yourself and keep going. The design decisions and criteria below are fixed by the planner. A negative
result is a finished, successful session: do NOT add variants, widen ranges or retune to rescue a
hypothesis. Follow-up ideas become open questions, not extra runs.

START: read CLAUDE.md, PROJECT_STATE.md, the newest three session files, docs/ARCHITECTURE.md (data
layer as amended by the Q6 session), docs/DEVIATIONS.md (DEV-16, DEV-18 and its amendments),
docs/PAPER_NOTES.md and docs/EXPERIMENTS.md (UNSW rows, F4 target values), docs/evidence/provenance/
unsw_nb15.json, docs/evidence/unsw_nb15_integrity.py, src/apt_ids/data/*, the NSL-KDD loader and tests as
the template, and the ReadMe/description PDFs in data/raw/unsw_nb15/. Pre-flight: no git process, no
locks, clean tree, HEAD is 6e166d0 or later; the NSL-KDD integrity script (no flags) and the UNSW
integrity script (no flags other than the host selector it needs, e.g. --host mac; read its docstring)
exit 0 and leave the tree clean; the Q6 contract is present (metadata_columns, feature_columns,
raw_label_column, stratified_sample within/rounding). If the Q6 contract is missing, that is a hard
precondition failure: stop and report. Create the session file, write the Brief first, log THIS prompt
verbatim. Re-read Table 6 from the PDF yourself ([PDF-CHECKED]).

DATA LOCATION: the four raw CSVs (586 MB) are on ada only (/home2/sukhraj.singh/apt-ids-data/unsw_nb15/);
the Mac has about 6.4 GiB free. Your call: copy them to the Mac if at least 3 GiB stays free (verify
SHA-256 against the provenance JSON after the copy), or run the raw-set parts on ada (sync code but never
data or git state, create a venv there, record the choice). Be memory-aware either way (dtype-aware,
chunked or hash-based dedupe, never load 2.5M x 49 object columns naively). Record the machine, Python and
pandas versions in the sidecar.

PART 1 — LOADER DESIGN (fixed; src/apt_ids/data/unsw_nb15.py, follow the NSL-KDD loader's shape)
- load(config, seed) with config.source in {"partition", "raw"}, REQUIRED (no default; a missing or
  unknown value raises LoaderError). Returns S0 only. Uses the Q6 contract (LoadedDataset,
  metadata_columns, source_file).
- Follow the Q6 conventions exactly as implemented for NSL-KDD: set raw_label_column="attack_type" on
  LoadedDataset so feature_columns() excludes the raw label; load() is S0-only and ignores
  config.sample_frac (document it in the docstring and test it, as the NSL-KDD loader does).
- Output columns (both sources): the file's feature columns under canonical lower_snake names;
  `attack_type` = the raw attack_cat string exactly as in the file (blank/NaN for normal kept as an empty
  string); `attack_category` = normalised category in {Normal, Generic, Exploits, Fuzzers, DoS,
  Reconnaissance, Analysis, Backdoor, Shellcode, Worms}; `label` binary int (0/1) from the file's own
  label column; `source_file`. label_column="label", category_column="attack_category".
- partition: UNSW_NB15_training-set.csv then UNSW_NB15_testing-set.csv concatenated; encoding utf-8-sig
  (BOM), header present, CRLF, 45 fields; source_file values are the file stems; keep the `id` column;
  metadata_columns = ("source_file", "id").
- raw: UNSW-NB15_1..4.csv in order; no header, 49 fields; column names from NUSW-NB15_features.csv (read
  as cp1252) mapped to canonical lower_snake names; record the mapping and any discrepancy (e.g. case
  differences between the two sources) in DEV-19. Boundary rule: drop the first data line of file k+1 when it
  is byte-identical to the last data line of file k; return/log the number dropped; source_file values are
  the file stems; metadata_columns = ("source_file",). Identifier columns (srcip, sport, dstip, dsport, stime,
  ltime) stay ordinary columns in S0: they could be shortcut features. Record that as open question Q7
  for the planner (decision before preprocess). Do not decide it here.
- `source_file` is a category column and is in metadata_columns for both sources, so feature_columns()
  never returns it. Unit test per source: "source_file" (and "id" for partition) are absent from
  feature_columns().
- Category normalisation: strip whitespace; blank attack_cat maps to Normal only where label == 0
  (a violation raises LoaderError); known spelling variants (e.g. "Backdoors" -> "Backdoor") only if you
  can cite them from the data and the ReadMe/description; any other unseen category raises LoaderError.
  DEV-19 lists every mapping with its source.
- Tests (synthetic fixtures only): BOM and CRLF handling, header vs headerless, cp1252 features file,
  boundary rule (identical line dropped, similar-but-not-identical line kept, count reported), column-name
  mapping, normalisation (variants, blank-with-label-0 ok, blank-with-label-1 raises, unknown raises),
  label not in {0,1} raises, metadata_columns and feature_columns, natural_positive_rate, sample_frac
  ignored. One data-marked test per source (skips with an explicit reason if files absent) asserts
  STRUCTURE ONLY: columns, category set subset of the ten names, per-source_file row counts (partition
  175,341 and 82,332; raw total 2,540,044 after exactly 3 boundary rows dropped). It must not print or
  assert per-class counts.
- `make lint && make test` pass.

PART 2 — PRE-REGISTRATION (commit 1: code, tests and docs/evidence/data_unsw_nb15.py, UNRUN; message says
"pre-registered, not yet run"; no real per-class count may exist in the commit)
Write the criteria below into the script docstring AND the session file. The script follows the CLAUDE.md §7
convention (read-only by default, --write-sidecar writes
results/logs/data_unsw_nb15_<first 16 hex of sha256(manifest hash + script sha256)>.json).

Notation: T_c = Table 6 counts for CAT7 = {Generic 39,496; Normal 19,488; Exploits 16,187; DoS 1,791;
Fuzzers 1,731; Reconnaissance 1,703; Analysis 564}, total 80,960 (verify against the PDF). Backdoor,
Shellcode and Worms are absent from Table 6. Candidate sets: C1 = training-set only; C2 = testing-set
only; C3 = training then testing concatenated (257,673 rows; per-file scope); C4 = four raw files
concatenated with boundary repeats removed (2,540,044 rows; per-file scope over the four files).
Dedupe keys: K1 = feature_columns(); K2 = K1 plus label; for C4 only also K3 = K1 minus the identifier
columns {srcip, sport, dstip, dsport, stime, ltime}; K4 = K3 plus label. All pipelines first drop rows
with NaN or +-inf in numeric columns (count reported).

- D0 (informational, runs first): per attack_category and per raw attack_type counts for every source
  file and every candidate set; label/category consistency counts; comparison to these [RECALLED] counts,
  which sum correctly in my arithmetic (training 175,341: Normal 56,000, Generic 40,000, Exploits 33,393,
  Fuzzers 18,184, DoS 12,264, Reconnaissance 10,491, Analysis 2,000, Backdoor 1,746, Shellcode 1,133, Worms
  130; testing 82,332: Normal 37,000, Generic 18,871, Exploits 11,132, Fuzzers 6,062, DoS 4,089,
  Reconnaissance 3,496, Analysis 677, Backdoor 583, Shellcode 378, Worms 44; raw 2,540,044: Normal
  2,218,761, Generic 215,481, Exploits 44,525, Fuzzers 24,246, DoS 16,353, Reconnaissance 13,987, Analysis
  2,677, Backdoor 2,329, Shellcode 1,511, Worms 174). Report equal / not equal per cell. Verify these sums
  in the script itself.
- D1 (verdict: does any rule in a fixed family reproduce Table 6 exactly?). A pipeline hits when all 7
  CAT7 counts equal T_c. Family, for each candidate set C1-C4:
    A0 = keep CAT7 only;
    A1(K) = dedupe(K), then keep CAT7; A2(K) = keep CAT7, then dedupe(K), for every key K defined for
      that set (first occurrence kept; document it);
    B = uniform fraction f applied per category, on top of A0, A1(K) and A2(K), with
      f in [0.0100, 0.9900] step 0.0001, rounding in {half_up, half_even}, scope in {global, per-file}
      (use the Q6 stratified_sample rule; counts are deterministic, so compute them by arithmetic on the
      per-cell counts instead of sampling rows).
  Sample-then-dedupe is NOT tested. Verdict: EXACT-FOUND (list every hit: candidate, pipeline, key, f,
  rounding, scope) or NOT-FOUND. Also report, as information only, the closest miss per candidate and
  family (smallest max |diff| and its sum |diff|). Pre-registered interpretation: a 7-of-7 exact match is
  accepted as evidence (chance is negligible); a closest miss is NOT evidence and only seeds a later,
  separately pre-registered session.
- D2 (H-nobalance for UNSW-NB15, Q4): target n in [42,601, 42,603] (the balanced-n range recorded in
  DEV-16/F4 for UNSW) and attack share within +-0.01 of the documented UNSW test prevalence (take the
  exact fraction from docs if recorded, otherwise 0.555). Pipelines: for each candidate set, A0, A1(K) and
  A2(K) for every defined K; and, if D1 found an exact pipeline Pi*, Pi* alone and Pi* followed by
  dedupe(K) for every defined K. Report n and attack share for every pipeline (information); a hit is a
  pipeline with both in range. Verdict: SUPPORTED if at least one hit, REFUTED if none. If SUPPORTED, list
  every hit (several hits mean the data cannot tell the rules apart; say so).
Outputs: a verdict line per criterion; sidecar with the data file SHA-256s, script SHA-256, versions, machine,
and all D0-D2 numbers; exit 0 whatever the verdicts, 1 only if the script itself fails.

PART 3 — RUN AND RECORD (commit 2)
- Run with --write-sidecar. Show the verdicts and the sidecar path.
- Append `measured` lines to RESULTS.md, one per criterion outcome, in the existing format.
- DEV-19 (new): UNSW-NB15 schema and loading: the two sources, encodings, BOM/CRLF, header handling,
  boundary-repeat rule with the measured drop count, column-name mapping, category normalisation with
  sources, the id column as metadata, identifier columns left in S0 (Q7).
- Table 6 reconciliation and H-nobalance (UNSW): amend whichever DEV tracks them, else create DEV-20.
  Tags exact: [VERIFIED-DATA] only for what the script measured; [RECALLED] counts get "confirmed" or
  "corrected" per D0.
- PROJECT_STATE.md (rewrite, under 200 lines, Sessions +1): Q4's UNSW part resolved per D2; Table 6's
  status per D1; new Q7 (identifier columns); which source (partition or raw) paper_mode should use is
  left OPEN for the planner, with the D0/D1 evidence listed. Next task: planner decides between M2d
  (CSE-CIC-IDS2018: public S3, 6.41 GiB, cannot live on the Mac, needs an ada-side run or freed disk) and
  M2c (CIC-IDS2017: registration form, blocked on a user decision). Carry the other open items.
- docs/ROADMAP.md: M2b line ticked only for what is done.
- Finish the session file: What was done, Findings, Numbers, Handover, Checklist, decisions on your own.
- `make lint && make test`; commit 2 with explicit paths; tree clean; nothing under data/ staged;
  attribution lines per the harness.

FINAL REPORT (max 30 lines): the D0 comparison summary (cells equal vs not, and any surprise), D1 verdict
with every hit or the closest misses, D2 verdict with n/share of the notable pipelines, the boundary drop
count, the normalisation mappings you had to add, test counts, both commit hashes, tree state, machine used
for the raw set, decisions made on your own, anything unexpected. No recap of steps.
```

---

## Pre-registered criteria D0-D2

The docstring of `docs/evidence/data_unsw_nb15.py`, copied here verbatim at commit 1 (the script had not been run on
real data; it was exercised only on synthetic fixtures in `tests/unit/test_data_unsw_nb15_script.py`). It restates PART 2 of
prompt 1 and adds only operational definitions (marked in the "decisions" section below).

```
UNSW-NB15 Table 6 / H-nobalance checks D0-D2. PRE-REGISTERED, written before this script was run
(session 2026-10-01-13). The criteria below are fixed by the planner; a NOT-FOUND / REFUTED outcome
is a finished, successful result. No variants, no widened ranges, no retuning; follow-up ideas
become open questions, not extra runs.

Notation. T_c = paper Table 6 [PDF-CHECKED] for CAT7 = {Generic 39,496; Normal 19,488; Exploits
16,187; DoS 1,791; Fuzzers 1,731; Reconnaissance 1,703; Analysis 564}, total 80,960 (checked in the
script). Backdoor, Shellcode and Worms are absent from Table 6.

Candidate sets (loader: apt_ids.data.unsw_nb15, S0, never sampled):
  C1 = training-set only              (partition, 175,341 rows)
  C2 = testing-set only               (partition, 82,332 rows)
  C3 = training then testing          (partition, 257,673 rows; scope per-file over the 2 files)
  C4 = four raw files concatenated, boundary repeats removed (2,540,044 rows; scope per-file over
       the 4 files)
Dedupe keys: K1 = feature_columns(); K2 = K1 plus label; for C4 only also K3 = K1 minus the
identifier columns {srcip, sport, dstip, dsport, stime, ltime} and K4 = K3 plus label.
Dedupe keeps the FIRST occurrence in row order (candidate order: training before testing, raw file
1 before 2 ...). All pipelines first drop every row with NaN or +-inf in a numeric column of K1
(count reported per candidate); the dedupe key tuples are compared exactly (no hashing).

D0 (informational, runs first). Per attack_category and per raw attack_type, counts for every source
file and every candidate set (on S0, before the NaN/inf drop); label/category consistency counts
(label 0 with category != Normal, label 1 with category == Normal); per-column NaN/inf counts;
comparison to these [RECALLED] counts, equal / not equal per cell, with the sums verified in the
script: training 175,341 (Normal 56,000, Generic 40,000, Exploits 33,393, Fuzzers 18,184, DoS
12,264, Reconnaissance 10,491, Analysis 2,000, Backdoor 1,746, Shellcode 1,133, Worms 130); testing
82,332 (Normal 37,000, Generic 18,871, Exploits 11,132, Fuzzers 6,062, DoS 4,089, Reconnaissance
3,496, Analysis 677, Backdoor 583, Shellcode 378, Worms 44); raw 2,540,044 (Normal 2,218,761,
Generic 215,481, Exploits 44,525, Fuzzers 24,246, DoS 16,353, Reconnaissance 13,987, Analysis
2,677, Backdoor 2,329, Shellcode 1,511, Worms 174). Raw cells are compared on attack_category
(the spelling variant "Backdoors" counts as Backdoor, DEV-19).

D1 (verdict: does any rule in a fixed family reproduce Table 6 exactly?). A pipeline HITS when all 7
CAT7 counts equal T_c. For each candidate C1-C4 the family is
  A0 = keep CAT7 only;
  A1(K) = dedupe(K) over the whole candidate, then keep CAT7;
  A2(K) = keep CAT7, then dedupe(K), for every key K defined for that candidate;
  B = a uniform fraction f applied per category on top of A0, A1(K) and A2(K), with f = k/10000 for
      k = 100..9900 (f in [0.0100, 0.9900] step 0.0001), rounding in {half_up, half_even} and
      scope in {global: round(f * N_c) over the candidate; per-file: sum over source files of
      round(f * n_{file,c})} (the Q6 rule, apt_ids.data.sampling.round_count; counts are
      deterministic, so they are computed by integer arithmetic on the per-cell counts, and the
      script checks that arithmetic against round_count for every k and every cell size it uses).
  Sample-then-dedupe is NOT tested. For a single-file candidate (C1, C2) the two scopes coincide
  and both are listed. Verdict EXACT-FOUND (every hit listed: candidate, pipeline, key, f,
  rounding, scope; the f values that hit are grouped as k-intervals, f = k/10000) or NOT-FOUND. Also reported, as information only, the closest miss per candidate
  and family (smallest max|diff| then smallest sum|diff|; first in the fixed enumeration order on
  ties). Pre-registered interpretation: a 7-of-7 exact match is accepted as evidence (chance is
  negligible); a closest miss is NOT evidence and only seeds a later, separately pre-registered
  session.

D2 (H-nobalance for UNSW-NB15, Q4). Target: n in [42,601, 42,603] and attack share (mean of the
file's binary label over the pipeline's rows) within +-0.01 of the documented UNSW test prevalence
7,090 / 12,781 = 0.554729 (the hybrid test matrix of Table 10, DEV-14 amendment, ".555"). Pipelines:
for each candidate, A0, A1(K), A2(K) for every defined K; and, if D1 found an exact pipeline Pi*,
Pi* alone and Pi* followed by dedupe(K) (first occurrence, K as above) for every K defined for its
candidate (all f values of one hit group give the same cell counts, hence the same rows for
a seed, so the smallest f represents the group). If Pi* contains sampling (family B) it is run for seeds 0-19 with
apt_ids.data.sampling.stratified_sample and n / share are reported as ranges; such a pipeline is a
hit only if ALL 20 seeds are in range. n and attack share are reported for every pipeline (information);
a hit is a pipeline with both in range. Verdict SUPPORTED if at least one hit, REFUTED if none. If
SUPPORTED, every hit is listed (several hits mean the data cannot tell the rules apart).

Fixed output: one verdict line per criterion, and (with --write-sidecar only; read-only otherwise)
results/logs/data_unsw_nb15_<first 16 hex of sha256(manifest_sha256 + script_sha256)>.json.
manifest_sha256 = sha256 of the sorted "name:sha256" lines of the seven files this script reads
(training-set, testing-set, UNSW-NB15_1..4, NUSW-NB15_features.csv); each is also checked against
docs/evidence/provenance/unsw_nb15.json (a mismatch is a script failure, exit 1). The sidecar records
these hashes, the script's SHA-256, the Python / pandas / numpy versions, the machine, and all
D0-D2 numbers. Exit 0 whatever the verdicts; exit 1 only if the script itself fails. Tag:
[VERIFIED-DATA] for what it measures.

Run: .venv/bin/python docs/evidence/data_unsw_nb15.py [--base DIR] [--write-sidecar]
```

## What was done

*(filled in at the end)*

## Findings

*(filled in at the end)*

## Numbers

*(filled in at the end)*

## Deviations opened or changed

*(filled in at the end)*

---

## Handover

*(filled in at the end)*

## Checklist

*(filled in at the end)*
