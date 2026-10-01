# Session 2026-10-01-10 — NSL-KDD per-file sampling rule (H40-file, post-hoc) and doc hygiene

**Milestone:** M2a follow-up · **Files read at start:** CLAUDE.md, PROJECT_STATE.md, sessions/_TEMPLATE.md, session 09 (full), session 08 (length only), docs/DEVIATIONS.md (DEV-16, DEV-18), docs/PAPER_NOTES.md (NSL-KDD paragraphs), docs/ARCHITECTURE.md (`data/`), docs/evidence/data_nsl_kdd.py, src/apt_ids/data/sampling.py, RESULTS.md (head/tail), paper PDF Table 5 · **Duration:** _

---

## Brief *(written before any work)*

**Task:** Pre-register and run one script that tests the post-hoc hypothesis H40-file (Table 5 = sum over Train+ and Test+ of round_half_up(0.4 x n_{file,c})), then record the outcome and tidy two stale docs.

**Exit condition:**
- Commit 1 contains `docs/evidence/data_nsl_kdd_perfile.py` UNRUN, with criteria E1-E3 in its docstring and in this file; the message says so.
- Commit 2: script run once, sidecar `results/logs/data_nsl_kdd_perfile_<16 hex>.json`, `measured` lines in RESULTS.md, DEV-16 and DEV-18 amendments (POST-HOC label), PAPER_NOTES updated, PROJECT_STATE.md rewritten (<200 lines, Sessions = 10), ARCHITECTURE loader contract aligned, stale RESULTS.md placeholder removed, `make lint && make test` clean, tree clean, nothing under data/ staged.
- A NOT-EXACT E1 is a finished session. No variants are added to rescue the hypothesis.

**Out of scope:** changing the NSL-KDD loader; UNSW-NB15; SMOTETomek or any balancing; cleaning modules; any model; widening E1-E3.

**Prior context needed:** DEV-16 Amendment 2 (D0-D3), DEV-18, session 09.

---

## Start-of-session checks (recorded BEFORE any change)

- `git --no-optional-locks status --short`: empty (clean). `ls -la .git | grep -i lock`: empty. `pgrep -l git`: no process.
- `git log --oneline | head -3`: a93da41, 14cffb7, 543c4ee (a93da41 is the required baseline).
- `python docs/evidence/nsl_kdd_integrity.py`: exit 0 (sidecar `results/logs/nsl_kdd_integrity_0e9e90d54ec8d71d.json`).
- Side effect of my own pre-flight, same as session 09: re-running the integrity script rewrote `run_at_utc` in that tracked sidecar; reverted with `git checkout -- <file>` (timestamp-only diff).
- `PROJECT_STATE.md`: 134 lines; Sessions completed 9, so this is session 10.
- Naming discrepancy: the prompt cites `docs/PAPER_NOTES.md` entry "F3c" and a "F4 target". Neither label exists in that file (grep for `F3c`/`F4` hits nothing in docs/). The content it means is the NSL-KDD "Amended 2026-10-01" paragraph under §3 [GAP] (the n window 57,771-57,773 is in the §3.2 paragraph). I update those paragraphs and do not introduce the F-labels. Decision, not a stop: no scientific content is in doubt.

## Table 5 check against the PDF ([PDF-CHECKED])

`pdftotext -layout docs/paper/saini2023-hybrid-ensemble-apt.pdf`, "TABLE 5 Dataset records for NSL-KDD dataset": Normal 30,821; DoS 21,354; Probe 5630; R2L 1500; U2R 101. Read again this session, not taken from the prompt. Sum 59,406.

---

## Prompts *(verbatim, in order, no summarizing)*

```
1.
SESSION (next free NN in sessions/; count in PROJECT_STATE +1) — NSL-KDD per-file sampling rule (post-hoc finding from D1) and doc hygiene

AUTHORITY: CLAUDE.md §2 and §2b (decision rights) apply. Solve tactical problems yourself. The criteria
below are fixed. A negative result is a finished session. Do not add variants to rescue the hypothesis.

START: read CLAUDE.md, PROJECT_STATE.md, the newest two session files, docs/DEVIATIONS.md (DEV-16,
DEV-18), docs/PAPER_NOTES.md (F3c), docs/ARCHITECTURE.md (data layer), docs/evidence/data_nsl_kdd.py,
the M2a sidecar. Pre-flight as usual (no git process, no locks, clean tree, HEAD is a93da41 or later,
integrity script exits 0). Create the session file, write the Brief first, log THIS prompt verbatim.
Read Table 5 from the PDF again yourself ([PDF-CHECKED]). Do not take counts from this prompt.

FINDING TO TEST (post-hoc: the planner derived it by hand from the D0 counts after D1 came back
NOT-EXACT, so it is exploratory until it is confirmed on independent data)
Hypothesis H40-file: Table 5 category counts = sum over the two files of round_half_up(0.4 * n_{file,c}),
i.e. the paper sampled Train+ and Test+ separately, stratified, and concatenated. Hand arithmetic
(verify, don't trust): normal 26,937+3,884; DoS 18,371+2,983; Probe 4,662+968; R2L 398+1,102;
U2R 21+80, giving 30,821 / 21,354 / 5,630 / 1,500 / 101, total 59,406.

PART 1 — PRE-REGISTER AND COMMIT 1 (script unrun, message says so)
Write docs/evidence/data_nsl_kdd_perfile.py (reuse read_nsl_kdd_file and the exact dedupe rule from
data_nsl_kdd.py rather than duplicating them) with these criteria in its docstring and the session file:
- E1 (verdict): per-file rule, f = 0.4, half-up, per category, equals Table 5 for ALL five categories ->
  EXACT, else NOT-EXACT with per-class diffs.
- E2 (informational, no verdict): over f in [0.30, 0.50] (step 0.0001) x rounding {half-up, half-even,
  floor, ceil} x scope {global, per-file}, list every combination that matches Table 5 on all five
  categories (as f intervals). State whether (per-file, half-up, 0.4) is the only exact match
  within scope per-file.
- E3 (informational, no verdict): for pipelines W1 = per-file dedupe first, then per-file stratified 0.4,
  and W2 = per-file stratified 0.4 (seeds 0-19), then dedupe over the concatenation, report n and
  attack share, and the residual against the F4 target (n in [57,771, 57,773]; share 0.4634). Do NOT
  run SMOTETomek here. State the residual as an unexplained gap carried to M3.
Sidecar: results/logs/data_nsl_kdd_perfile_<first 16 hex of sha256(manifest hash + script sha256)>.json.
Exit code 0 whatever the verdicts, 1 only if the script fails.

PART 2 — RUN AND RECORD (commit 2)
- Run it; append `measured` lines to RESULTS.md in the existing format (E1 verdict, E3 numbers).
- DEV-16: Amendment block with E1/E2/E3, labelled POST-HOC (derived after D1; confirmation is a
  pre-registered prediction for CIC-IDS2017 per-day files at M2c, where scope = per file is tested
  against scope = global). Tags exact: [VERIFIED-DATA] only for what the script measured.
- DEV-18: Amendment: if E1 is EXACT, S1 for NSL-KDD must sample Train+ and Test+ separately. S0 as
  loaded has no source-file marker. Record this as an open design item for the planner (do NOT change
  the loader in this session).
- docs/PAPER_NOTES.md: update the F3c entry to the refined finding (or leave it with the NOT-EXACT
  note if E1 fails).
- PROJECT_STATE.md (rewrite, under 200 lines, Sessions +1): Q1's NSL-KDD part closed or updated per E1.
  Q4: H-nobalance REFUTED for NSL-KDD (D3 + E3). New open hypothesis H-ST: the residual in n and share
  is explained by SMOTETomek, to be tested at M3 once balance/preprocess exist. The UNSW part of
  H-nobalance stays open. Next task: Session "UNSW-NB15 acquisition" (planner will supply the prompt).
- Doc hygiene (small decisions, list each): align docs/ARCHITECTURE.md's loader contract with the
  implemented LoadedDataset dataclass and the attack_type / label / attack_category columns; remove the
  stale "None yet" placeholder under "Measured (ours)" in RESULTS.md (result lines untouched).
- Finish the session file; `make lint && make test`; commit 2 with explicit paths; verify the tree is
  clean and nothing under data/ is staged; attribution lines per the harness.

FINAL REPORT (max 20 lines): E1 verdict with the per-class table, E2 summary, E3 n/share/residual per
pipeline, both commit hashes, tree state, decisions made on your own, anything unexpected.
```

---

## Pre-registration (written BEFORE the per-file script is run)

Notation: Train+ = KDDTrain+, Test+ = KDDTest+; n_{file,c} = rows of category c in that file (D0 measured them in session 09, so the counts are known; what is untested is the rule, and E1-E3 are fixed before this script ran). T_c = Table 5 `[PDF-CHECKED]`: 30,821 / 21,354 / 5,630 / 1,500 / 101. Half-up = `floor(f*n + 1/2)` on exact arithmetic (`apt_ids.data.sampling.round_half_up`).

- **E1 (verdict):** per-file rule at f = 0.4, half-up, per category: `sum_file round_half_up(0.4, n_{file,c}) == T_c` for all five categories -> EXACT, else NOT-EXACT with per-class diffs.
- **E2 (informational, no verdict):** over f = k/10000 in [0.30, 0.50] x rounding {half-up, half-even, floor, ceil} x scope {global (round of f*N_c), per-file (sum of per-file rounds)}, list every (scope, rounding) combination that matches T_c on all five categories, as f intervals. State whether (per-file, half-up, 0.4) is the only exact match within scope per-file.
- **E3 (informational, no verdict):** W1 = per-file dedupe (key: 41 features + `attack_type`, keep first), then per-file `stratified_sample` at 0.4 by category, concatenated. W2 = per-file `stratified_sample` at 0.4 (seeds 0-19), concatenated, then dedupe over the concatenation (same key, keep first). Report n and attack share (binary label mean); residual against the target n in [57,771, 57,773] (distance to the nearest bound, 0 inside) and share 0.4634 (8,031/17,332). No SMOTETomek. The residual is recorded as an unexplained gap carried to M3.
- **Fixed output:** one verdict/summary line per criterion; sidecar `results/logs/data_nsl_kdd_perfile_<first 16 hex of sha256(manifest_sha256 + script_sha256)>.json`; exit 0 whatever the verdicts, exit 1 only if the script itself fails.

This text is also the docstring of `docs/evidence/data_nsl_kdd_perfile.py`.

---

## What was done

*(filled at the end of the session)*
