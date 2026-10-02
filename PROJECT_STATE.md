# Project State

> **Current truth only.** Not a history. History lives in `sessions/` and `RESULTS.md`.
> **Hard cap: 200 lines.** If this file exceeds it, the fix is to *delete resolved content*,
> not to add a summary. See the maintenance rule at the bottom.

**Last updated:** 2026-10-02 · **Milestone:** M1 done; M2a done (NSL-KDD, sessions 9-10); M2b done (UNSW-NB15 acquired s11, loader + checks D0-D2 s13); M2c done (CIC-IDS2017 acquired s14, loader + checks D0-D3 s15); M2d done (CSE-CIC-IDS2018 acquired s16, streaming loader + checks D0-D3 s17); loader contract Q6 closed (s12); UNSW raw-blank addendum s18 (Q9 = none, Q7 characterised, Q10 decided) · **Sessions completed:** 18

---

## One-line status

M0 docs are done and the M1 skeleton exists: `make setup`, `make test`, `make lint` work;
`src/apt_ids/util/` (config, logging, seeding, serialization) is implemented and tested; versions
are pinned in `constraints.txt` (resolved versions: see the session-04 file). Two library
behaviours the docs only recalled are now `[VERIFIED]` by `tests/unit/test_library_assumptions.py`.
NSL-KDD raw files are acquired and `[VERIFIED-DATA]` (session 8); its loader, the stratified sampler
and pre-registered data checks D0-D3 exist and ran (session 9); a post-hoc per-file sampling rule
reproduces Table 5 exactly (session 10) and its pre-registered replication on CIC-IDS2017 **held** (session 15:
Table 4 is reproduced exactly by per-file f = 0.02; global scope misses by one Benign row; recalled counts
confirmed 46/46). UNSW-NB15 was acquired from its official, ungated host (session 11); its loader (partition and raw
sources) and pre-registered checks D0-D2 exist and ran (session 13): the recalled class counts are
confirmed, Table 6 is **not reproduced** by any rule in the fixed family, and H-nobalance is refuted for
UNSW as it was for NSL-KDD. CSE-CIC-IDS2018's ten processed CSVs were acquired from the official public S3 bucket (session 16); its streaming loader and
pre-registered checks ran in session 17: Table 3 is **reproduced exactly** at S1 by all four rules (both scopes, both roundings;
the data cannot discriminate the scopes), Table 2 matches in 31/31 cells, and the 59 repeated header lines explain the whole gap
between the Table 2 sum and the data rows. The UNSW raw-blank addendum (session 18) is negative: neither blank policy (fill 0 or keep NaN) times
any of the four M2b keys reproduces Table 6 (8/8 cells NOT-EXACT, about 2.0 million rows each); the drop rule removes no row under either policy.
`.git` is verified intact (fsck clean, no lock
files); `CLAUDE.md` §2b now holds the owner's working agreement (scoped prompts, read-only planning
chats, no workarounds, record anomalies first, decision rights, data provenance rule) and §4 step 4 requires a tree/lock check recorded
at every session start.

## What the docs say that is easy to miss (read `docs/DEVIATIONS.md` amendments)

- **DEV-09 / DEV-15:** the paper's hybrid is combo's *hard-label* mean thresholded at 0.5 (an OR
  for two estimators) `[SOURCE-READ]`, and its "AUC" is `(TPR+TNR)/2` on hard labels
  `[PAPER-ARITHMETIC]`. `paper_mode` default = OR; soft voting is a variant. We implement the OR
  ourselves at M5 (no `combo` dependency).
- **DEV-06 / DEV-07:** CNN/ANN/MLP rows are internally impossible; a second Eq. 4 error (UNSW KNN).
- **DEV-02/03/10/16:** CSE Table 3 is exactly `round(0.002 x class total)` and equally the per-file sum `[VERIFIED-DATA]` (session 17, DEV-16 Am. 5);
  CIC-IDS2017 Table 4 = per-file `round(0.02 n_{file,c})` summed over the eight day files, **exact**
  `[VERIFIED-DATA]` (the scopes differ in one Benign row: moderate evidence). NSL-KDD Table 5 = per-file
  round-half-up(0.4 n) summed over Train+ and Test+, **exact** `[VERIFIED-DATA]`, post-hoc, replicated (DEV-16 Am. 4).
  The sklearn `ceil(0.3 n)` rule behind DEV-10's n ranges is `[VERIFIED]`; that the paper used
  `train_test_split` is still an assumption.
- **DEV-14:** test sets are not all ~50/50 (NSL .463, UNSW .555); neither is explained by deduplication (Q4).
- **DEV-19 (+ Am. 1):** the raw set's blanks are confined to `ct_flw_http_mthd`, `ct_ftp_cmd`, `is_ftp_login` (1.35-1.43 M rows each; raw file 1 has none, files 3 and 4 every row) and `attack_cat` (= Normal). UNSW-NB15 has two sources (`DatasetConfig.source` = `"partition"` | `"raw"`, required); raw has
  3 boundary-repeat rows dropped, 5 column aliases, blank numeric cells, hex ports; `attack_category` has ten
  names (`Backdoors` -> `Backdoor`, whitespace stripped).
- **DEV-21 (+ Am. 1, Q10 decided):** both `Fwd Header Length` columns stay in S0; the Pearson > 0.90 filter must leave exactly one (M3 test required). CIC-IDS2017 headers are stripped of one leading space only; `Fwd Header Length` is repeated in the
  files (second column becomes `Fwd Header Length.1`, Q10); three web-attack labels hold U+FFFD (mapped to
  Table 4's `Web Attack-...` names); all 78 features are float64; 2,867 rows hold NaN/inf (Flow Bytes/s, Flow Packets/s).
- **DEV-22 / DEV-18 Am. 3:** CSE-CIC-IDS2018 is streamed (`iter_source_chunks`, `chunk_source`; `load()` refuses above
  `DatasetConfig.max_memory_gib` = 6.0, the full set is ~21 GiB); S0 = the 80 columns common to all files (the 02-20 file's four
  identifier columns are not loaded), 59 repeated header lines dropped, `Timestamp` a string metadata column, 15 canonical classes in
  Table 3's naming. All cells are drawn by `select_cell_positions` (this changed which rows `within=` picks, never counts; earlier
  seed-dependent sidecars are records of the old draw: never re-run `data_cic_ids2017.py --write-sidecar`). Streaming samplers
  equal `stratified_sample` row for row.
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
| `src/apt_ids/data/` | NSL-KDD (M2a) and UNSW-NB15 (M2b) done; contract settled (session 12) | `LoadedDataset` (+`raw_label_column`, `metadata_columns`, `feature_columns()`), `LoaderError`, `stratified_sample(..., within=, rounding=)`, `nsl_kdd.load`, `unsw_nb15.load` / `read_raw` / `load_raw` (S0 only, `source_file` metadata; DEV-18 Am. 2, DEV-19). `DatasetConfig.source` added (golden config hash migrated, `tests/unit/test_serialization.py`). `cic_ids2017.load` (M2c, DEV-21; S0 only, `raw_dir/MachineLearningCVE/`). `cic_ids2018` (M2d, DEV-22): streaming `iter_source_chunks` / `chunk_source`, guarded `load`; `sampling.py` also has `select_cell_positions` and the streaming samplers. Loaders never sample: callers apply `stratified_sample(within="source_file")` |
| `docs/evidence/data_nsl_kdd.py` | done, ran once | D0-D3 pre-registered in commit 14cffb7, sidecar `results/logs/data_nsl_kdd_9a5aae96ebc45771.json`; 107 unit tests + 2 `data`-marked tests (structure; Table 5 via `within="source_file"`), in `tests/integration/`, run with `pytest tests/integration -m data` |
| `docs/evidence/data_nsl_kdd_perfile.py` | done, ran once | E1-E3 pre-registered in commit 7cedbdf, sidecar `results/logs/data_nsl_kdd_perfile_ed44a12351a2742b.json`; E1 EXACT (post-hoc rule) |
| `docs/evidence/data_cic_ids2017.py` | done, ran once | D0-D3 pre-registered in commit d9a38c0, sidecar `results/logs/data_cic_ids2017_b13971f0deee8c64.json` (Mac, 40 s, peak RSS 1.5 GB); D0 46/46 cells equal, D1 per-file EXACT / global NOT-EXACT, D2 f = 0.02 unique, D3 baselines. 162 unit tests + 5 `data`-marked tests (`tests/integration/`, structure only) |
| `docs/evidence/data_cse_cic_ids2018.py` | done, ran once | D0-D3 pre-registered in commit 5834ea8, sidecar `results/logs/data_cse_cic_ids2018_7e468b110b270cf6.json` (Mac, 218 s, peak RSS 1.16 GiB); D0 31/31 cells equal Table 2, D1 all four rules EXACT, D2 f = 0.002 unique, D3 baselines. 323 tests in all (`make test`, incl. 8 `data`-marked) |
| `docs/evidence/data_unsw_nb15.py` | done, ran once | D0-D2 pre-registered in commit a5369c9, sidecar `results/logs/data_unsw_nb15_87aca3c544ef6aad.json` (Mac); D0 30/30 cells equal, D1 NOT-FOUND, D2 REFUTED (DEV-10 Am. 3). 142 unit tests + 4 `data`-marked tests (`tests/integration/`, structure only) |
| `data/raw/cic_ids2017/` | acquired `[VERIFIED-DATA]` (session 14) | `_source/MachineLearningCSV.zip` + 8 CSVs in `MachineLearningCVE/`, read-only, git-ignored; origin_status official-gated, one source, no publisher checksum. `docs/evidence/cic_ids2017_integrity.py` exit 0 (sidecar `results/logs/cic_ids2017_integrity_1581bc0c97259e7a.json`): all hashes/structure OK, 2,830,743 data rows = recalled, all utf-8, one identical 79-column header. Mac only (ada has no copy). Loader reads it (s15) |
| Every other `src/apt_ids/*` package | **not started** | empty packages; M2b-M7 per `docs/ROADMAP.md` |
| `data/raw/cse_cic_ids2018/` | acquired `[VERIFIED-DATA]` (session 16) | 10 processed daily CSVs (6,886,649,507 B), read-only, git-ignored, on **both** the Mac (`data/raw/cse_cic_ids2018/`, 6.7 GiB free after) and ada (`~/apt-ids-data/cse_cic_ids2018/`). origin_status official-live (anonymous S3, one source); per-file S3 multipart ETag recomputed = listing (10/10), Mac and ada SHA-256 manifests identical. `docs/evidence/cse_cic_ids2018_integrity.py` exit 0 (`--host mac`, `--host ada`; sidecars `results/logs/cse_cic_ids2018_integrity_{mac,ada}_db9f02f335fa231f.json`). 16,233,002 records = paper Table 2 sum **only if** the 59 repeated header lines are counted (data rows 16,232,943). See DEV-notes below |
| `data/raw/nsl_kdd/` | acquired `[VERIFIED-DATA]` | 4 `.txt` files, read-only; `docs/evidence/nsl_kdd_integrity.py` exit 0 (sidecar `results/logs/nsl_kdd_integrity_0e9e90d54ec8d71d.json`). `[VERIFIED-DATA]` class counts (session 9) equal the recalled ones. origin_status MIXED: Test+, Test-21, Train+_20Percent official-archived (Wayback of nsl.cs.unb.ca) + 4-5 GitHub copies; **Train+ mirror-corroborated only** (5 identical GitHub copies). Official 2019 `NSL-KDD.zip` never archived. Recalled line counts 125,973 / 22,544 **matched** (no recalled_mismatch). |
| `data/raw/unsw_nb15/` | acquired `[VERIFIED-DATA]` | official-live (anonymous SharePoint share linked from the official page). All 11 files are now on the Mac (the 4 raw CSVs were copied in session 13, SHA-256 equal to the provenance record; Mac free disk then 2.9 GiB) **and** on ada `/home2/sukhraj.singh/apt-ids-data/unsw_nb15/`. `docs/evidence/unsw_nb15_integrity.py` exit 0 (`--host mac`, `--host ada --base DIR`). Licence: academic use, no redistribution grant, cite 5 papers (README) |

## Next task

**M3: `preprocess/` + `balance/` + `split/`**, including the pre-registered H-ST test with the real SMOTETomek (Q2, Q4) and the required Q10 test
(ROADMAP M3). It needs the planner's answers to **Q8** (UNSW source for `paper_mode`; evidence table below) and the **Q7 modelling choice**
(drop, or encode, the six UNSW raw identifier columns in preprocess; all six are fully characterised, see Q7). All four loaders and their S1 checks
are done; the UNSW raw-blank addendum is done.
Working ada host: `ssh -o BatchMode=yes -o ConnectTimeout=15 sukhraj.singh@ada-gw1.iiit.ac.in`; files quota 3000,
space quota 25000M. In zsh write `${H}:path` for scp targets. Mac to ada: plain scp ~170-300 KB/s, but `ssh -C`/`rsync` over
`ssh -C` reached ~5-10 MB/s on CSV (session 16). Mac free disk 7.7 GiB. The full CSE-CIC-IDS2018 pass runs fine on the Mac
(label pass 30 s, full-column pass about 2.5 min, peak RSS 1.2 GiB): ada is not needed.

## Blockers

None.

### Official pages observed 2026-10-01 (session 11, nothing downloaded)

| Dataset | Page | Availability | Mechanism | Licence | Wayback |
|---|---|---|---|---|---|
| CIC-IDS2017 | unb.ca/cic/datasets/ids-2017.html live | **gated** (registration; owner registered, session 14) | download.php answers 403 without the registered session | "publicly available for researchers", cite ICISSP 2018 paper | page yes (2017-12 .. 2026-09) |
| CSE-CIC-IDS2018 | unb.ca/cic/datasets/ids-2018.html live | **live, ungated; acquired session 16** | `s3://cse-cic-ids2018/` anonymous (HTTPS works; no aws CLI needed): 10 processed CSVs, 6.41 GiB | redistribute/mirror allowed with citation + link to registry.opendata.aws/cse-cic-ids2018 | page yes (2018-09 .. 2026-07) |

## Open questions

| # | Question | Blocks | Resolve by |
|---|---|---|---|
| Q2 | Does imblearn's default `SMOTETomek`, run on the **cleaned** CSE counts (S2, not Table 3), give two equal classes near 25,971? Equal is now `[VERIFIED]` on synthetic data; the exact count is unknown | M3 exit | measured once `balance/smote_tomek.py` exists |
| Q3 | Is a from-scratch CNN/ANN/MLP (DEV-05) acceptable as "reasonable defaults", or does it need its own justification section? | M6 design, M8 report | ask the user/instructor before M6 |
| Q4 | NSL-KDD (.463) and UNSW-NB15 (.555) test prevalence is >= 9 sigma off 0.5. `[HYPOTHESIS]` H-nobalance (final `n` = deduplicated size, no balancing) is **REFUTED for NSL-KDD** (sessions 9-10: n 59,292-59,406, share .48) **and for UNSW-NB15** (session 13, D2: 24 pipelines over the partition and raw sets, n 53,456 to 1.09M vs target 42,601-42,603, shares .01-.68 vs .555; DEV-10 Am. 3). The prevalence anomaly is unexplained. Open `[HYPOTHESIS]` **H-ST**: the residual is produced by SMOTETomek on the sampled set; test at M3, pre-registered, no earlier. CIC-IDS2017 arithmetic (session 15, D3; target n in [89,051, 89,053], prevalence .50221): S1 n = 56,614 (share .1970); clean-then-sample n = 50,416, 2 x Benign = 83,802; sample-then-clean (seeds 0-19) n = 54,746-54,914, 2 x Benign = 89,418-89,626, i.e. 365-573 rows above the window. Unexplained, not tested. CSE-CIC-IDS2018 (session 17, D3, seeds 0-19; target n in [51,941, 51,943], prevalence .498): sample-then-clean n = 30,612-30,698 (Benign 26,094-26,193, attack 4,485-4,534, Fig 7 reading about 26.4k / 4.6k), 2 x Benign = 52,188-52,386, i.e. 245-445 above the window; unexplained, not tested | M3 for H-ST | H-ST at M3 |
| Q5 | Which `combo` version did the paper use? (0.1.3 source was read; the paper gives none) | M5 | re-verify `predict()` semantics at M5 |
| Q7 | UNSW raw identifier columns (`srcip, sport, dstip, dsport, stime, ltime`): drop or encode in `preprocess/`? Evidence closed (session 18, R0): `srcip` 43 / `dstip` 47 distinct IPv4, `sport` / `dsport` 64.6k distinct (6 / 297 hex, 2 / 7 `-`, rest decimal), `stime` / `ltime` 85k distinct finite numbers, none blank; they stay ordinary S0 columns; K1/K2 include them, K3/K4 do not. Only the modelling choice remains (shortcut risk, cf. DEV-08); the partition source has none | `preprocess/` | planner, with Q8, before M3 |
| Q8 | Which UNSW source should `paper_mode` use, `partition` or `raw`? Evidence table below | M3 | planner |

### Q8 evidence (UNSW source for `paper_mode`; no decision taken, `[VERIFIED-DATA]`, sessions 13 and 18)

| Candidate | Rows (S0) | Attack share | D0 recalled counts | D1 Table 6 (closest miss, info only) | D2 n / share vs F4 (42,601-42,603 / .5547) | R1 (Table 6) | R2 |
|---|---|---|---|---|---|---|---|
| partition train (C1) | 175,341 | .6806 | 10/10 equal | NOT-FOUND; max abs 14,920 (f .6144) | A0 172,332; dedupe 99,317-99,663 (share .478); out | n/a (no raw blanks) | n/a |
| partition test (C2) | 82,332 | .5506 | 10/10 equal | NOT-FOUND; A0 max abs 20,625 | A0 81,327 (.545); dedupe 53,456-53,475 (.360); out | n/a | n/a |
| partition both (C3) | 257,673 | .6391 | (sum of C1, C2) | NOT-FOUND; max abs 16,633 (per-file f .3884) | A0 253,659; dedupe 151,484-152,141 (.436); out | n/a | n/a |
| raw, NaN-drop (C4, M2b) | 2,540,044 | .1265 | 10/10 equal | NOT-FOUND; max abs 39,083 (f .0549) | drops 1,452,842 rows; n 1.01-1.09 M, share .011-.020; out | n/a | n/a |
| raw, P_fill0 / P_keep x K1-K4 | 2,540,044 (0 rows dropped; 2,536,030 in CAT7) | .0424 (K1/K2), .0378 / .0379 (K3/K4) after dedupe | same as above | not part of D1 | not part of D2 | **NOT-EXACT 8/8**; total 2.01-2.05 M, max class dev 1.9 M (Normal) | n 2.01-2.05 M, out of window and tolerance |

Table 6 has Generic > Normal (39,496 / 19,488); only the partition files' class mix is of that order (train Generic 40,000, Normal 56,000).
Raw is 87% Normal and 57% blank-sparse, and the blanks follow the file (file 1 none, files 3-4 all). Neither source matches Table 6 or F4.

## Carried debt

- `make lint` covers only `src` and `tests`, not `docs/evidence/` (e.g. unsw_nb15_integrity.py has ruff line-length findings). Evidence scripts are read-only by default (`--write-sidecar`); the three frozen pre-registered scripts `data_nsl_kdd.py` / `data_nsl_kdd_perfile.py` / `data_unsw_nb15.py` are exempt (their SHA-256s are recorded in committed sidecars, so they cannot be edited) and always write their sidecar.
- Run-log writer and `environment_info()` (library versions per run, promised by EXPERIMENTS.md)
  are not built; add at M2/M7.
- Unfixed noise: shap emits `PendingDeprecationWarning`s on import (matplotlib colormap API); harmless.

## Risks

| Risk | Impact | Mitigation |
|---|---|---|
| NSL-KDD/UNSW post-sampling sizes and prevalence unexplained (DEV-10, Q4); CIC-IDS2017 Table 4 reproduced but its balanced n is not | `paper_mode` numbers may not land on Tables 8-10 | `docs/EXPERIMENTS.md` reports achieved-vs-paper counts; CSE Table 3 is the only exact-match target |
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
