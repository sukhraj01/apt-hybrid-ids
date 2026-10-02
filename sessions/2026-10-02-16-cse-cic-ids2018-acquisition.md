# Session 2026-10-02-16 — M2d (part 1): acquire CSE-CIC-IDS2018 processed CSVs from the public S3 bucket and record provenance

**Milestone:** M2d · **Files read at start:** CLAUDE.md, PROJECT_STATE.md, session 14 file, `sessions/_TEMPLATE.md`, `docs/evidence/provenance/cic_ids2017.json`, `docs/evidence/cic_ids2017_integrity.py`, `unsw_nb15_integrity.py` (--host parts), README Datasets, EXPERIMENTS.md / PAPER_NOTES.md (CSE-CIC-IDS2018 rows, Table 3) · **Duration:** one session

---

## Start-of-session record (CLAUDE.md §4 step 4, §2b rule 4)

- `git --no-optional-locks status --short`: empty (clean). HEAD 344afb3 (previous commit). `ls -la .git | grep -i lock`: nothing.
- `pgrep -fl git` matched only a VS Code helper (the path contains `@github/copilot`); no git process.
- Mac free disk at start: 13 GiB (`df -h .`, 93% used).

## Brief *(written before any work)*

**Task:** Fetch the ten processed CSE-CIC-IDS2018 daily CSVs from the public, ungated S3 bucket named on the official page, verify them, and record provenance and integrity evidence.

**Exit condition:** ten CSVs on ada (and on the Mac if >= 4 GiB would remain free), read-only, untracked, SHA-256 on both ends and MD5-vs-ETag recorded; `docs/evidence/provenance/cse_cic_ids2018.json` and `docs/evidence/cse_cic_ids2018_integrity.py` (exit 0, sidecar written once, clean tree after two plain runs); README and PROJECT_STATE updated; `make lint && make test` pass; one commit with no data staged.

**Out of scope:** any label/class distribution, loader, sampling (next session, M2d, pre-registered); raw PCAPs, logs and every bucket folder other than the processed CSVs; any credentialed access; loading a whole file into memory.

**Prior context needed:** CLAUDE.md §2/§2b, CIC-IDS2017 provenance JSON and integrity script, UNSW integrity script (`--host`).

---

## Prompts *(verbatim, in order, no summarizing)*

```
1.
SESSION (next free NN in sessions/; count in PROJECT_STATE +1) — Acquire CSE-CIC-IDS2018 processed CSVs (public S3, no credentials) and record provenance

AUTHORITY: CLAUDE.md §2 and §2b apply (rule 5 decision rights, rule 6 provenance). The user does not download data
himself. The bucket is public and ungated: use anonymous access only (no AWS credentials, no accounts). Never
touch ~/.ssh, never execute anything downloaded, never commit data, delete nothing of the user's. Machine choice
is yours under rule 5: ada via `ssh -o BatchMode=yes` (working host from earlier session files) is the natural
place for the download; run long transfers in the background there (nohup/tmux) and poll, since the total is
about 6.4 GiB. Install awscli or boto3 in a venv on ada if needed, or use plain HTTPS against the public S3
endpoint; either way no credentials. Check ada's files quota and disk first (the quota was 3000 files; this
dataset is ten big files).

START: read CLAUDE.md, PROJECT_STATE.md, the newest three session files (UNSW and CIC-IDS2017 acquisition ones
as templates), README Datasets section, docs/PAPER_NOTES.md and docs/EXPERIMENTS.md (CSE-CIC-IDS2018 rows, Table 3),
docs/evidence/provenance/cic_ids2017.json and cic_ids2017_integrity.py as templates. Pre-flight: no git process,
no locks, clean tree, previous commit is HEAD, existing integrity scripts exit 0 in read-only mode. Create the
session file, write the Brief first, log THIS prompt verbatim.

PART 1 — WHICH FILES
Read the official page (https://www.unb.ca/cic/datasets/ids-2018.html) and the PDF's description of its
CSE-CIC-IDS2018 data. Record the page's licence/terms and required citation verbatim and the bucket location the
page gives (do not trust my recall of the path). Fetch ONLY the processed machine-learning CSVs (the ten daily
files, about 6.4 GiB), not the raw PCAPs, logs or any other folder. List the bucket folder anonymously first and
record per object: key, size, LastModified, ETag (a plain 32-hex ETag is the MD5 of the object; an ETag with "-N" is a
multipart marker and is not an MD5).

PART 2 — FETCH AND VERIFY
- Download on ada; SHA-256 every file there. For single-part objects also compare MD5 with the ETag and record the
  result as an additional independent check. Compare sizes with the listing.
- Disk on the Mac: check free space. If at least 4 GiB would remain free after copying, copy the ten files to
  data/raw/cse_cic_ids2018/ on the Mac (rsync with --partial, then SHA-256 on both ends); otherwise leave them
  on ada only (record path, size, hash) and say so clearly. Either way keep them read-only and untracked
  (`git check-ignore -v` proof for the Mac copy). The Mac has 8 GiB of RAM: nothing in this session may load a whole
  file or the whole dataset into memory (stream everything).
- Remove temporary scratch on ada that this session created and that holds no data, record what stays.

PART 3 — EVIDENCE
- docs/evidence/provenance/cse_cic_ids2018.json (same structure as the others; every value copied from commands
  you ran; no personal data; origin_status = official-live, one source, S3 ETag cross-check noted per file).
- docs/evidence/cse_cic_ids2018_integrity.py per CLAUDE.md §7 (stdlib only, read-only by default, --write-sidecar
  writes results/logs/cse_cic_ids2018_integrity_<hash16>.json, with a --host option as the UNSW script has if the
  files are on ada). Stream each file with the csv module. Per file record: size, SHA-256 vs provenance, header
  (column names and count), the set of rows with a column count different from the header, the number of data lines
  equal to the header line (repeated header lines inside the data), line count, the observed encoding, and the
  timestamp format of the first and last data row. Across files record the distinct headers and which files carry
  which, and the columns that are not common to all files. Record the total row count and compare it with the figure
  in docs (informational). Do NOT compute any label or class distribution.
- Run once with --write-sidecar, then twice without the flag, and show a clean tree.

PART 4 — DOCS AND COMMIT
README Datasets section: mark CSE-CIC-IDS2018 acquired (location: Mac or ada), give the required citation and AWS
link as the page states them. PROJECT_STATE.md rewrite (under 200 lines, Sessions +1): data layer; note which
machine holds the data; next task "CSE-CIC-IDS2018 streaming loader and pre-registered checks (M2d)" (the planner
supplies the prompt). Finish the session file (What was done, Findings, Numbers, Handover, Checklist, decisions on
your own). `make lint && make test`. One commit, explicit paths, tree clean, nothing under data/ staged.

FINAL REPORT (max 20 lines): files and sizes, per-file ETag/MD5 agreement, per-file header variants and every
irregularity found (extra columns, repeated header lines, odd column counts, timestamp formats), total rows vs docs,
where the data lives, free disk on both machines, commit hash, tree state, decisions on your own, anything
unexpected.
```

---

## What was done


- Pre-flight: `nsl_kdd_integrity.py`, `cic_ids2017_integrity.py`, `unsw_nb15_integrity.py --host mac` all exit 0; tree clean apart from this session file.
- Official page `https://www.unb.ca/cic/datasets/ids-2018.html` read (HTTP/2 200), saved to `data/raw/cse_cic_ids2018/_official_page/` (git-ignored, SHA-256 `c1258503...b9fe`). Licence ("You may redistribute, republish, and mirror ... must include a citation ... and a link to this page in AWS"), the ICISSP 2018 citation and the command `aws s3 sync --no-sign-request --region <your-region> "s3://cse-cic-ids2018/" dest-dir` are copied verbatim into the provenance JSON and README. The registry link is https://registry.opendata.aws/cse-cic-ids2018.
- Bucket listed anonymously over HTTPS (`x-amz-bucket-region: ca-central-1`): two top-level prefixes (`Original Network Traffic and Log data/`, `Processed Traffic Data for ML Algorithms/`); only the second was fetched. 10 CSVs + one zero-byte folder marker; all 10 ETags are multipart (`-N`), so no plain MD5 exists. Sizes sum to 6,886,649,507 B (6.41 GiB). The key `Thuesday-20-02-2018_...` is spelled so in the bucket.
- Downloaded on ada with `curl -C -` (anonymous HTTPS, no aws CLI, no credentials) into `~/apt-ids-data/cse_cic_ids2018/`; every size equals the listing. SHA-256 on ada; composite ETag recomputed with 16 MiB parts (part size inferred from the part counts, then confirmed by 10/10 equal recomputations). Plain MD5 vs ETag was therefore not applicable.
- Mac copy: Mac free disk was 13 GiB (6.7 GiB after), above the 4 GiB floor, so the ten files were copied (`rsync -a --partial --inplace -e "ssh -C"`, two parallel streams) to `data/raw/cse_cic_ids2018/`, `chmod a-w`, `git check-ignore -v` shows `.gitignore:16:data/raw/*`. SHA-256 recomputed on the Mac by the integrity script: manifest `db9f02f335fa231f...` equals ada's.
- Created (AI-generated): `docs/evidence/provenance/cse_cic_ids2018.json` (listing facts from the saved listing, hashes/lines from ada; checked in-script that sizes and recomputed ETags equal the listing), `docs/evidence/cse_cic_ids2018_integrity.py` (stdlib, Python 3.9-compatible, read-only default, `--write-sidecar`, `--host mac|ada`, `--base`, `--provenance`), sidecars `results/logs/cse_cic_ids2018_integrity_{mac,ada}_db9f02f335fa231f.json`. Modified: README Datasets (row, licence/citation paragraph, and a repair of the CIC-IDS2017 reproduction-targets row, see decisions), `docs/ROADMAP.md` (M2d note), `PROJECT_STATE.md` (rewritten, 165 lines).
- Script runs: Mac `--write-sidecar` exit 0, ada `--write-sidecar` exit 0, then two Mac runs without the flag exit 0 each, `git status` showed no change from the runs.
- Scratch on ada removed (script copies, hashing outputs, downloader script, 416-response header files). Left on ada: the ten CSVs (read-only) and `~/apt-ids-data/cse_cic_ids2018/_listing/` (`list.xml`, `dl.log`, a few KB, no data). On the Mac `data/raw/cse_cic_ids2018/_listing/rsync.log` stays (git-ignored).

## Findings

- Total records (header line of each file excluded, repeated header lines counted) = **16,233,002 = the paper's Table 2 row-sum exactly**; data rows after dropping the 59 repeated header lines = 16,232,943. The paper's stated total (16,228,322) differs by +4,621 from the data rows. So Table 2's per-file counts include the stray `Label` header rows (see PROJECT_STATE Q11).
- Header variants: 9 files carry an 80-column header (`Dst Port, Protocol, Timestamp, ... Idle Min, Label`); `Thuesday-20-02-2018` carries 84 (the same 80 in the same order, preceded by `Flow ID, Src IP, Src Port, Dst IP`). No other column differs. No header name has leading/trailing spaces (unlike CIC-IDS2017).
- Repeated header lines inside the data: `Friday-16-02` 1 (line 1,000,001), `Thursday-01-03` 25, `Wednesday-28-02` 33; none elsewhere. They are well-formed 80-field records (no odd widths).
- Odd column counts: none (every record has the header's width in all ten files; csv records = physical lines, no multi-line fields).
- Encoding: all ten valid UTF-8, no BOM. Line endings: `Friday-02-03` all CRLF; `Thuesday-20-02` mixed (577,787 of 7,948,749 lines CRLF); the other eight LF only.
- Timestamps: shape `dd/dd/dddd dd:dd:dd` in all ten, day-first (`02/03/2018` is the 2nd of March), no AM/PM marker, and within a file the last row can be earlier on the clock than the first (e.g. `08:47:38` first, `02:08:33` last in Friday-02-03), so file order is not time order.
- Per-file lines (= records): Fri-02-03 / Fri-16-02 / Fri-23-02 / Thu-15-02 / Thu-22-02 / Wed-14-02 / Wed-21-02 1,048,576 each (an Excel-style row cap, 2^20), Thuesday-20-02 7,948,749, Thu-01-03 331,126, Wed-28-02 613,105.
- Throughput facts for planning: ada to S3 ~3 MB/s; Mac to S3 ~9 KB/s; ada to Mac plain ssh 250-300 KB/s but ~5-10 MB/s with `ssh -C` (CSV compresses well).
- No label or class distribution was computed.

## Numbers

None beyond integrity counts (no benchmark; no `RESULTS.md` line).

## Deviations opened or changed

None (no departure from the paper; Q11 opened in PROJECT_STATE for the pre-registered M2d session).

---

## Handover

**State after:** CSE-CIC-IDS2018's ten processed CSVs are acquired, `[VERIFIED-DATA]` (official-live, one source, composite ETags recomputed), on the Mac and on ada, read-only and untracked; integrity script exit 0 on both hosts.

**Next task:** CSE-CIC-IDS2018 streaming loader and pre-registered checks (M2d): `data/cic_ids2018.py` (S0 only, `source_file`, drop the 59 repeated header lines, handle the 84-column file, stream, 8 GB RAM) plus a pre-registered, unrun checks script committed first; test per-file against global scope at frac 0.002 under both rounding rules against Table 3 (DEV-02/16), including whether the class totals count the stray `Label` rows (Q11).

**New blockers:** none.

**Questions opened / closed:** Q11 opened. The "CSE-CIC-IDS2018 not acquired" item is closed.

## Checklist

- [x] Start-of-session tree and .git lock check recorded; no out-of-band changes
- [x] `PROJECT_STATE.md` rewritten (not appended), 165 lines
- [x] `RESULTS.md` appended, one line per run: no benchmark runs, nothing to append
- [x] `docs/ROADMAP.md` boxes: M2d acquisition noted; box stays unticked until the loader exists
- [x] `docs/DEVIATIONS.md`: no departure from the paper
- [x] Committed, message explains why

## Decisions on my own

- Fetched over plain HTTPS with curl instead of installing the aws CLI (equivalent anonymous access; ada had no aws and Python 3.9).
- The Mac copy came from ada via `rsync` over `ssh -C` instead of plain rsync: measured 250-300 KB/s uncompressed (about 7 hours) versus about 10x faster compressed. A direct Mac-to-S3 download was tried first and abandoned (9 KB/s; its 7 MB partial, created by this session, was deleted). Integrity on the Mac is by SHA-256 recomputed there, not by trusting the transfer.
- Two mistakes of mine, both recorded: (1) the first downloader ran in the foreground of an ssh call and a later `pkill -f` matched its own shell; two curls briefly wrote the same partial file, so that one partial was deleted and re-downloaded; final integrity is by SHA-256 and recomputed ETag, which pass. (2) The integrity script first made "all files share one header" a failing gate; the brief says header variants are to be recorded, so it is now an `[info]` line (not a weakened check: no hash, ETag or structure gate was touched).
- Provenance JSON generated from the saved listing and the hashing output, not typed by hand; the ada user name is not in committed files (path written as `~/apt-ids-data/...`).
- Repaired the README reproduction-targets row for CIC-IDS2017, which an earlier session had overwritten with the Datasets row (restored from `git show HEAD~3:README.md`); a small doc inconsistency in a file already touched (rule 5).
- Left `_listing/` (list.xml, dl.log) on ada as small provenance evidence.
