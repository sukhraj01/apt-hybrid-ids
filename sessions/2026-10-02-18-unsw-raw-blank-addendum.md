# Session 2026-10-02-18 — UNSW-NB15 raw-blank addendum (Q9), Q7 census, Q8 evidence table, Q10 record

**Milestone:** M2b addendum (between M2d and M3) · **Files read at start:** CLAUDE.md, PROJECT_STATE.md, DEV-19 (and the DEV-10 Am. 3 numbers it cites), the M2b session file (`sessions/2026-10-01-13-unsw-nb15-loader-table6-checks.md`), `docs/evidence/data_unsw_nb15.py` (frozen, read only), `src/apt_ids/data/unsw_nb15.py`, `sessions/_TEMPLATE.md`, `docs/ROADMAP.md` (M3) · **Duration:** one session

---

## Start-of-session record (CLAUDE.md §4 step 4, §2b rule 4)

- `git status`: "nothing to commit, working tree clean". HEAD dfa8019. `ls -la .git | grep -i lock`: nothing.
- Data: the four raw CSVs and the features file are on the Mac (`data/raw/unsw_nb15/`, same sizes as ada) and on ada. The scripts run on the Mac (M2b did the same); SHA-256 are verified by the script against `docs/evidence/provenance/unsw_nb15.json` before any count.
- Out of place, recorded: (1) the prompt's key list "K1', K2', K5, K6" names two keys that do not exist (see Correction below); stopped under §2b rule 5(d) and the owner ruled. (2) PROJECT_STATE.md's "Sessions completed: 17" is correct for the previous state; this is session 18.

## Brief *(written before any work)*

**Task:** Test whether either of two blank policies on the raw UNSW-NB15 candidate C4 (P_fill0, P_keep), crossed with the four M2b dedupe keys K1-K4, reproduces Table 6, and record the result (negative included).

**Exit condition:** (1) Commit 1 holds `docs/evidence/data_unsw_nb15_raw_blanks.py` with R0-R2 pre-registered in its docstring and in this file, UNRUN, and this session file; `make lint` and the tests pass (323). (2) The script runs once with `--write-sidecar`; the R0 census, the 8-row R1 table and the 8-row R2 table are recorded here and in `RESULTS.md` (measured vs paper_reported); DEV-19 has an Amendment block; Q9 is resolved (the matching policy or "none"); Q7 closed or what remains stated; Q8 not decided but an evidence table for it is in PROJECT_STATE.md; (3) Q10 recorded in DEV-21 (Amendment), closed in PROJECT_STATE.md, and an M3 checklist item added to `docs/ROADMAP.md`; no preprocess code written; (4) PROJECT_STATE.md rewritten (<= 200 lines), tree clean, no data committed.

**Out of scope:** editing `data_unsw_nb15.py` / `data_nsl_kdd*.py` (frozen), running `data_cic_ids2017.py --write-sidecar` (never), deciding Q8, any policy / key / rule beyond the 8 cells, sampling (family B), writing preprocess code, committing data.

**Prior context needed:** DEV-19, DEV-10 Am. 3, the M2b session file (key and candidate definitions).

---

## Correction to the planner's prompt (owner's ruling, this session)

The prompt wrote the dedupe keys as "K1', K2', K5, K6 ... re-expressed under each policy ... Take the exact definitions from the M2b script". **K5 and K6 do not exist**: a search of `docs/`, `sessions/`, `src/`, `tests/`, `PROJECT_STATE.md`, `RESULTS.md` and `CLAUDE.md` finds no K5 or K6, and the M2b script and session file define only K1-K4. The session stopped (§2b rule 5(d): the keys are experimental design) and asked. The owner answered "Option 1": use **K1, K2, K3, K4 exactly as defined in `data_unsw_nb15.py` and the M2b session file**, each under both policies (8 cells); wherever the prompt says "K1', K2', K5, K6" read "K1-K4 under each blank policy"; K5 and K6 were a planner error.

## Pre-registration (written before any real per-class count was computed; the authoritative text is the docstring of `docs/evidence/data_unsw_nb15_raw_blanks.py`, summarised here)

- **Reuse.** Table 6, CAT7, category index, F4 window, `group_ids`, `first_occurrence` are imported from the frozen M2b script. C4 = `unsw_nb15.load_raw` (4 raw files, 3 boundary repeats removed, 2,540,044 rows).
- **Keys (M2b definitions).** `rfeats = feature_columns()` (the 47 features, **including** the six identifier columns srcip, sport, dstip, dsport, stime, ltime). K1 = rfeats; K2 = K1 + label; K3 = rfeats minus the six identifier columns; K4 = K3 + label. **K1/K2 include the six identifier columns; K3/K4 exclude them.** First occurrence kept; exact tuple comparison.
- **R0 (census, report only).** Per column of the 49: blank/whitespace cells; for numeric columns non-numeric tokens (float() fails) and non-finite tokens; for string columns and `attack_cat` token classes {blank, dash, decimal, hex, ipv4, other} and distinct-token counts; distinct values of the six identifier columns; rows affected per file, the blank pattern over the three sparse columns, rows blank in another numeric column, three-column blank rows by label.
- **Policies (exactly two).** BLANK_COLS = ct_flw_http_mthd, ct_ftp_cmd, is_ftp_login. **P_fill0:** blank -> 0 in BLANK_COLS, then the C4 drop rule (drop rows with NaN or +-inf in any numeric rfeats column). **P_keep:** blanks stay NaN in BLANK_COLS, which are excluded from the drop rule entirely; rows dropped for NaN/+-inf in the other numeric columns only.
- **Key dependence on blank handling (explicit).** K1-K4 all contain BLANK_COLS. Under P_fill0 a blank equals a literal 0 in a key; under P_keep a blank (NaN) differs from 0 and NaN equals NaN.
- **Rule of one cell.** M2b's A2(K): policy drop rule, keep CAT7, then dedupe(K) (first occurrence). No sampling (family B). Pre-dedupe CAT7 counts per policy are recorded for information only.
- **R1.** Per cell, the 7 class counts and the total vs Table 6 (80,960). EXACT iff all 7 and the total match, else NOT-EXACT with max absolute class deviation. Q9: the policy of an EXACT cell "matches", else "none".
- **R2 (report only).** Per cell total n and attack share vs the F4 window n in [42,601, 42,603] and share .5547 +- .01, reported as two separate flags.
- Family closed at 2 x 4 = 8 cells; a negative result is a finished session.

---

## Prompts *(verbatim, in order, no summarizing)*

```
1.
SESSION: UNSW-NB15 raw-blank addendum (resolves Q9, closes Q7, informs Q8) + record Q10

Read first, in this order: CLAUDE.md (esp. §2, §2b rules 1-6, §7), PROJECT_STATE.md, docs/DEVIATIONS.md DEV-19, the M2b session file (sessions/2026-10-01-13-unsw-nb15-loader-table6-checks.md), docs/evidence/data_unsw_nb15.py (FROZEN, do not edit), src/apt_ids/data/unsw_nb15.py. Log this prompt verbatim in a new sessions/ file per repo convention.

DECISION RIGHTS: §2b rule 5 applies. Solve tactical problems yourself (where to run, chunking, tooling). Stop only for the rule-5 stop conditions. Raw UNSW CSVs are on ada only (ada-gw1.iiit.ac.in via keyless SSH). Either run the script there or copy to the Mac, whichever works. If you copy, verify hashes against docs/evidence/provenance/unsw_nb15.json first. Never commit data.

GOAL
M2b found that Table 6 (80,960 rows; Generic 39,496; Normal 19,488; Exploits 16,187; DoS 1,791; Fuzzers 1,731; Reconnaissance 1,703; Analysis 564) is not reproduced by any rule in the pre-registered family on the partition files, nor on the raw set with the NaN-drop rule. 57% of raw rows have blanks in ct_flw_http_mthd, ct_ftp_cmd and is_ftp_login. Test whether a different blank policy on the raw candidate (called C4 in M2b) explains Table 6.

PART A: pre-registered evidence script (commit 1, UNRUN)
Create docs/evidence/data_unsw_nb15_raw_blanks.py (stdlib-first, read-only by default, --write-sidecar writes results/logs/<name>_<hash16>.json, per §7). Reuse the candidate definition C4 and the key definitions exactly as they appear in the M2b script and DEV-19. Do not redefine them. Import or copy verbatim, with a comment citing the source.

Pre-register in the script docstring AND the session file, before computing any real per-class count:
- R0 (census): per column, count of blank/empty/whitespace cells and distinct non-numeric tokens in the four raw CSVs; list which columns and how many rows are affected. Report only; no pass/fail.
- Blank policies: P_fill0 (blank -> 0 for the affected columns, then the same NaN/inf drop rule as C4); P_keep (blanks retained as NaN in those three columns only, row drop applied to all other columns' NaN/inf only). No other policies.
- Dedup keys: K1', K2', K5, K6. These are the M2b keys K1, K2, K5, K6 re-expressed under each policy. Take the exact definitions from the M2b script; if a key depends on the blank handling, say so explicitly in the docstring.
- R1: for every (policy x key) cell, the per-class counts after the rule, compared with Table 6, the 7 listed classes plus the total 80,960. Status EXACT iff all 7 class counts and the total match; otherwise NOT-EXACT with max absolute class deviation.
- R2: for every cell, the total and the attack share compared with the F4 target window [42,601, 42,603] for the balanced final n and .5547 +/- .01 for UNSW share. Report only.
- Rule family is closed at those 2 policies x 4 keys = 8 cells. No variants may be added after seeing results. A negative result is a finished session and is reported as negative.

Commit 1: script + session-file pre-registration, unrun. Tree clean before commit 2.

PART B: run and record (commit 2)
Run the script. Write the sidecar. Record the R0 census, the R1 table (8 rows) and the R2 table in the session file and append them to RESULTS.md (measured vs paper_reported). Update DEV-19 with an Amendment block. Resolve Q9 (state which policy, if any, matches, or "none"). Close Q7 if the raw identifier columns are fully characterised by R0, otherwise state what remains. Do NOT decide Q8; instead write a short evidence summary table for Q8 (D0/D1/D2/R1/R2 per candidate source) in PROJECT_STATE.md for the planner.

PART C: Q10 (docs only, same commit 2 or a separate commit 3)
Planner decision: keep both "Fwd Header Length" columns in S0 for CIC-IDS2017 (and wherever present); redundancy is removed by the Pearson >0.90 filter in preprocess. Record this in DEV-21 (Amendment), close Q10 in PROJECT_STATE.md, and add it to the M3 checklist as a required preprocess test: "both duplicate columns survive S0; exactly one survives preprocess; test asserts it". Do not write the preprocess code now.

CONSTRAINTS
- Do not edit docs/evidence/data_unsw_nb15.py or data_nsl_kdd*.py (frozen). Do NOT run data_cic_ids2017.py --write-sidecar.
- CLAUDE.md §2 stays in force: no datasets committed, no unmeasured numbers claimed.
- No personal data or tokenised URLs in committed files.
- Run make lint and the test suite before each commit; both must pass. Tests must still be 323 passing.
- PROJECT_STATE.md rewritten (<=200 lines). Tree clean at the end.

REPORT (short): commit hashes; R0 headline; the 8-row R1 table with EXACT/NOT-EXACT; R2 headline; Q9/Q7/Q10 status; anything you decided yourself; anything you stopped for.

2.
Option 1. Use keys K1, K2, K3, K4 exactly as defined in data_unsw_nb15.py and the M2b session file, each under both policies P_fill0 and P_keep (8 cells). Wherever my prompt says "K1', K2', K5, K6", read "K1-K4 under each blank policy". K5 and K6 were a planner error and do not exist. Record this correction in the session file and in the script docstring pre-registration (commit 1), then proceed with Parts A to C as written. R0 must also state which identifier columns K1/K2 include and K3/K4 exclude, so Q7 can be closed.
```

---

## What was done

- `docs/evidence/data_unsw_nb15_raw_blanks.py` (AI-generated; pre-registered in commit 72025d3, unchanged since): R0 census, 2 policies x K1-K4 on C4, R1/R2. Run once on the Mac (macOS, Python 3.14.0, pandas 3.0.6), 111 s wall, exit 0, with `--write-sidecar`: `results/logs/data_unsw_nb15_raw_blanks_e873389e0b2acfed.json` (manifest 14b00acb7bc47482, script 719f81d3164b5fd3). The five files' SHA-256 matched the provenance record. Its synthetic self-check passed first.
- `docs/DEVIATIONS.md`: DEV-19 Amendment 1 (this result), DEV-21 Amendment 1 (Q10 decision). `docs/ROADMAP.md`: required M3 preprocess test for Q10. `RESULTS.md`: lines appended. `PROJECT_STATE.md` rewritten, with the Q8 evidence table.
- Decisions I made myself (§2b rule 5): ran on the Mac (data already there, hashes verified by the script); the "rule of one cell" is M2b's A2(K) (keep CAT7, then dedupe), pre-registered before the run; the three sparse columns are excluded from the drop rule entirely under P_keep.

## Findings

- **Q9: none.** Neither policy reproduces Table 6; all 8 cells are NOT-EXACT, off by about 1.9 million in Normal. The blank policy is not what separates Table 6 from the raw set.
- **The two policies are numerically identical in every cell.** The drop rule removes **0 rows** under either policy (the three sparse columns hold the only NaN/inf in the 47 feature columns), and no two rows differ only by blank vs 0, so the keys cannot tell the policies apart. Only 4,014 rows go (Backdoor 2,329, Shellcode 1,511, Worms 174, absent from Table 6). K1 and K2 give identical counts (the label is a function of the features within a duplicate group), K3/K4 differ slightly (K3 merges rows across the identifier columns).
- **R0.** Blank cells exist in exactly four columns: `ct_flw_http_mthd` 1,348,143, `ct_ftp_cmd` 1,429,877, `is_ftp_login` 1,429,877 and `attack_cat` 2,218,761 (= the Normal rows, the loader's blank-is-Normal rule). 1,452,842 rows (57.2%) have a blank in at least one of the three; no row has a blank in any other numeric column; no numeric column has a non-numeric or non-finite token. The blank pattern is almost all-or-nothing (all three blank 1,325,178; `ct_ftp_cmd`+`is_ftp_login` only 104,699; `ct_flw_http_mthd` only 22,965; none 1,087,202). By file: UNSW-NB15_1 has **no** blanks (0 of 700,001), file 2 312,799 of 700,000, files 3 and 4 every row (700,000 and 440,043). By label: 1,153,774 normal and 299,068 attack rows. So the blanks are a property of how files 2-4 were exported, not of the traffic.
- **Identifier columns, fully characterised (Q7).** `srcip` 43 distinct and `dstip` 47 distinct, all dotted-quad IPv4, no blank. `sport` 64,600 distinct: 2,540,036 decimal, 6 hex, 2 dash; `dsport` 64,630 distinct: 2,539,740 decimal, 297 hex, 7 dash; no blank. `stime` 85,348 and `ltime` 85,361 distinct, numeric and finite, no blank. K1/K2 include all six; K3/K4 exclude all six. No other columns have blanks, non-numeric or non-finite tokens (`proto` 135, `state` 16, `service` 13 distinct tokens, no blank; `service` uses `-` for 1,246,395 rows).
- Dead end: none beyond the negative result; follow-ups (e.g. sampling on top of these cells, a partition+raw hybrid) are open questions, not run (family closed).

## Numbers

All also in `RESULTS.md`. R1 (paper_reported Table 6: Generic 39,496, Normal 19,488, Exploits 16,187, DoS 1,791, Fuzzers 1,731, Reconnaissance 1,703, Analysis 564, total 80,960):

| Cell | Status | max abs class dev | Total | Generic | Normal | Exploits | DoS | Fuzzers | Recon | Analysis |
|---|---|---|---|---|---|---|---|---|---|---|
| P_fill0 x K1 | NOT-EXACT | 1,940,283 | 2,046,599 | 23,712 | 1,959,771 | 25,814 | 4,436 | 20,128 | 11,909 | 829 |
| P_fill0 x K2 | NOT-EXACT | 1,940,283 | 2,046,599 | 23,712 | 1,959,771 | 25,814 | 4,436 | 20,128 | 11,909 | 829 |
| P_fill0 x K3 | NOT-EXACT | 1,918,647 | 2,014,221 | 17,308 | 1,938,135 | 25,776 | 4,353 | 19,169 | 8,672 | 808 |
| P_fill0 x K4 | NOT-EXACT | 1,918,867 | 2,014,682 | 17,308 | 1,938,355 | 25,776 | 4,353 | 19,410 | 8,672 | 808 |
| P_keep x K1 | NOT-EXACT | 1,940,283 | 2,046,599 | 23,712 | 1,959,771 | 25,814 | 4,436 | 20,128 | 11,909 | 829 |
| P_keep x K2 | NOT-EXACT | 1,940,283 | 2,046,599 | 23,712 | 1,959,771 | 25,814 | 4,436 | 20,128 | 11,909 | 829 |
| P_keep x K3 | NOT-EXACT | 1,918,647 | 2,014,221 | 17,308 | 1,938,135 | 25,776 | 4,353 | 19,169 | 8,672 | 808 |
| P_keep x K4 | NOT-EXACT | 1,918,867 | 2,014,682 | 17,308 | 1,938,355 | 25,776 | 4,353 | 19,410 | 8,672 | 808 |

R2 (F4 window n in [42,601, 42,603], share .5547 +- .01): every cell is out of both. n = 2,046,599 (K1/K2) or 2,014,221 / 2,014,682 (K3/K4), gap to the window about 1.97-2.00 million; attack share .0424 (K1/K2), .0378 (K3), .0379 (K4).

## Deviations opened or changed

DEV-19 Amendment 1 (Q9 result, R0 census); DEV-21 Amendment 1 (Q10 decision, docs only).

---

## Handover

**State after:** Q9 answered (none); the raw identifier columns and the sparse columns are fully characterised; Q10 decided and recorded; Table 6 is still unexplained by any source, rule or blank policy tried; Q8 is still the planner's.

**Next task:** the planner decides Q8 (source for `paper_mode`) using the evidence table in PROJECT_STATE.md and the Q7 modelling choice (drop vs encode the identifier columns in preprocess), then M3: `preprocess/` + `balance/` + `split/` with the pre-registered H-ST test (Q2, Q4) and the Q10 preprocess test.

**New blockers:** none.

**Questions opened / closed:** Q9 closed (none). Q7 closed as an evidence question (identifier columns characterised); the drop-or-encode modelling choice moves to the M3 design decision together with Q8. Q10 closed (docs; test required in M3).

## Checklist

- [x] Start-of-session tree and .git lock check recorded; no out-of-band changes, or they are recorded and explained
- [x] `PROJECT_STATE.md` rewritten (not appended) and still under 200 lines
- [x] `RESULTS.md` appended, one line per run
- [x] `docs/ROADMAP.md` boxes ticked (the Q10 test item added; nothing in M3 is done)
- [x] `docs/DEVIATIONS.md` updated if the paper was departed from
- [x] Committed, message explains *why*
