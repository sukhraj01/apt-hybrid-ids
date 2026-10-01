# Project State

> **Current truth only.** Not a history. History lives in `sessions/` and `RESULTS.md`.
> **Hard cap: 200 lines.** If this file exceeds it, the fix is to *delete resolved content*,
> not to add a summary. See the maintenance rule at the bottom.

**Last updated:** 2026-10-01 · **Milestone:** M1 done; M2a done (NSL-KDD loader + checks, sessions 9-10); UNSW-NB15 acquired (session 11); loader contract Q6 closed (session 12) · **Sessions completed:** 12

---

## One-line status

M0 docs are done and the M1 skeleton exists: `make setup`, `make test`, `make lint` work;
`src/apt_ids/util/` (config, logging, seeding, serialization) is implemented and tested; versions
are pinned in `constraints.txt` (resolved versions: see the session-04 file). Two library
behaviours the docs only recalled are now `[VERIFIED]` by `tests/unit/test_library_assumptions.py`.
NSL-KDD raw files are acquired and `[VERIFIED-DATA]` (session 8); its loader, the stratified sampler
and pre-registered data checks D0-D3 exist and ran (session 9); a post-hoc per-file sampling rule
reproduces Table 5 exactly (session 10, still to be confirmed on CIC-IDS2017). UNSW-NB15 was acquired
from its official, ungated host and is `[VERIFIED-DATA]` (session 11); no UNSW loader or count check yet. `.git` is verified intact (fsck clean, no lock
files); `CLAUDE.md` §2b now holds the owner's working agreement (scoped prompts, read-only planning
chats, no workarounds, record anomalies first, decision rights, data provenance rule) and §4 step 4 requires a tree/lock check recorded
at every session start.

## What the docs say that is easy to miss (read `docs/DEVIATIONS.md` amendments)

- **DEV-09 / DEV-15:** the paper's hybrid is combo's *hard-label* mean thresholded at 0.5 (an OR
  for two estimators) `[SOURCE-READ]`, and its "AUC" is `(TPR+TNR)/2` on hard labels
  `[PAPER-ARITHMETIC]`. `paper_mode` default = OR; soft voting is a variant. We implement the OR
  ourselves at M5 (no `combo` dependency).
- **DEV-06 / DEV-07:** CNN/ANN/MLP rows are internally impossible; a second Eq. 4 error (UNSW KNN).
- **DEV-02/03/10/16:** CSE Table 3 is exactly `round(0.002 x class total)` (M2 acceptance test);
  CIC-IDS2017 is probably `frac 0.02` (partly `[RECALLED]`). NSL-KDD Table 5 = per-file
  round-half-up(0.4 n) summed over Train+ and Test+, **exact** `[VERIFIED-DATA]` but POST-HOC.
  The sklearn `ceil(0.3 n)` rule behind DEV-10's n ranges is `[VERIFIED]`; that the paper used
  `train_test_split` is still an assumption.
- **DEV-14:** test sets are not all ~50/50 (NSL .463, UNSW .555).
- **Architecture (D1-D6, `docs/ARCHITECTURE.md`):** `split/splitters.py` is upstream of everything
  fitted and depends only on `util`; `balance` has no `mode`; run order lives in
  `bench/harness.py`. `honest_mode` order per fold: encoder/const-drop -> SMOTETomek -> corr filter
  -> MI selector -> scaler -> model. `paper_mode` fits selection and scaling on the train split
  (DEV-17, FILL).
- **Counts:** Tables 2-6 are **pre-cleaning** (stage S1); Fig 7 is post-cleaning (S2). Only CSE
  Table 3 at S1 is an exact target; S3/S4 are tolerance targets.

## What is built

| Layer | State | Notes |
|---|---|---|
| Documentation scaffold, `docs/evidence/paper_arithmetic.py`, paper PDF | done | 82/82 arithmetic checks pass |
| `pyproject.toml`, `Makefile`, `constraints.txt` | done (M1) | targets: `setup`, `test`, `lint` only; Python 3.14 venv resolved cleanly incl. shap/xgboost |
| `src/apt_ids/util/` | done (M1) | `ConfigError`, `RunConfig`/`DatasetConfig` (no field without a docs source), idempotent logging, `set_seed`, `canonical_json`/`config_hash` with a golden-hash test |
| `tests/unit/` | done (M1) | util tests, ML-stack smoke, library-assumption pins |
| `src/apt_ids/data/` | NSL-KDD done (M2a); contract settled (session 12) | `LoadedDataset` (+`raw_label_column`, `metadata_columns`, `feature_columns()`), `LoaderError`, `stratified_sample(..., within=, rounding=)` (half_up/half_even, exact decimals, seed-independent counts), `nsl_kdd.load` (S0 only, `source_file` category column); DEV-18 Am. 2. Other 3 loaders not started. Loaders never sample: callers apply `stratified_sample(within="source_file")` |
| `docs/evidence/data_nsl_kdd.py` | done, ran once | D0-D3 pre-registered in commit 14cffb7, sidecar `results/logs/data_nsl_kdd_9a5aae96ebc45771.json`; 107 unit tests + 2 `data`-marked tests (structure; Table 5 via `within="source_file"`), in `tests/integration/`, run with `pytest tests/integration -m data` |
| `docs/evidence/data_nsl_kdd_perfile.py` | done, ran once | E1-E3 pre-registered in commit 7cedbdf, sidecar `results/logs/data_nsl_kdd_perfile_ed44a12351a2742b.json`; E1 EXACT (post-hoc rule) |
| Every other `src/apt_ids/*` package | **not started** | empty packages; M2b-M7 per `docs/ROADMAP.md` |
| `data/raw/nsl_kdd/` | acquired `[VERIFIED-DATA]` | 4 `.txt` files, read-only; `docs/evidence/nsl_kdd_integrity.py` exit 0 (sidecar `results/logs/nsl_kdd_integrity_0e9e90d54ec8d71d.json`). `[VERIFIED-DATA]` class counts (session 9) equal the recalled ones. origin_status MIXED: Test+, Test-21, Train+_20Percent official-archived (Wayback of nsl.cs.unb.ca) + 4-5 GitHub copies; **Train+ mirror-corroborated only** (5 identical GitHub copies). Official 2019 `NSL-KDD.zip` never archived. Recalled line counts 125,973 / 22,544 **matched** (no recalled_mismatch). |
| `data/raw/unsw_nb15/` | acquired `[VERIFIED-DATA]` | official-live (anonymous SharePoint share linked from the official page; two identical downloads on ada, Mac copies re-hashed). Partition + support files here (read-only); **the four raw CSVs (586 MB) are on ada only**: `/home2/sukhraj.singh/apt-ids-data/unsw_nb15/`. `docs/evidence/unsw_nb15_integrity.py` exit 0 on both hosts (`--host mac`, `--host ada --base DIR`); sidecars `results/logs/unsw_nb15_integrity_{mac,ada}_*.json`; provenance `docs/evidence/provenance/unsw_nb15.json`. Licence: academic use, no redistribution grant, cite 5 papers (README) |

## Next task

Session "UNSW-NB15 loader and pre-registered checks (M2b)" (the planner supplies the prompt). Pre-register (commit before running) checks
of the following, then run them; do not look at class counts before the commit:

- **Paper target** `[PDF-CHECKED]`, Table 6 (no total printed; sum 80,960): Generic 39,496; Normal 19,488;
  Exploits 16,187; DoS 1,791; Fuzzers 1,731; Reconnaissance 1,703; Analysis 564. Backdoor, Shellcode,
  Worms absent. Table 2 has no UNSW row. Hybrid-test-matrix constraint: n in [42,601, 42,603] after
  cleaning, test prevalence .555 (Q4).
- **File sets (session 11, total counts only):** training-set 175,341 rows; testing-set 82,332; their sum
  257,673; four raw CSVs 2,540,047 lines (2,540,044 after removing one repeated boundary line at each of
  the three joins). **None equals 80,960**; only the testing-set is near (+1,372, +1.7%). So Table 6 is a
  subsample or a processed view of some file set; which one is what M2b must test (e.g. per-file
  sampling of the four raw CSVs, as for NSL-KDD; a fraction of the training-set; the testing-set after
  cleaning). Distributions have NOT been computed.
- Loader facts to respect: partition files have a header and 45 columns (`id`, 42 features, `attack_cat`,
  `label`), BOM, CRLF; raw CSVs have no header, 49 columns, file 1 has a BOM, `NUSW-NB15_features.csv`
  names the columns and is cp1252. The raw CSVs are on ada: loader tests that need them run there
  (or the planner decides to copy them; Mac has 6.4 GiB free).
- Loader contract is settled (Q6 closed, DEV-18 Am. 2): return S0 with `source_file`, `metadata_columns`, no sampling in `load()`; pre-register BOTH rounding rules (half_up, half_even) for any sampling hypothesis.

Working ada host (acquisition is fast there, slow from the Mac): `ssh -o BatchMode=yes
-o ConnectTimeout=15 sukhraj.singh@ada-gw1.iiit.ac.in`. Ada files quota 3000 (554 used at session 11 start,
~20 more now); space quota 25000M (~340 MB used by UNSW data). In zsh write `${H}:path` for scp targets.

## Blockers

- **CIC-IDS2017 cannot be acquired by a session**: its official "Download this dataset" link is a
  registration form (name, e-mail, organisation, job title, country); rule 5(c) applies. Owner decision
  needed before M2c (options: owner registers and supplies the files; or a rule 6 route from public
  mirrors; recommended default: owner registers once, downloads `MachineLearningCSV.zip`, puts it on ada).
  Not blocking M2b.

### Official pages observed 2026-10-01 (session 11, nothing downloaded)

| Dataset | Page | Availability | Mechanism | Licence | Wayback |
|---|---|---|---|---|---|
| CIC-IDS2017 | unb.ca/cic/datasets/ids-2017.html live | **gated** (registration form at cicresearch.ca) | form, then unobserved | "publicly available for researchers", cite ICISSP 2018 paper | page yes (2017-12 .. 2026-09) |
| CSE-CIC-IDS2018 | unb.ca/cic/datasets/ids-2018.html live | **live, ungated** | `aws s3 sync --no-sign-request s3://cse-cic-ids2018/`; unauthenticated listing works: 10 processed CSVs, 6.41 GiB | redistribute/mirror allowed with citation + link to AWS page | page yes (2018-09 .. 2026-07) |

## Open questions

| # | Question | Blocks | Resolve by |
|---|---|---|---|
| Q1 | CIC-IDS2017 `frac`: leading hypothesis **0.02** (6 classes match via `[EXTERNAL]` counts, 9 `[RECALLED]`). NSL-KDD part **closed**: Table 5 is reproduced exactly by per-file round-half-up(0.4 n) summed over Train+ and Test+ (session 10, E1 EXACT `[VERIFIED-DATA]`); the rule is POST-HOC (derived after the global test missed by 1 in two classes) and is confirmed only when CIC-IDS2017's per-day files are tested at M2c with scope = per file against scope = global (DEV-16 Amendment 3) | M2 exit | CIC-IDS2017 at M2c |
| Q2 | Does imblearn's default `SMOTETomek`, run on the **cleaned** CSE counts (S2, not Table 3), give two equal classes near 25,971? Equal is now `[VERIFIED]` on synthetic data; the exact count is unknown | M3 exit | measured once `balance/smote_tomek.py` exists |
| Q3 | Is a from-scratch CNN/ANN/MLP (DEV-05) acceptable as "reasonable defaults", or does it need its own justification section? | M6 design, M8 report | ask the user/instructor before M6 |
| Q4 | NSL-KDD (.463) and UNSW-NB15 (.555) test prevalence is >= 9 sigma off 0.5. `[HYPOTHESIS]` **H-nobalance** (final `n` = deduplicated size, no balancing): **REFUTED for NSL-KDD** (D3 session 9, E3 session 10: per-file pipeline gives n = 59,406 / 59,292-59,330, share .48, vs n 57,771-57,773, share .463; gap +1,519 to +1,633 rows, +.017 share). **UNSW part still open** (n in [42,601, 42,603]; file sets now known, see Next task). New open `[HYPOTHESIS]` **H-ST**: the NSL residual is produced by SMOTETomek on the Table 5 sample; test at M3 once `balance`/`preprocess` exist, pre-registered, no earlier | M2b for UNSW, M3 for H-ST | UNSW test at M2b; H-ST at M3 |
| Q5 | Which `combo` version did the paper use? (0.1.3 source was read; the paper gives none) | M5 | re-verify `predict()` semantics at M5 |

## Carried debt

- `make lint` covers only `src` and `tests`, not `docs/evidence/` (e.g. unsw_nb15_integrity.py has ruff line-length findings). Evidence scripts are read-only by default (`--write-sidecar`); the two frozen pre-registered NSL-KDD scripts `data_nsl_kdd.py` / `data_nsl_kdd_perfile.py` are exempt (their SHA-256s are recorded in committed sidecars, so they cannot be edited) and always write their sidecar.
- Run-log writer and `environment_info()` (library versions per run, promised by EXPERIMENTS.md)
  are not built; add at M2/M7.
- Unfixed noise: shap emits `PendingDeprecationWarning`s on import (matplotlib colormap API); harmless.

## Risks

| Risk | Impact | Mitigation |
|---|---|---|
| CIC-IDS2017/NSL-KDD/UNSW sampling is only a hypothesis (DEV-03/10/16, Q1/Q4) | `paper_mode` numbers for those datasets may not land on Tables 8-10 | `docs/EXPERIMENTS.md` reports achieved-vs-paper counts; CSE Table 3 is the only exact-match target |
| No seed/version anywhere in the paper | exact-number claims beyond trend and ranking are unfounded | stated as a ceiling in CLAUDE.md §4b and `docs/EXPERIMENTS.md` |
| Remaining `[RECALLED]` facts are dataset class counts and the NSL-KDD 40% figure | a wrong recollection would propagate | tagged in place; verify at M2 against the real files |
| `constraints.txt` is a macOS arm64 / Python 3.14 resolution | may not install elsewhere unchanged | header records the platform; regenerate per platform and note it |

---

## Maintenance rule

This file is **replaced, not appended.** At session end:

1. Rewrite the tables above so they describe reality *now*.
2. Delete anything resolved. A closed question leaves this file entirely — its reasoning lives in
   the session log that closed it.
3. Do not paste benchmark output here. One aggregate number max; details go to `RESULTS.md`.
4. Do not paste narrative here. Narrative goes to `sessions/`.
5. If you are about to add a fifth row to a table that already has ten, something is being
   tracked at the wrong granularity — move it to `docs/ROADMAP.md`.

**Why the cap exists:** we run one session per task, so this file is read at the start of *every*
session. A 200-line file costs seconds. Left to grow it becomes a few thousand lines of
mostly-resolved history, gets skimmed instead of read, and stops working precisely when the
project is complex enough to need it. Pruning it is part of the task, not cleanup after the task.

## Boundaries with other docs

| File | Holds | Volatility |
|---|---|---|
| `PROJECT_STATE.md` | what is true right now | rewritten every session |
| `docs/ROADMAP.md` | the plan, M0–M11, checkboxes | ticked, rarely restructured |
| `RESULTS.md` | every benchmark ever run, one line each | append-only |
| `sessions/` | what happened in each session | append-only, one file per session |
| `docs/DEVIATIONS.md` | departures from the paper | append-only (amendments added under the original) |
| `docs/PAPER_NOTES.md` | the GAP/FLAW/FINDING inventory | stable; findings filled in as measured |
| `CLAUDE.md` | how to work here | near-stable |

If a fact could go in two of these, it goes in exactly one — the leftmost row that fits.
