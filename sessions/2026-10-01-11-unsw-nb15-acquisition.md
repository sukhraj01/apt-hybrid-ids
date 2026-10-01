# Session 2026-10-01-11 — Acquire UNSW-NB15 under §2b rules 5 and 6; observe the other two datasets' official pages

**Milestone:** M2 prerequisite (data acquisition) · **Files read at start:** CLAUDE.md, PROJECT_STATE.md, sessions/-08-, README Datasets, docs/PAPER_NOTES.md (UNSW rows), docs/paper PDF (UNSW description, Table 6) · **Duration:** one session

---

## Brief *(written before any work)*

**Task:** Acquire UNSW-NB15 (partition files, four raw CSVs, support files) from its official host (or by §2b rule 6 if gated/withdrawn), record provenance and integrity, and observe, without downloading, the official pages of CIC-IDS2017 and CSE-CIC-IDS2018.

**Exit condition:** `data/raw/unsw_nb15/` holds the accepted files (read-only, git-ignored; the four big CSVs may live on ada only, with path/size/hash recorded); `docs/evidence/provenance/unsw_nb15.json` and `docs/evidence/unsw_nb15_integrity.py` exist and the script exits 0 with a sidecar in `results/logs/`; row totals of each candidate file set are compared with Table 6's total (total-count comparison only); README Datasets, PROJECT_STATE.md and this file updated with the PART 4 observation table; `make lint && make test` run; one commit, no dataset bytes. Or a recorded STOP under rule 5.

**Out of scope:** credentials/accounts/click-throughs, `~/.ssh`, executing downloaded content, downloading CIC-IDS2017 / CSE-CIC-IDS2018 data (listing/observation only), class or attack_cat distributions (next session's pre-registered checks), src/ tests/ configs/ RESULTS.md, DEVIATIONS.md unless something departs from the paper.

**Prior context needed:** sessions/-08- (acquisition pattern, ada host), CLAUDE.md §2/§2b.

---

## Prompts *(verbatim, in order, no summarizing)*

```
1.
SESSION (next free NN in sessions/; count in PROJECT_STATE +1) — Acquire UNSW-NB15 under §2b rules 5 and 6; observe the other two datasets' official pages

AUTHORITY: CLAUDE.md §2 and §2b (rule 5 decision rights, rule 6 data provenance rule). The user does
not download data himself. You choose the machine: this Mac, or ada via `ssh -o BatchMode=yes` (use the
working host recorded in the last acquisition session file; ada's files quota was 3000/3200, so avoid
unpacking many small files there). Public web, public repos and the Internet Archive are fine.
Headless-browser tooling installed outside the repo is allowed if a public share link needs JavaScript.
Not allowed: credentials or accounts of any kind (Kaggle etc. are therefore out), accepting a
registration/licence click-through, executing anything downloaded, touching ~/.ssh, committing data.
Everything else is your call. Log small decisions. Stop only for the rule 5 categories.

START: read CLAUDE.md, PROJECT_STATE.md, the newest two session files (especially the NSL-KDD acquisition
one), README Datasets section, docs/EXPERIMENTS.md and docs/PAPER_NOTES.md (UNSW rows), the PDF's
UNSW-NB15 description, Table 2 row and Table 6 in docs/paper/. Pre-flight as usual (no git process, no
locks, clean tree, newest commit from the previous session). Create the session file, write the Brief
first, log THIS prompt verbatim.

PART 1 — WHAT THE PAPER USED (reading, no data yet)
From the PDF: copy the UNSW-NB15 Table 2 row and ALL of Table 6 (per-category counts and totals) into
the session file with [PDF-CHECKED], plus any sentence stating which UNSW-NB15 files or partitions were
used. Know the two candidate file sets: the four raw CSVs (UNSW-NB15_1..4.csv, about 2.54M rows, no
header, with NUSW-NB15_features.csv and the ground-truth/list-of-events files), and the partition files
UNSW_NB15_training-set.csv (175,341 rows) and UNSW_NB15_testing-set.csv (82,332 rows). These are
[RECALLED]; the data will confirm or correct them.

PART 2 — OFFICIAL SOURCE
Read the official page (https://research.unsw.edu.au/projects/unsw-nb15-dataset). Record: the download
link(s) and hosting service, the licence/terms text and the required citation (verbatim), and whether
registration, login or a click-through stands in front of the download. If one does, rule 5(c) applies:
stop, but first try the Internet Archive and rule 6 sources. If the official host is available, fetch from
it. If a public share link needs JavaScript, use headless-browser tooling. If it is withdrawn or
gated, follow rule 6: at least two independent byte-identical copies, structural checks, licence
recorded, archived official file included if the Archive holds it. Record every candidate, accepted or
rejected, and why.

PART 3 — ACQUIRE, VERIFY, RECORD
- Acquire the partition files, the four raw CSVs and the support files (features, ground truth, list of
  events). If the Mac has less than 10 GB free, keep the four big CSVs on ada only (record path, size,
  hash) and bring the partition files and support files here.
- data/raw/unsw_nb15/ (gitignored), chmod a-w, `git check-ignore -v` proof. Hash on both ends if
  you transferred.
- docs/evidence/provenance/unsw_nb15.json (same structure as nsl_kdd.json; values copied from commands
  you ran). docs/evidence/unsw_nb15_integrity.py: stdlib only, same conventions as nsl_kdd_integrity.py:
  existence, size, SHA-256; for each CSV the field count per line (and header present or not); line counts.
  Do NOT compute class or attack_cat distributions; those belong to the pre-registered checks of the next
  session. Sidecar in results/logs/. Run it; exit 0 required.
- Compare ROW TOTALS only (not distributions) of each candidate file set with Table 6's total and
  Table 2's UNSW count, and record which set, if any, the paper's totals are consistent with. State
  explicitly that this is a total-count comparison.

PART 4 — OBSERVATION ONLY (no downloads)
For CIC-IDS2017 and CSE-CIC-IDS2018: fetch the official pages, record availability (live, withdrawn or
gated), the download mechanism, the licence/citation text, file names and sizes if listed, and whether
the Internet Archive holds the pages. For CSE-CIC-IDS2018 also record whether the public S3 bucket
listing is reachable without credentials (listing only; do not download). Put a short table in the
session file and PROJECT_STATE.

PART 5 — DOCS AND COMMIT
README Datasets section: mark UNSW-NB15 acquired (cite per the page, copy the citation verbatim) and
update the other two datasets' status lines from PART 4. PROJECT_STATE.md rewrite (under 200 lines,
Sessions +1): data layer, the open check results, and the next task: "UNSW-NB15 loader and pre-registered
checks (M2b)" with Table 6 and the file set the paper's totals point to. DEVIATIONS only if something
departs from the paper. Add [VERIFIED-DATA] usage consistent with the existing definition. Finish the
session file, including the list of decisions you made on your own. `make lint && make test`. One commit,
explicit paths, tree clean, nothing under data/ staged, attribution lines per the harness.

FINAL REPORT (max 30 lines): Table 6 exactly as printed in the paper with its total; which files were
acquired, source, origin_status, sha256 of each file; row counts per file; which candidate set the paper's
totals are consistent with; licence and citation; the PART 4 table for the other two datasets; ada quota or
disk notes; commit hash; tree state; decisions made on your own; anything unexpected. No recap of steps.
```

---

## Start-of-session checks (recorded BEFORE any change)

- `git --no-optional-locks status --porcelain`: empty (0 lines). `ls .git | grep -i lock`: empty. No git process (`pgrep -a git` empty; `ps | grep git` matched only the grep/ugrep shell wrappers of this harness).
- Newest commit: b19192b (session 10). `data/raw/unsw_nb15`: absent. `PROJECT_STATE.md`: 132 lines, "Sessions completed: 10", so this is session 11.
- The harness's initial gitStatus snapshot showed `M results/logs/nsl_kdd_integrity_0e9e90d54ec8d71d.json`; the tree is clean now and HEAD is newer than the snapshot (commits 14cffb7..b19192b), so the snapshot was stale rather than the tree dirty.
- Mac free disk: 6.5 GiB (97% used) < 10 GB, so per the prompt the four big raw CSVs stay on ada only.
- Ada (ada-gw1, BatchMode ssh works): quota 25000M space (3.6 MB used), files 554/3000 (hard 3200). `$HOME` holds only my own earlier work dirs.

## Part 1 — what the paper used `[PDF-CHECKED]`

**Table 2 has no UNSW-NB15 row** `[PDF-CHECKED]`: Table 2 in the PDF is "Details of dataset CSE-CIC-IDS2018" (ten per-day CSV files, features and records per file). The prompt's "Table 2's UNSW count" therefore does not exist; the only UNSW count in the paper is Table 6.

**Table 6 as printed** (p. 9 of 27, "Dataset records for UNSW-NB15 dataset", header "Attack type | Total instance"; no total row is printed) `[PDF-CHECKED]`:

| Attack type | Total instance |
|---|---|
| Generic | 39,496 |
| Normal | 19,488 |
| Exploits | 16,187 |
| DoS | 1791 |
| Fuzzers | 1731 |
| Reconnaissance | 1703 |
| Analysis | 564 |

Sum of the seven printed rows = **80,960** (`[PAPER-ARITHMETIC]`: 39,496 + 19,488 + 16,187 + 1,791 + 1,731 + 1,703 + 564; asserted in the integrity script). The table lists seven categories; Backdoor, Shellcode and Worms (which the §3 description names among the nine attack types) are absent.

**Sentences about files/partitions** `[PDF-CHECKED]`: none. §3 (UNSW-NB15 bullet) says only "The Argus and Bro-IDS tools are utilized to produce 49 features with the class label, and twelve methods are built." and §3.2 says the "Table 4-6" details apply to the other datasets; no sentence names UNSW_NB15_training-set.csv, _testing-set.csv or the four raw CSVs.

Candidate file sets (`[RECALLED]`, now settled by the data below): raw four CSVs; partition files (175,341 and 82,332 rows).

## Part 2 — official source `[VERIFIED-DATA]` for the facts below (page fetched with curl, saved copy hashed in the provenance JSON)

- Page `https://research.unsw.edu.au/projects/unsw-nb15-dataset`: **live**, HTTP 200. Download text: "The UNSW-NB15 source files (pcap files, BRO files, Argus Files, CSV files and the reports) can be downloaded from HERE." HERE = an anonymous **Microsoft SharePoint / OneDrive share link** in a UNSW personal site (`unsw-my.sharepoint.com/:f:/g/personal/z5025758_ad_unsw_edu_au/EnuQ...`), the same page also links TON_IoT (not needed).
- **Gate:** none. The link answers 302 and sets an anonymous (tenant-anon) cookie; no registration, login, e-mail form or licence click-through. The folder listing is JavaScript-rendered; no headless browser was needed: the same anonymous SharePoint `RenderListDataAsStream` REST call the page makes returns the listing as JSON, and `_layouts/15/download.aspx?UniqueId=...` serves the bytes. Rule 5(c) does not apply.
- **Licence (verbatim):** "Free use of the UNSW-NB15 dataset for academic research purposes is hereby granted in perpetuity. Use for commercial purposes should be agreed by the authors. Nour Moustafa and Jill Slay have asserted their rights under the Copyright. To whom intend the use of the UNSW-NB15 dataset have to cite the above five papers." Redistribution is not granted (unlike NSL-KDD): data stays git-ignored. **Citation:** the five papers, verbatim in the README and in `required_citation` of the provenance JSON.
- Share contents: `ReadMe.pdf`; `CSV Files/` (UNSW-NB15_1..4.csv, `NUSW-NB15_features.csv`, `NUSW-NB15_GT.csv`, `UNSW-NB15_LIST_EVENTS.csv`, `The UNSW-NB15 description.pdf`, `Training and Testing Sets/` with the two partition files); `Reports/` (two PDFs, 74.7 MB, not fetched); `Argus Files/`, `BRO Files/`, `pcap files/` (not fetched). File names differ from the page text: the page says `UNSW-NB15_GT.csv` and `UNSW-NB15_features.csv`; the share has `NUSW-NB15_GT.csv` and `NUSW-NB15_features.csv`.
- Internet Archive: the official page has 200 captures 2021-08-31 .. 2026-09-09 (60 distinct days). The SharePoint share cannot be archived as files (CDX prefix query shows only redirect captures, two `Authenticate.aspx` 302s for the partition files). Not needed: the official host is live, so rule 6 is not triggered; no third-party copy (Kaggle etc.) was looked at.

## Part 3 — acquisition and verification

| File | Where | Size (B) | Lines (`wc -l`) | SHA-256 (first download on ada = second download = Mac copy) |
|---|---|---|---|---|
| UNSW-NB15_1.csv | ada only | 168,979,718 | 700,001 | 7d851bbeabd27894ce39c8e78835c73341fc946652fb7743b9eff193b55eb511 |
| UNSW-NB15_2.csv | ada only | 165,221,021 | 700,001 | 6130ad02873cc6069ae695cf2844f2e8c2e9a9a1b7532dd82ab8f202757cacf8 |
| UNSW-NB15_3.csv | ada only | 154,588,103 | 700,001 | ae990a96c3dfcd425ce2801aadb1727a34d5e0ae6d8215dbcdae60dedfaef640 |
| UNSW-NB15_4.csv | ada only | 97,588,754 | 440,044 | cdf563692d51d405541dd659ddcdad9fa01f001f05fe9fc4b67f00ca12fbc96a |
| UNSW_NB15_training-set.csv | both | 32,293,018 | 175,342 (header + 175,341) | bec7dd5ec88dc2a0ccc7a07879d338395ed7421750f675fd0339e07dfe0648fa |
| UNSW_NB15_testing-set.csv | both | 15,380,800 | 82,333 (header + 82,332) | 734fe6642edf758f7c94d7d9149426b49d202fe8e7bf0bef47392489c3c0a559 |
| NUSW-NB15_GT.csv | both | 86,426,111 | 188,914 (174,347 records; quoted newlines) | 6d27542cb6457db599e0a78274ac141fec0296531f00ac5569551a276c5ab1a8 |
| NUSW-NB15_features.csv | both | 4,044 | 50 | c55f19cceebb6360dc50f44f8a5f246ccefbcf8a6c604ac1ad46e643869cafce |
| UNSW-NB15_LIST_EVENTS.csv | both | 4,639 | 209 | 5b40f8128e2c87e691157c76debde04c328b0eb66bab97f1e7e17625f84497f2 |
| ReadMe.pdf | both | 38,849 | n/a | d32464d62346c12a7caa7b140d3c26cb9fd3f97898c3bddb49a8db5375ee6608 |
| The UNSW-NB15 description.pdf | both | 189,112 | n/a | 20784d87509db0185b5d816f01a4ea04e60be180798e2d38cabb500f6dd13999 |

- First download: ada, 2026-10-01T11:26:05Z to 11:28:48Z, 11 parallel curls, every size equals the SharePoint listing. Second download: ada, finished 11:33:03Z, fresh anonymous cookie, streamed straight into `sha256sum`, all 11 digests identical. The Mac got 7 files by `scp`; `shasum -a 256` there matches ada for all 7.
- Mac: `data/raw/unsw_nb15/` (`chmod a-w`), `git check-ignore -v` -> `.gitignore:16:data/raw/*`. Also under `_official_page/`: the saved page HTML and the four listing/manifest JSONs (git-ignored). Ada: `/home2/sukhraj.singh/apt-ids-data/unsw_nb15/` (`chmod a-w`, `sha256sum -c` OK for 11/11). Mac free disk 6.4 GiB (below the 10 GB threshold), hence the four raw CSVs stay on ada.
- Integrity script (stdlib only, `docs/evidence/unsw_nb15_integrity.py`) ran on both hosts: `--host mac` exit 0 (7 files, sidecar `results/logs/unsw_nb15_integrity_mac_6ac530088db68d1f.json`), `--host ada` exit 0 (11 files, sidecar `results/logs/unsw_nb15_integrity_ada_a07bca36bf05c6ab.json`). Structure: raw CSVs have **no header, 49 fields on every line**; partition files have a **header, 45 fields on every line**; all files are CRLF; BOM on file 1 and on both partition files; `NUSW-NB15_features.csv` is not valid UTF-8 (cp1252 byte 0x92), checked as latin-1.

### Total-count comparison (TOTAL COUNTS ONLY; no class or attack_cat distribution was computed)

Paper: Table 6 total 80,960 (no UNSW row exists in Table 2).

| Candidate set | Rows | Minus 80,960 | Ratio |
|---|---|---|---|
| four raw CSVs, lines as stored | 2,540,047 | +2,459,087 | 31.37 |
| four raw CSVs, boundary overlaps removed (= page's "2,540,044") | 2,540,044 | +2,459,084 | 31.37 |
| training-set + testing-set | 257,673 | +176,713 | 3.18 |
| training-set | 175,341 | +94,381 | 2.17 |
| testing-set | 82,332 | +1,372 | 1.017 |

**Conclusion (total-count comparison only):** no candidate set, and no single file, has 80,960 rows. The paper's total is consistent with **none of the full files by identity**; it equals a subsample or a post-processed view of one of them. By magnitude only the testing-set (82,332, +1.7%) is close; the other sets are 2.2x, 3.2x and 31x larger. Row totals cannot say whether Table 6 came from the testing-set after cleaning, from a subsample of the training-set, or from the raw CSVs; that needs the pre-registered distribution checks of the next session. This also leaves the NSL-KDD-style per-file sampling idea open for UNSW (raw CSVs are four files), untested.

## Part 4 — official pages of the other two datasets (observation only, 2026-10-01, nothing downloaded)

| | CIC-IDS2017 | CSE-CIC-IDS2018 |
|---|---|---|
| Official page | `https://www.unb.ca/cic/datasets/ids-2017.html`, live, HTTP 200 | `https://www.unb.ca/cic/datasets/ids-2018.html`, live, HTTP 200 |
| Availability | **gated**: "Download this dataset" -> `http://cicresearch.ca/CICDataset/CIC-IDS-2017/` (the old `205.174.165.80` host redirects there) shows a **registration form** (first/last name, e-mail, organisation, job title, country, disclaimer "for internal CIC statistical purpose"); the form was not submitted | **live, ungated**: AWS Open Data bucket `s3://cse-cic-ids2018/` (region ca-central-1), "AWS CLI Access (No AWS account required)" |
| Mechanism | form, then (not observed) a download | `aws s3 sync --no-sign-request --region <region> "s3://cse-cic-ids2018/" dest-dir` |
| Listing without credentials | n/a | **reachable**: `GET https://cse-cic-ids2018.s3.amazonaws.com/?list-type=2` answered 200 without credentials (listing only). Top level: `Original Network Traffic and Log data/` (per-day folders 14-02 .. 02-03-2018, 10 folders) and `Processed Traffic Data for ML Algorithms/` (10 CSVs, total 6,886,649,507 B = 6.41 GiB; sizes 107.8 MB .. 4,054.9 MB; the 20-02 file is `Thuesday-20-02-2018_TrafficForML_CICFlowMeter.csv`, 4.05 GB) |
| Licence / citation (verbatim) | "The CICIDS2017 dataset consists of labeled network flows, including full packet payloads in pcap format, the corresponding profiles and the labeled flows (GeneratedLabelledFlows.zip) and CSV files for machine and deep learning purpose (MachineLearningCSV.zip) are publicly available for researchers. If you are using our dataset, you should cite our related paper which outlining the details of the dataset and its underlying principles: Iman Sharafaldin, Arash Habibi Lashkari, and Ali A. Ghorbani, "Toward Generating a New Intrusion Detection Dataset and Intrusion Traffic Characterization", 4th International Conference on Information Systems Security and Privacy (ICISSP), Portugal, January 2018." No redistribution statement. | "You may redistribute, republish, and mirror the CSE-CIC-IDS2018 dataset in any form. However, any use or redistribution of the data must include a citation to the CSE-CIC-IDS2018 dataset and a link to this page in AWS." plus the same ICISSP 2018 paper; AWS registry "How to Cite": "A Realistic Cyber Defense Dataset (CSE-CIC-IDS2018) was accessed on DATE from https://registry.opendata.aws/cse-cic-ids2018." |
| Files / sizes listed on the page | the page names `GeneratedLabelledFlows.zip` and `MachineLearningCSV.zip` and lists the pcap size per day (Mon 11.0G, Tue 11G, Wed 13G, Thu 7.8G, Fri 8.3G); no CSV sizes | see the listing row |
| Internet Archive holds the page | yes: 57 monthly-collapsed 200 captures 2017-12-13 .. 2026-09-14; the registration page `cicresearch.ca/CICDataset/CIC-IDS-2017/` has 4 (2025-03-29 .. 2025-08-30) | yes: 34 monthly-collapsed 200 captures 2018-09-08 .. 2026-07-18 |
| Consequence | **rule 5(c) blocks acquisition** by a session (registration is not ours to fill in). Needs an owner decision. | acquisition is possible by a later session (about 6.4 GiB processed CSVs; the project only needs the paper's 0.002 frac, so a chunked per-file read, ada-side, is the sensible route; 16.23M rows) |

## What was done

- `docs/evidence/provenance/unsw_nb15.json`, `docs/evidence/unsw_nb15_integrity.py`, `results/logs/unsw_nb15_integrity_{mac,ada}_*.json`: new (AI-generated).
- `data/raw/unsw_nb15/` (git-ignored, read-only), ada `~/apt-ids-data/unsw_nb15/` (read-only). Temporary ada work dir `~/apt-ids-acq-unsw` (scripts, logs, hash lists, a copy of the script under `repo/`; 20 entries, all mine) left in place for the record; it holds no data.
- `README.md` Datasets section, `PROJECT_STATE.md` (rewritten), this file. AI-generated.

## Findings

1. **The official host works and is ungated** (anonymous SharePoint share). Contrast with NSL-KDD (withdrawn) and CIC-IDS2017 (registration form). First dataset acquired fully from its official source.
2. **Table 2 has no UNSW row**; the prompt's "Table 2 UNSW count" does not exist. Table 6 has seven categories (no Backdoor/Shellcode/Worms) and no total row; 80,960 is the sum.
3. **No candidate set equals 80,960** (total-count comparison above). Testing-set (82,332) is within 1.7% by magnitude only.
4. **The page's "2,540,044" is not the stored line total.** The four raw CSVs hold 2,540,047 lines because the last line of file k is repeated as the first line of file k+1 at each of the three joins (verified by line equality, `raw_boundary_overlaps` in the ada sidecar). Removing them gives exactly 2,540,044. Anyone concatenating the four files gets 3 duplicate rows; the next session's loader must say whether it removes them.
5. The page's file names (`UNSW-NB15_GT.csv`, `UNSW-NB15_features.csv`) differ from the share (`NUSW-NB15_*`).
6. CRLF line endings everywhere; BOM on file 1 and the partition files (a plain `pd.read_csv` without `encoding='utf-8-sig'` would glue the BOM to the first column name `id` / first IP). The features file is cp1252, not UTF-8.
7. Partition files: 45 columns (`id` + 42 features + `attack_cat` + `label`); raw: 49 columns, no header (the features file names them). The paper's "49 features with the class label" matches the raw CSVs' column count, not the partition files' 45 (relevant to the PAPER_NOTES [GAP] on which release was used).
8. Wayback holds the official page since 2021 but cannot hold the SharePoint data.
9. `GT` row count by `wc -l` (188,914) differs from CSV records (174,348 incl. header) because quoted fields contain newlines; a line-based reader miscounts it.
10. **Dead ends:** (a) first ada attempt used `$H:apt-ids...` in zsh, which expands `:a` as a modifier, and an unquoted `$O` ssh option string, which zsh does not word-split; fixed with `${H}:` and explicit options. (b) `pkill -f "dl.sh raw"` matched its own ssh command and killed the session; replaced by a launcher script. (c) Sequential download on the Mac ran at about 60 KB/s (15 MB in 4 min); parallel per-file downloads on ada reached about 1 MB/s each. (d) My `wc -c` size check printed false MISMATCH lines on macOS because of leading spaces; later runs use arithmetic comparison. (e) `rehash.sh` left `rehash_list.txt` in its output file; the comparison was redone on the hash lines only (the hashes themselves were unaffected). (f) csv scan crashed on the cp1252 byte; fixed by latin-1 decoding and recording `valid_utf8`.

## Numbers

No benchmark; no RESULTS.md line. All figures above come from the commands in this session and the two sidecars.

## Decisions made on my own (CLAUDE.md §2b rule 5)

- Used the REST listing + `download.aspx` instead of installing headless-browser tooling (not needed).
- Downloaded on ada (fast), scp'd only the 7 small/medium files to the Mac; kept the four raw CSVs on ada at `~/apt-ids-data/unsw_nb15/`; added the support files (features, GT, list of events, ReadMe, description PDF) but not the Reports PDFs or pcap/Argus/BRO folders.
- Did a second, disk-less download + hash on ada as the independence check available when the only source is one official host.
- Integrity script: `--host mac|ada` modes; the page's 2,540,044 is reported under `official_page_claims` and does not gate the exit code (it is the data owner's statement, explained by the 3 boundary overlaps), whereas the partition counts 175,341 / 82,332 do gate (exit 2 on difference). Not a weakened check: the difference is printed, stored in the sidecar and listed in Findings.
- Left the temporary ada work dir `~/apt-ids-acq-unsw` for the record instead of deleting it (no deletion without need).
- Small doc fixes in touched files: README Datasets: replaced "The official pages of the other three datasets have NOT been checked yet" with the actual status; PROJECT_STATE ada note updated.
- Wrote the sidecar name as `unsw_nb15_integrity_<host>_<manifest16>.json` (two hosts, two sidecars).

---

## Handover

**State after:** UNSW-NB15 is acquired from the official host (`[VERIFIED-DATA]`, origin official-live); provenance JSON and integrity sidecars exist; two datasets of four are in hand (NSL-KDD, UNSW-NB15); CIC-IDS2017 is behind a registration form; CSE-CIC-IDS2018 is available from a public S3 bucket.

**Next task:** UNSW-NB15 loader and pre-registered checks (M2b): see PROJECT_STATE "Next task".

**New blockers:** CIC-IDS2017 acquisition needs an owner decision (registration form, rule 5c). Not blocking M2b.

**Questions opened / closed:** Q4 UNSW part: still open, now with file sets known. Q6 (loader shape) still needs the planner before the UNSW loader.

## Checklist

- [x] Start-of-session tree and .git lock check recorded (clean)
- [x] `PROJECT_STATE.md` rewritten (not appended) and under 200 lines
- [x] `RESULTS.md` appended (N/A: no runs)
- [x] `docs/ROADMAP.md` boxes ticked (N/A: no loader built)
- [x] `docs/DEVIATIONS.md` updated (N/A: nothing departs from the paper)
- [x] `make lint` exit 0, `make test` 94 passed. `make lint` covers `src tests` only, not `docs/evidence/`; by hand, mypy --strict is clean on the new script and ruff (E,F,W,I) reports 6 line-length/format findings there (the existing evidence scripts are likewise outside lint). Not fixed (out of scope).
- [x] One commit, explicit paths, nothing under data/ staged
