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

## What was done

Nothing was downloaded, extracted, hashed or committed as data. The session stopped under rule 5(e) / the prompt's own stop clause after trying both sources.

- **LINK on ada** (`ssh -o BatchMode=yes sukhraj.singh@ada-gw1.iiit.ac.in`, 2026-10-01T15:10Z): `curl -I -L` and `curl -L` both returned `HTTP/1.1 403 Forbidden`, `Content-Type: text/html; charset=UTF-8`, `Server: Apache/2.4.41 (Ubuntu)`, `Cache-Control: no-store`, and a `Set-Cookie: Token=[REDACTED]` (server-issued anonymous session cookie, 24 h, Secure/HttpOnly). Body: 22 bytes, exactly `Registration required.` No redirect.
- **LINK on the Mac** (15:10:11Z): identical response (403, same headers, same 22-byte body).
- **FALLBACK FILE** `~/Downloads/MachineLearningCSV.zip`: absent. Also searched `~/Downloads` and `~/Desktop` (depth 2) for `*MachineLearning*`, `.crdownload`, `.part`, `.download`: nothing.
- Registration is evidently bound to the user's browser session (the server wants a registered session token), not to the plain URL. Reusing the server-issued `Token` cookie would not be a registered one, and taking the user's browser cookie is forbidden, so no further approach was tried. No form was touched.

## Findings

- The "plain file-selector URL with no token" premise is false: the URL alone is gated (403 `Registration required.`), consistent with session 11's observation of a registration form.
- Dead end recorded: unauthenticated GET/HEAD from either machine will not work; do not retry it.
- Mac free disk 9.9 GiB (was 2.9 GiB at session 13's end, because the user freed space or the earlier figure was `df /`).

## Numbers

None measured (no RESULTS.md line).

## Deviations opened or changed

None.

---

## Handover

**State after:** unchanged data layer; CIC-IDS2017 still not acquired. Only this session file and the PROJECT_STATE blocker line changed.

**Next task:** re-run this acquisition prompt once `~/Downloads/MachineLearningCSV.zip` exists as a complete file (no `.crdownload`), or once the owner has put the zip on ada at a stated path (then FALLBACK FILE = that path); everything else in the prompt is unchanged. Alternative: M2d CSE-CIC-IDS2018 on ada.

**New blockers:** owner must download the zip in a registered browser session (the link needs that session).

**Questions opened / closed:** none.

## Checklist

- [x] Start-of-session tree and .git lock check recorded; no out-of-band changes
- [x] `PROJECT_STATE.md` blocker line and session count updated (still under 200 lines)
- [ ] `RESULTS.md` appended, one line per run (no runs)
- [ ] `docs/ROADMAP.md` boxes ticked (nothing completed)
- [ ] `docs/DEVIATIONS.md` updated (no deviation)
- [x] Committed (session file + PROJECT_STATE only), message explains why

## Decisions on my own

- Tried ada first, then the Mac, as instructed; used GET and HEAD without a cookie jar and redacted the server's `Token` value.
- Committed the stop record so the dead end is not retried; did not push.
