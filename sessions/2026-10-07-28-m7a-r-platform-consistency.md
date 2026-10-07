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

All AI-generated (Claude Code, Sonnet 5.5); nothing human-edited yet.

- Commit A (`1c5ff9f`, before any run): `docs/DEVIATIONS.md` DEV-35 (decision, the exact 8-run list, expected config hashes, rules) + this file with the verbatim brief. No counts-only check was run (allowed, not required): the M6b `--counts-only` and unit logs are same-platform and the comparison was made on the full logs afterwards.
- Run: clone `~/apt-ids-m5b` updated by `git bundle` to `1c5ff9f` (clean); job script `~/m7ar_run.sbatch` (outside the clone; `df`, clean-tree check, `pytest tests/unit`, then `scripts/run_nsl_kdd.py` or `scripts/run_unsw_nb15.py --runs RUN --out-dir ~/m7ar_logs/DS_RUN`); Slurm output `~/m7ar_slurm_*` (outside the clone). The submit limit is 5 jobs per user (`QOSMaxSubmitJobPerUserLimit`): the three UNSW jobs were submitted as slots freed. Wall times: NSL-KDD `paper-s0/1/2` 579 / 539 / 582 s, `honest-U-s0` 3,209 s, `honest-B-s0` 3,395 s; UNSW-NB15 `paper-s0/1/2` 912 / 732 / 730 s; whole batch about 2 h 10 min elapsed.
- Commit B: the 8 Mac logs `git mv`-ed to `results/logs/superseded/`, the 8 ada logs at their names, regenerated `results/tables` (Tables 9, 10, 11), `results/figures`, `results/analysis/m7a_curve_sanity_gate*.csv` and the three M5-derived M6b CSVs (`report_m6b.py` without `--append-results`), RESULTS.md block "M7a-r" (supersession note, 60 re-measured lines, movement, resample and gate lines), DEV-35 Amendment 1, ROADMAP tick, PROJECT_STATE.md.
- Code changed: none. The Mac `make test` is 692 passed, `make lint` clean.

### How to regenerate
```
python scripts/emit_m7a.py                      # tables, figures, gate CSVs (exit 0)
python scripts/report_m6b.py --logs-dir results/logs --markdown-out /tmp/m6b.md   # refreshes the M5-derived M6b CSVs
```

## Findings

- **Gate:** all 8 curve-log comparisons are Linux vs Linux and exactly equal (n_nonzero 0, max abs metric difference 0.0, max count difference 0): PASS, `emit_m7a.py` exit 0. The UNSW-NB15 `paper-s0` MISMATCH (0.0469) and the NSL-KDD tolerance cases of M7a are gone.
- **M6b resample-count mismatch closed:** n_final, synthetic rows and Tomek links of the M6b plans equal the new `paper_mode` logs in 12 of 12 (dataset x seed); `m6b_crosscheck_vs_m5.csv` H0 / H1 vs arms U / B: max abs diff 0.0 on all four datasets.
- **F1 moved vs the superseded Mac logs (absolute):** NSL-KDD per run x model (n=75) max 0.0059 (`paper-s1` naive_bayes), mean 0.0005; group means (n=45) max 0.0020, mean 0.0003. UNSW-NB15 per run x model (n=45) max 0.0265 (`paper-s1` naive_bayes), mean 0.0030; seed means (n=15) max 0.0087 (naive_bayes), mean 0.0011. No model's NOT RUN status or converged-fold count changed (UNSW `svm` converged in all three `paper_mode` seeds on both platforms). No ranking claim in the earlier notes changes; `hybrid_proba_avg` stays closer than `hybrid_combo` to the paper's hybrid F1 on UNSW-NB15, `hybrid_combo` stays closer on NSL-KDD (`m6b_hybrid_comparison.csv`: NSL-KDD combo gap 0.0026, UNSW-NB15 combo 0.0507 / proba 0.0057).
- **Incident, dead end, recorded not fixed (§2b rule 4):** the pre-run `pytest tests/unit` in every ada job: 1 failed, 691 passed. `test_committed_tables_trace_to_the_committed_logs` re-derives CIC-IDS2017 honest-U `mlp` `paper_auc` mean / std and compares with exact float equality with the cell the Mac wrote; the last digits differ across numpy builds. The M7a jobs (before the tables were committed) reported 690 passed + 1 skipped, so the test was new to ada. It passes on the Mac. Weakening it was forbidden here; making it platform-robust (e.g. compare at the cell's printed precision plus the SHA-256 of the log) needs its own session; open as carried debt.
- Tactical: the Slurm submit limit of 5 jobs per user; `scripts/run_nsl_kdd.py` has no run / disk guard (frozen), so the job script checks `git status --porcelain` and prints `df`.

### Gap summaries (ada, 3 seeds `paper_mode`, arms U and B; "(k/5 folds)" = converged folds; positive class attack; `paper_reported` from RESULTS.md; paper "AUC" is hard-label, shown as `paper_auc`, never as AUC; test prevalence differs by mode, DEV-24 / F5)

**NSL-KDD (Table 9)** — test attack share (measured from the logs) paper_mode .4982, honest arms U and B .4805.

| model | paper_mode F1 (measured) | paper_reported F1 | paper_mode - reported | honest U F1 | U - paper_mode | honest B F1 | B - paper_mode | paper_auc (hard-label, F1) paper_mode | roc_auc U | pr_auc U | roc_auc B | pr_auc B |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| knn | 0.9895±0.0004 | 0.9467 | +0.0428 | 0.9855±0.0014 | -0.0039 | 0.9856±0.0013 | -0.0038 | 0.9895±0.0004 | 0.9963±0.0005 | 0.9945±0.0006 | 0.9957±0.0004 | 0.9936±0.0005 |
| decision_tree | 0.9929±0.0002 | 0.9876 | +0.0053 | 0.9908±0.0010 | -0.0021 | 0.9912±0.0009 | -0.0018 | 0.9930±0.0002 | 0.9915±0.0010 | 0.9861±0.0020 | 0.9916±0.0009 | 0.9869±0.0015 |
| svm | 0.9376±0.0020 | 0.8574 | +0.0802 | 0.9371±0.0024 | -0.0005 | 0.9380±0.0016 | +0.0004 | 0.9388±0.0021 | 0.9840±0.0005 | 0.9842±0.0005 | 0.9843±0.0005 | 0.9840±0.0007 |
| random_forest | 0.9953±0.0001 | 0.9908 | +0.0045 | 0.9938±0.0003 | -0.0016 | 0.9937±0.0006 | -0.0016 | 0.9954±0.0002 | 0.9996±0.0001 | 0.9994±0.0002 | 0.9995±0.0001 | 0.9992±0.0002 |
| xgboost | 0.9956±0.0004 | 0.9881 | +0.0075 | 0.9947±0.0005 | -0.0009 | 0.9943±0.0005 | -0.0013 | 0.9956±0.0004 | 0.9998±0.0000 | 0.9998±0.0000 | 0.9998±0.0000 | 0.9998±0.0000 |
| gradient_boosting | 0.9884±0.0007 | 0.9310 | +0.0574 | 0.9836±0.0021 | -0.0048 | 0.9849±0.0016 | -0.0035 | 0.9884±0.0006 | 0.9986±0.0001 | 0.9985±0.0001 | 0.9985±0.0001 | 0.9984±0.0001 |
| kernel_svm | 0.9793±0.0015 | 0.8865 | +0.0928 | 0.9736±0.0040 | -0.0057 | 0.9744±0.0045 | -0.0050 | 0.9794±0.0014 | 0.9956±0.0007 | 0.9954±0.0006 | 0.9958±0.0009 | 0.9954±0.0014 |
| adaboost | 0.9517±0.0017 | 0.9306 | +0.0211 | 0.9505±0.0038 | -0.0011 | 0.9499±0.0027 | -0.0018 | 0.9520±0.0017 | 0.9914±0.0010 | 0.9912±0.0010 | 0.9916±0.0006 | 0.9913±0.0006 |
| naive_bayes | 0.9143±0.0053 | 0.8329 | +0.0814 | 0.9121±0.0051 | -0.0022 | 0.9113±0.0018 | -0.0030 | 0.9156±0.0057 | 0.9654±0.0036 | 0.9556±0.0048 | 0.9660±0.0026 | 0.9555±0.0046 |
| logistic_regression | 0.9392±0.0033 | 0.8593 | +0.0799 | 0.9374±0.0018 | -0.0018 | 0.9390±0.0012 | -0.0001 | 0.9402±0.0032 | 0.9864±0.0002 | 0.9866±0.0001 | 0.9864±0.0003 | 0.9866±0.0002 |
| hybrid_combo | 0.9892±0.0014 | 0.9918 | -0.0026 | 0.9893±0.0011 | +0.0001 | 0.9877±0.0003 | -0.0014 | 0.9891±0.0014 | 0.9993±0.0002 | 0.9992±0.0002 | 0.9991±0.0002 | 0.9991±0.0001 |
| cnn | 0.9842±0.0007 | 0.9822 | +0.0020 | 0.9827±0.0013 | -0.0015 | 0.9828±0.0025 | -0.0015 | 0.9843±0.0008 | 0.9982±0.0003 | 0.9980±0.0004 | 0.9981±0.0004 | 0.9977±0.0007 |
| ann | 0.9878±0.0011 | 0.9773 | +0.0105 | 0.9856±0.0008 | -0.0022 | 0.9798±0.0057 | -0.0080 | 0.9878±0.0010 | 0.9987±0.0003 | 0.9986±0.0002 | 0.9981±0.0007 | 0.9980±0.0007 |
| mlp | 0.9876±0.0015 | 0.9798 | +0.0078 | 0.9868±0.0004 | -0.0008 | 0.9824±0.0041 | -0.0053 | 0.9877±0.0014 | 0.9988±0.0002 | 0.9986±0.0003 | 0.9984±0.0006 | 0.9982±0.0006 |
| hybrid_proba_avg | 0.9952±0.0005 | n/a | n/a | 0.9937±0.0009 | -0.0015 | 0.9936±0.0008 | -0.0016 | 0.9952±0.0005 | 0.9993±0.0002 | 0.9992±0.0002 | 0.9991±0.0002 | 0.9991±0.0001 |

**UNSW-NB15 (Table 10; Table 6 NOT reproduced)** — arms U and B unchanged (ada, session 23); `svm` 3/5 folds in both arms; test attack share paper_mode .4999, honest .3603.

| model | paper_mode F1 (measured) | paper_reported F1 | paper_mode - reported | honest U F1 | U - paper_mode | honest B F1 | B - paper_mode | paper_auc (hard-label, F1) paper_mode | roc_auc U | pr_auc U | roc_auc B | pr_auc B |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| knn | 0.9388±0.0030 | 0.9553 | -0.0165 | 0.8889±0.0053 | -0.0498 | 0.9002±0.0043 | -0.0386 | 0.9393±0.0032 | 0.9669±0.0035 | 0.9408±0.0064 | 0.9715±0.0017 | 0.9438±0.0037 |
| decision_tree | 0.9526±0.0006 | 0.9660 | -0.0134 | 0.9196±0.0030 | -0.0330 | 0.9192±0.0033 | -0.0334 | 0.9528±0.0006 | 0.9373±0.0025 | 0.8758±0.0042 | 0.9378±0.0027 | 0.8731±0.0048 |
| svm | 0.8865±0.0038 | 0.9671 | -0.0806 | 0.8345±0.0129 (3/5 folds) | -0.0520 | 0.8249±0.0027 (3/5 folds) | -0.0616 | 0.8832±0.0048 | 0.9442±0.0046 (3/5 folds) | 0.9128±0.0085 (3/5 folds) | 0.9460±0.0011 (3/5 folds) | 0.9141±0.0033 (3/5 folds) |
| random_forest | 0.9697±0.0021 | 0.9731 | -0.0034 | 0.9457±0.0018 | -0.0240 | 0.9437±0.0023 | -0.0259 | 0.9698±0.0022 | 0.9922±0.0002 | 0.9870±0.0004 | 0.9920±0.0001 | 0.9869±0.0005 |
| xgboost | 0.9729±0.0018 | 0.9729 | -0.0000 | 0.9535±0.0023 | -0.0194 | 0.9509±0.0011 | -0.0220 | 0.9730±0.0019 | 0.9946±0.0002 | 0.9914±0.0004 | 0.9940±0.0003 | 0.9905±0.0005 |
| gradient_boosting | 0.9530±0.0023 | 0.9720 | -0.0190 | 0.9231±0.0030 | -0.0300 | 0.9187±0.0040 | -0.0343 | 0.9530±0.0025 | 0.9871±0.0005 | 0.9793±0.0007 | 0.9856±0.0007 | 0.9767±0.0011 |
| kernel_svm | 0.9290±0.0023 | 0.9684 | -0.0394 | 0.8918±0.0032 | -0.0372 | 0.8863±0.0046 | -0.0427 | 0.9281±0.0026 | 0.9649±0.0019 | 0.9577±0.0019 | 0.9689±0.0018 | 0.9597±0.0028 |
| adaboost | 0.9212±0.0059 | 0.9694 | -0.0482 | 0.8630±0.0065 | -0.0582 | 0.8672±0.0051 | -0.0540 | 0.9199±0.0080 | 0.9657±0.0015 | 0.9402±0.0024 | 0.9645±0.0018 | 0.9376±0.0031 |
| naive_bayes | 0.6403±0.0106 | 0.9565 | -0.3162 | 0.6139±0.0107 | -0.0264 | 0.5778±0.0087 | -0.0625 | 0.6859±0.0081 | 0.8028±0.0023 | 0.6464±0.0022 | 0.8001±0.0034 | 0.6536±0.0065 |
| logistic_regression | 0.8760±0.0034 | 0.9966 | -0.1206 | 0.8246±0.0087 | -0.0514 | 0.8023±0.0059 | -0.0737 | 0.8717±0.0043 | 0.9439±0.0040 | 0.9125±0.0076 | 0.9423±0.0031 | 0.9092±0.0051 |
| hybrid_combo | 0.9237±0.0032 | 0.9744 | -0.0507 | 0.9147±0.0080 | -0.0090 | 0.8618±0.0130 | -0.0618 | 0.9185±0.0043 | 0.9911±0.0003 | 0.9858±0.0005 | 0.9907±0.0006 | 0.9851±0.0009 |
| cnn | 0.9448±0.0054 | 0.9822 | -0.0374 | 0.9100±0.0038 | -0.0348 | 0.9097±0.0051 | -0.0351 | 0.9452±0.0052 | 0.9837±0.0011 | 0.9738±0.0018 | 0.9835±0.0014 | 0.9734±0.0022 |
| ann | 0.9501±0.0027 | 0.9773 | -0.0272 | 0.9205±0.0033 | -0.0296 | 0.9210±0.0029 | -0.0291 | 0.9504±0.0028 | 0.9865±0.0005 | 0.9787±0.0009 | 0.9863±0.0007 | 0.9784±0.0011 |
| mlp | 0.9550±0.0022 | 0.9798 | -0.0248 | 0.9258±0.0034 | -0.0291 | 0.9268±0.0023 | -0.0282 | 0.9552±0.0026 | 0.9881±0.0005 | 0.9808±0.0008 | 0.9882±0.0006 | 0.9812±0.0012 |
| hybrid_proba_avg | 0.9687±0.0027 | n/a | n/a | 0.9450±0.0032 | -0.0238 | 0.9426±0.0032 | -0.0261 | 0.9687±0.0029 | 0.9911±0.0003 | 0.9858±0.0005 | 0.9907±0.0006 | 0.9851±0.0009 |

Reading, no more: NSL-KDD `paper_mode` F1 is above `paper_reported` for 13 of 14 paper models (hybrid_combo -0.0026 is the exception) and honest U / B are below `paper_mode` for 13 of 14 (hybrid_combo U +0.0001); UNSW-NB15 `paper_mode` F1 is below `paper_reported` for all 14 (xgboost -0.0000) and honest U / B are below `paper_mode` for every model.

## Numbers

All in `RESULTS.md`, block "M7a-r": the supersession note, 45 NSL-KDD and 15 UNSW-NB15 re-measured lines (each says "ada re-run DEV-35, supersedes the Mac line of the same run ids"), two movement lines, the resample line, the gate line.

## Deviations opened or changed

- DEV-35 (new, ADD; frozen in commit A) + Amendment 1 (outcome, movement, the incident).

---

## Handover

**State after:** every headline run (all four datasets, `paper_mode` and honest arms) is from ada (Linux x86, Python 3.12.15), `git.dirty` false; tables, figures and the sanity gate regenerate from those logs with one command and the gate passes 8 of 8 exactly; the Mac logs are diagnostics in `results/logs/superseded/`.

**Next task:** M7b: build `features/` (SHAP) and the SHAP figures 25-26 (+ NSL-KDD, UNSW-NB15, DEV-04), as one scoped prompt: DEV entry first (what is refitted: RF and XGBoost on the `paper_mode` seed-0 train split of each dataset, explainer, sample size, top-k, the `Dst Port` ranking), logged refit on ada, figures drawn by our own code from a committed log, no new hypothesis, no tuning.

**New blockers:** none.

**Questions opened / closed:** closed: the platform question of session 27 (DEV-35). Opened (not blocking, carried debt): the traceability test compares floats exactly across platforms.

## Checklist

- [x] Start-of-session tree and .git lock check recorded; no out-of-band changes
- [x] `PROJECT_STATE.md` rewritten (not appended) and under 200 lines
- [x] `RESULTS.md` appended
- [x] `docs/ROADMAP.md` boxes ticked
- [x] `docs/DEVIATIONS.md` updated (DEV-35 + Amendment 1)
- [x] Committed (commit B)
