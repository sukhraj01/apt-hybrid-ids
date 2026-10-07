# Session 2026-10-07-28 — M7a-r: platform consistency, re-run the Mac-made runs on ada, regenerate tables and figures

**Milestone:** M7 of ROADMAP (M7a repair) · **Files read at start:** CLAUDE.md, PROJECT_STATE.md, DEV-30 (+ Am. 1), DEV-33 (+ Am. 1), DEV-34 (+ Am. 1-2), the M7a session file, `scripts/run_nsl_kdd.py`, `scripts/run_unsw_nb15.py`, `bench/cli.py`, `configs/nsl_kdd_m5.yaml`, the Mac run logs' headers, `bench/tables.py` / `report.py` log globbing, the ada job templates · **Duration:** _

---

## Start-of-session state (CLAUDE.md §2b rule 4)

`git status`: "On branch main, nothing to commit, working tree clean". `ls -la .git | grep -i lock`: no output (no lock files). HEAD `f271e8e`. ada reachable (`ssh ada`; clone `~/apt-ids-m5b` at `ae778ca`, clean; no queued jobs; 24 GiB free on the home volume; `~/apt-ids-data/{nsl_kdd,unsw_nb15}` present). Nothing out of place.

## Brief

**Task:** Re-run on ada, with the frozen specs, configs and seeds unchanged, the eight Mac-made runs (NSL-KDD `paper-s0/1/2`, `honest-U-s0`, `honest-B-s0`; UNSW-NB15 `paper-s0/1/2`) so every headline result comes from one platform, supersede the Mac logs, and regenerate the tables, figures and the sanity gate from logs.

**Exit condition:** DEV-35 + this file + the exact run list committed before any run (commit A, tree clean); then commit B with the 8 new ada logs (`git.dirty` false, config hashes equal to the frozen ones), the Mac logs under `results/logs/superseded/`, the regenerated `results/tables`, `results/figures`, `results/analysis/m7a_curve_sanity_gate*.csv` (gate result reported, not forced), RESULTS.md appended (supersession note + new lines), the M6b resample-count comparison, ROADMAP ticks, PROJECT_STATE.md (<= 200 lines) with the M7b task.

**Out of scope:** the UNSW-NB15 arms U / B (already ada), CIC-IDS2017 / CSE-CIC-IDS2018, any new arm, seed, tuning, config or code-path change, SHAP (M7b), re-running anything to make a gate pass, frozen evidence scripts, `data_cic_ids2017.py --write-sidecar`, committing data or model artifacts.

**Prior context needed:** DEV-30 Am. 1, DEV-33 Am. 1, DEV-34 Am. 1-2.

---

## Prompts *(verbatim, in order, no summarizing)*

```
1.
SESSION: M7a-r — platform consistency: re-run the Mac-made runs on ada, regenerate tables and figures

Read first, in order: CLAUDE.md (§2, §2b rules 1-6, §7), PROJECT_STATE.md, DEV-30 (+ Amendment 1), DEV-33 (+ Amendment 1), DEV-34 (+ Amendments 1-2), the M5, M5b, M6b and M7a session files, the run scripts and frozen configs for NSL-KDD and UNSW-NB15, scripts/emit_m7a.py. Log this prompt verbatim in a new sessions/ file per repo convention.

DECISION RIGHTS: §2b rule 5 applies. Solve tactical problems yourself. Run on ada (logs and Slurm output outside the clone, tooling committed so git.dirty is false, disk guard on); only small files come back to the Mac. NAMING RULE: if an identifier named here does not exist in the repo, find its definition by description in the session files; only if it truly does not exist, stop for that one item and say exactly what is missing. Never invent a definition.

PART A — planner decision (DEV-35 first, committed BEFORE any run)
Reason: the Mac and ada produce slightly different SMOTETomek resamples (DEV-30 Am.1, DEV-33 Am.1), so the Mac-made NSL-KDD runs and UNSW-NB15 paper_mode runs are not comparable with the ada-made runs and gave the DEV-34 sanity-gate MISMATCH. Decision: ALL headline results must come from a single platform (ada, the Python 3.12 environment already used for the other datasets). Re-run on ada, with the frozen specs unchanged and the same seeds:
  1. NSL-KDD: paper_mode seeds {0,1,2}; honest arm U and arm B (fold seed 0, 5 folds).
  2. UNSW-NB15: paper_mode seeds {0,1,2} (the arms U and B were already made on ada; do not re-run them).
Same code paths, same config hashes, same libsvm cap rule, no tuning, no extra arms, no choosing among results: the ada results REPLACE the Mac results as the headline numbers, whatever they are. The Mac logs move to results/logs/superseded/ (kept as diagnostics, never used in tables or RESULTS.md headline lines; add a short note in RESULTS.md explaining the supersession; RESULTS.md is append-only, so append, do not edit old lines).
Also record: after the re-run, the M6b NSL-KDD and UNSW resample counts should equal the M5 paper_mode logs exactly (DEV-33 Am.1 mismatch closes); verify and report. The M6b analysis results themselves were made on ada and are unchanged.

PART B — freeze (commit A): DEV-35, the exact list of runs, the config hashes expected (they must equal the frozen ones), tree clean. A counts-only check of S3 counts per seed on ada is allowed and must be compared with the M6b resample counts.

PART C — run + records (commit B)
Run on ada. Then regenerate everything from logs: python scripts/emit_m7a.py (tables, figures, provenance) — the sanity gate for UNSW-NB15 paper_mode and NSL-KDD must now compare the new curve logs against same-platform logs; report the max deviation and whether the gate passes (exit code 0 expected). If a gate still fails, do not re-run to make it pass; report it. Update RESULTS.md (append), the gap summaries for NSL-KDD and UNSW-NB15 in the session file (new paper_mode and honest numbers vs paper_reported; state how much each headline number moved vs the superseded Mac logs, max and mean absolute change in F1), ROADMAP ticks, PROJECT_STATE.md (<=200 lines) with the next task (M7b: SHAP, features/ package). Never commit data or model artifacts; no personal data or tokenised URLs; frozen evidence scripts untouched; do NOT run data_cic_ids2017.py --write-sidecar.

REPORT (short): commit hashes; test count; list of runs made and wall times; the max/mean absolute change in F1 per dataset vs the superseded Mac logs; the sanity-gate results (all datasets); whether the M6b resample-count mismatch is closed; decisions you made yourself; anything you stopped for.
```

---

## What was done

_(filled in commit B)_
