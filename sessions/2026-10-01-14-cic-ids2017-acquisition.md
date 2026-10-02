# Session 2026-10-01-14 — M2c (part 1): acquire CIC-IDS2017 MachineLearningCSV.zip from a user-supplied link and record provenance

**Milestone:** M2c · **Files read at start:** CLAUDE.md, PROJECT_STATE.md, session 13 file (head), `sessions/_TEMPLATE.md`, `docs/evidence/provenance/unsw_nb15.json`, `docs/evidence/unsw_nb15_integrity.py`, README Datasets, EXPERIMENTS.md / ROADMAP.md (CIC-IDS2017 rows) · **Duration:** one session

---

## Start-of-session record (CLAUDE.md §4 step 4, §2b rule 4)

- `git --no-optional-locks status --short`: empty (clean). HEAD e4ef5de (previous commit). `ls -la .git | grep -i lock`: nothing. `pgrep -l git`: nothing.
- Pre-flight: `nsl_kdd_integrity.py` exit 0; `unsw_nb15_integrity.py --host mac` exit 0; tree clean after both.
- Mac free disk at start: 9.9 GiB (`df -h data`), enough for the ~2 GiB extraction.
- FALLBACK FILE `~/Downloads/MachineLearningCSV.zip`: not present at start (`ls ~/Downloads | grep -i -E "mach|cic|ids"` finds only an unrelated `ids_lab4.zip`).

## Brief *(written before any work)*

**Task:** Fetch CIC-IDS2017 `MachineLearningCSV.zip` from the user-supplied official link, verify it, and record its provenance and integrity evidence.

**Exit condition:** archive in `data/raw/cic_ids2017/_source/`, extracted read-only under `data/raw/cic_ids2017/`, git-ignored; `docs/evidence/provenance/cic_ids2017.json` and `docs/evidence/cic_ids2017_integrity.py` (exit 0, sidecar written once, clean tree on two plain runs); README and PROJECT_STATE updated; `make lint && make test` pass; one commit with no data and no token-like URL parameter.

**Out of scope:** any label/class distribution, loader, sampling (next session, pre-registered); GeneratedLabelledFlows.zip and PCAPs; any form submission, cookie extraction or gate bypass.

**Prior context needed:** CLAUDE.md §2/§2b, UNSW provenance JSON and integrity script as templates.

---

## Prompts *(verbatim, in order, no summarizing)*

```
1.
SESSION (next free NN in sessions/; count in PROJECT_STATE +1) — Acquire CIC-IDS2017 (MachineLearningCSV.zip) from a user-supplied link and record provenance

SOURCE
LINK: https://cicresearch.ca/CICDataset/CIC-IDS-2017/download.php?file=CIC-IDS-2017%2FCSVs%2FMachineLearningCSV.zip
FALLBACK FILE (use only if the LINK does not return a zip): ~/Downloads/MachineLearningCSV.zip
The LINK is a plain file-selector URL with no token, so keep it in full in committed files. If the server
redirects to a tokenised or signed URL, redact that part ([REDACTED]) everywhere you commit or log.

AUTHORITY: CLAUDE.md §2 and §2b apply (rule 5 decision rights, rule 6 provenance). The user registered on the
official CIC page himself, so no form is to be touched or submitted. Never touch ~/.ssh. Never execute anything
downloaded. Never commit data. Never extract cookies, sessions or credentials from the user's browser, and
never try to bypass a gate: if the LINK returns an HTML page (registration, login, error) instead of a zip,
record the exact response (status, content type, first 300 bytes of the body) and switch to the FALLBACK FILE;
if that is missing or unfinished (.crdownload, .part), report it and stop (rule 5(e) after you have tried both).
Do NOT fetch GeneratedLabelledFlows.zip or any PCAP. Machine choice is yours: try the LINK on ada first
(`ssh -o BatchMode=yes`, working host from earlier session files), then this Mac. The Mac has only a few GiB free:
check before extracting (about 2 GiB needed); otherwise do extraction and checks on ada and bring back only what
fits, recording the choice. Delete nothing of the user's.

START: read CLAUDE.md, PROJECT_STATE.md, the newest three session files, docs/evidence/provenance/unsw_nb15.json
and docs/evidence/unsw_nb15_integrity.py as templates, README Datasets section, docs/PAPER_NOTES.md and
docs/EXPERIMENTS.md (CIC-IDS2017 rows, Table 4). Pre-flight: no git process, no locks, clean tree, previous
commit is HEAD, existing integrity scripts exit 0 in read-only mode. Create the session file, write the Brief
first, log THIS prompt verbatim.

PART 1 — FETCH AND VERIFY
- LINK: `curl -fSL` with a generous --max-time, no -k; first a HEAD or ranged probe to record status, content type,
  content length. A zip is application/zip or octet-stream with a PK header; check the first bytes. Record the
  final URL, HTTP status, headers, size and UTC time. FILE: record size and mtime.
- `unzip -t` must pass; `unzip -l` must show no absolute paths or ".."; record the archive layout. The expected
  content is eight daily CSVs (Monday-WorkingHours, Tuesday-WorkingHours, Wednesday-workingHours,
  Thursday-WorkingHours-Morning-WebAttacks, Thursday-WorkingHours-Afternoon-Infilteration,
  Friday-WorkingHours-Morning, Friday-WorkingHours-Afternoon-PortScan, Friday-WorkingHours-Afternoon-DDos);
  record what is actually there.
- SHA-256 of the archive and of every extracted file; hash on both ends if you transferred.
- Place the archive in data/raw/cic_ids2017/_source/ and extract preserving paths under data/raw/cic_ids2017/;
  chmod a-w; `git check-ignore -v` proof.

PART 2 — EVIDENCE
- docs/evidence/provenance/cic_ids2017.json (structure as the other provenance files; every value copied from
  commands you ran; no personal data; the public page URL https://www.unb.ca/cic/datasets/ids-2017.html, the
  download host cicresearch.ca and the LINK; licence and citation verbatim from the page (re-read it);
  origin_status = official-gated (registration done by the user), one source, no publisher checksum).
- docs/evidence/cic_ids2017_integrity.py per CLAUDE.md §7 (stdlib only, read-only by default, --write-sidecar
  writes results/logs/cic_ids2017_integrity_<hash16>.json), modelled on the NSL-KDD/UNSW scripts. Checks:
  existence, size and SHA-256 vs the provenance JSON; per CSV a quote-aware parse with a header and the same
  column count on every line; line counts per file; the observed encoding (try utf-8; on failure record file
  and byte offset and the successful fallback, e.g. cp1252, and do NOT fix anything); header names exactly as they
  are, with a note on leading/trailing spaces. Compare the total row count to the RECALLED 2,830,743
  (informational; a mismatch is a finding, not a stop). Do NOT compute any label or class distribution: that
  belongs to the next session's pre-registered checks. Run it with --write-sidecar once, then twice without the
  flag to show a clean tree.

PART 3 — DOCS AND COMMIT
README Datasets section: mark CIC-IDS2017 acquired and give the ICISSP 2018 citation verbatim. PROJECT_STATE.md
rewrite (under 200 lines, Sessions +1): data layer, free disk space, next task "CIC-IDS2017 loader and
pre-registered checks (M2c)", including the pre-registered prediction already in ROADMAP (per-file vs global
rounding at 0.02, both rounding rules). Finish the session file (What was done, Findings, Numbers, Handover,
Checklist, decisions on your own). `make lint && make test`. One commit, explicit paths, tree clean, nothing under
data/ staged, grep the staged diff for any token-like URL parameter.

FINAL REPORT (max 20 lines): source used (LINK or FALLBACK FILE) and why, archive size and SHA-256, file list with
row counts, total row count versus recalled, encoding and header quirks, free disk space, commit hash, tree state,
decisions on your own, anything unexpected.
```

---

## Prompts, continued

```
2.
i have downloaded it its in the download folder please first bring it in the directory then do whatever you need to do to finish the task
```
(typed as: "i have downloaded it its in the download folder please first bring it in the directory then do whtever you need to do to finish the task")

---

## What was done

Attempt 1 (2026-10-01T15:10Z): the LINK failed on ada and on the Mac (`HTTP/1.1 403 Forbidden`, text/html, body `Registration required.`, 22 bytes, no redirect; a server-issued anonymous `Token` cookie was not used, value redacted). The FALLBACK FILE was absent. The session stopped and committed a stop record (5e27ad6). Dead end: unauthenticated GET/HEAD cannot work.

Attempt 2 (2026-10-02, after the owner's message; tree clean, no locks, HEAD 5e27ad6): the FALLBACK FILE `~/Downloads/MachineLearningCSV.zip` was present and complete (235,102,953 B, mtime 2026-10-02T14:23:29+0530, starts `PK\x03\x04`, no `.crdownload`). The LINK was therefore not retried; the zip was the source.
- `unzip -t`: no errors; `unzip -l`: 9 entries, no absolute or `..` paths. Layout: root folder `MachineLearningCVE/` (not MachineLearningCSV) with the eight expected CSVs, 884,645,759 bytes uncompressed. Wednesday's name is `workingHours` (lower case) and Thursday afternoon is `Infilteration`, as distributed.
- Archive SHA-256 `c3f26274b36c837ccf28ffd2dbf4582941c30b3ee70a635c6e5b2f87c4727928`; Downloads copy and `data/raw/cic_ids2017/_source/` copy identical (`cp -p`, original left in place; this is the only "transfer", no ada leg, so hashing was on one machine). 8 extracted CSVs hashed (in the provenance JSON). `chmod -R a-w`; `git check-ignore -v` shows `.gitignore:16:data/raw/*` for the zip and a CSV.
- Official page re-read (HTTP/2 200, saved as `data/raw/cic_ids2017/_official_page/unb.ca_ids-2017_2026-10-02.html`, git-ignored): licence and ICISSP 2018 citation copied verbatim into the provenance JSON and README. No explicit redistribution grant.
- Created: `docs/evidence/provenance/cic_ids2017.json`, `docs/evidence/cic_ids2017_integrity.py` (stdlib, read-only default, `--write-sidecar`), sidecar `results/logs/cic_ids2017_integrity_1581bc0c97259e7a.json`. Modified: README Datasets, `docs/ROADMAP.md` (M2c note), `PROJECT_STATE.md` (rewritten, 154 lines). All AI-generated.
- Script ran once with `--write-sidecar` (exit 0), then twice without: exit 0 each, `git status` showed only the new files, no change from the runs. `make lint && make test`: clean, 142 passed.

## Findings

- All 8 CSVs: valid UTF-8 (no fallback needed), no BOM, LF only, no quote or width problems; 79 columns, one identical header in every file. **65 of the 79 header names have a leading space** (e.g. ` Destination Port`, ` Label`); nothing was stripped. The loader must decide how to normalise (record as a DEV entry when it does).
- Physical lines equal csv records in every file (no multi-line quoted fields). Lines per file: Friday-DDos 225,746; Friday-PortScan 286,468; Friday-Morning 191,034; Monday 529,919; Thursday-Infilteration 288,603; Thursday-WebAttacks 170,367; Tuesday 445,910; Wednesday 692,704. Sum 2,830,751 = 2,830,743 data rows + 8 headers: **equals the RECALLED 2,830,743** (no mismatch).
- Premise correction: the LINK is not a plain public URL; it needs the registered browser session.
- No class or label distribution was computed (left to the next session).

## Numbers

None beyond the integrity counts above (no benchmark; no RESULTS.md line).

## Deviations opened or changed

None.

---

## Handover

**State after:** CIC-IDS2017 `MachineLearningCSV.zip` is acquired, `[VERIFIED-DATA]` (official-gated, one source, no publisher checksum), on the Mac only; integrity script exit 0.

**Next task:** CIC-IDS2017 loader and pre-registered checks (M2c): `data/cic_ids2017.py` (S0 only, `source_file`, headers kept as stored) plus a pre-registered, unrun checks script committed first; test per-file against global scope at frac 0.02 under both rounding rules (DEV-16 Am. 3 prediction).

**New blockers:** none.

**Questions opened / closed:** Q1 still open (needs the M2c checks). The "CIC-IDS2017 cannot be acquired" blocker is closed.

## Checklist

- [x] Start-of-session tree and .git lock check recorded; no out-of-band changes
- [x] `PROJECT_STATE.md` rewritten (not appended), 154 lines
- [x] `RESULTS.md` appended, one line per run: no benchmark runs, nothing to append
- [x] `docs/ROADMAP.md` boxes: M2c acquisition noted; box stays unticked until the loader exists
- [x] `docs/DEVIATIONS.md`: no departure from the paper
- [x] Committed, message explains why

## Decisions on my own

- Used the owner's complete Downloads zip rather than retrying the gated LINK (the prompt's fallback order); copied, not moved.
- Did all work on the Mac (13 GiB free; ~0.9 GiB extracted); no ada copy made.
- Provenance JSON generated by a script from the files on disk (hashes, sizes, CRC32, line counts), not typed by hand.
- Left the ROADMAP M2c box unticked and added an acquisition-done note.
