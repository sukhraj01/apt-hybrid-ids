# Session 2026-10-01-06 — Acquire NSL-KDD onto this machine via ada (official source only)

**Milestone:** M2 prerequisite (data acquisition; no code milestone) · **Files read at start:** CLAUDE.md (auto-loaded, incl. §2b), PROJECT_STATE.md, sessions/2026-10-01-05-repo-hygiene-and-working-agreement.md, sessions/_TEMPLATE.md, README.md (Datasets), docs/ROADMAP.md (M2), docs/evidence/paper_arithmetic.py, Makefile, .gitignore · **Duration:** one session

---

## Brief *(written before any work)*

**Task:** Download the official NSL-KDD distribution on ada (keyless SSH), copy it into `data/raw/nsl_kdd/` on this Mac, and record its provenance and integrity as executed evidence.

**Exit condition:**
- `data/raw/nsl_kdd/` holds the extracted official files; `shasum -a 256` of the archive here equals `sha256sum` on ada.
- `docs/evidence/provenance/nsl_kdd.json` exists with every value copied from command output.
- `python docs/evidence/nsl_kdd_integrity.py` exits 0 and writes `results/logs/nsl_kdd_integrity_<16 hex>.json`.
- `git check-ignore -v` shows the data files are ignored; `git status` shows nothing under `data/`.
- `PROJECT_STATE.md` rewritten (<200 lines), README Datasets section updated, `[VERIFIED-DATA]` tag defined, session file complete, one commit.
- Or: a STOP is recorded per the prompt's STOP HANDLING, with nothing claiming success committed.

**Out of scope:** touching `~/.ssh` or any ssh config/known_hosts on either machine; reading keys, shell history or env dumps; scheduler jobs; installing/configuring anything on ada; other users' home directories; anything heavy on the login node; downloading to this Mac directly; mirrors; computing class distributions (M2a's pre-registered checks); `src/`, `tests/`, `configs/`; `RESULTS.md` (no model run); `docs/DEVIATIONS.md` unless something departs from the paper.

**Prior context needed:** PROJECT_STATE.md, README Datasets section, ROADMAP M2, `paper_arithmetic.py` conventions.

---

## Prompts *(verbatim, in order, no summarizing)*

```
1.
SESSION 7 — Acquire NSL-KDD onto this machine via ada (official source only)

AUTHORIZATION (from the user, Sukhraj Singh, in his own words: "i will not download the data
myself, if required use ada, its available as a keyless login as ssh sukhraj.singh@ada.iiit.ac.in")
This session may: ssh/scp as that user with the key already configured; do read-only,
bounded discovery in his home directory and in shared dataset locations on ada; download the
official NSL-KDD distribution on ada; copy it into this repo's data/raw/nsl_kdd/.
This session may NOT: touch ~/.ssh or any ssh config/known_hosts on either machine; read or
print private keys, shell history or environment dumps; submit scheduler jobs; install or
configure anything on ada; enumerate or read other users' home directories; run anything heavy
on the login node (everything here is ls/find/sha256sum/curl of a few MB).

HARD RULES (CLAUDE.md §2 and §2b apply in full)
- No workarounds. If a step cannot be done as specified, STOP and report. Do not substitute.
- ssh/scp always with -o BatchMode=yes -o ConnectTimeout=15. Never StrictHostKeyChecking=no,
  never -k/--insecure on curl, never a password prompt, never a tunnel.
- No mirrors (Kaggle, GitHub, HuggingFace, pip/conda dataset packages). Official source or a
  documented-origin copy on ada, nothing else.
- Do not download anything to this Mac directly. All fetching happens on ada.
- No dataset bytes in git. No invented numbers, hashes, URLs, paths or log lines: every value
  you record is copied from command output you actually ran.
- Do not compute class distributions. Those belong to M2a's pre-registered checks.

START-OF-SESSION
1. Read CLAUDE.md (including §2b), PROJECT_STATE.md, the newest file in sessions/, the Datasets
   section of README.md, docs/ROADMAP.md M2, and docs/evidence/paper_arithmetic.py (for script
   conventions).
2. Pre-flight, local. Run and show: `pgrep -a git`; `ls .git/index.lock*`;
   `git --no-optional-locks status --porcelain`; `git log --oneline | wc -l`; grep CLAUDE.md for
   "2b"; `command -v ssh scp shasum unzip`; `ls -A data/raw/nsl_kdd 2>&1`.
   Required: no git process, no lock files, empty status, exactly 7 commits, §2b present, all
   four tools present, data/raw/nsl_kdd absent or empty.
   If ANY fails (including §2b missing, meaning Session 6 has not run): STOP, change nothing,
   report the output.
3. Create sessions/2026-10-01-06-data-acquisition-nsl-kdd-ada.md from the template. Fill the
   Brief before any other work. Log THIS prompt verbatim under Prompts.

STEP A — SSH GATE
Run: ssh -o BatchMode=yes -o ConnectTimeout=15 sukhraj.singh@ada.iiit.ac.in 'hostname; whoami; date -u +%FT%TZ; uname -sr; echo "$HOME"'
If it does not return cleanly with no prompt: record the exact stderr in the session file and
STOP (see STOP HANDLING). Do not try to fix keys or host trust.

STEP B — DISCOVERY ON ADA (read-only, bounded)
a. `ls -la "$HOME"`, `df -h "$HOME"`, `quota -s 2>/dev/null` (observations for later large datasets).
b. `timeout 60 find "$HOME" -maxdepth 5 \( -iname '*nsl*' -o -iname '*kdd*' \) -print 2>/dev/null`
c. List only the top level of / and of any mount that df -h or the login banner shows as shared
   data/scratch. Where a directory is plausibly a shared datasets root, run the same bounded
   find with -maxdepth 3 and `timeout 60`. Never touch /home/<other users>.
d. For every candidate: ls -l (size, mtime) and any README/notes file beside it.
e. Observation only: if the same discovery shows directories for CIC-IDS2017, CSE-CIC-IDS2018
   or UNSW-NB15, record path and size. Copy nothing.
Record all of it in the session file.

STEP C — OFFICIAL SOURCE (primary route)
1. Read the official page https://www.unb.ca/cic/datasets/nsl.html (WebFetch here, or curl on
   ada). Record: the exact download link(s) it gives, the stated terms/citation requirement
   quoted verbatim, and whether any registration, form, click-through or login stands in front
   of the download. If one does: STOP. The README rule against automating click-throughs holds.
2. Test reachability from ada: `curl -fsSIL --max-time 30 <url>` over ssh. Record the final URL,
   status and headers. If the link is plain http, record that as a provenance weakness (the
   transfer cannot be authenticated); that is a finding, not a blocker.
3. If reachable: download on ada into $HOME/apt-ids-acquisition/nsl_kdd/ (create it, record it,
   leave it in place) with `curl -fSL --max-time 300 -o <file> <url>`, then `sha256sum` and
   `ls -l` there. If STEP B found candidate copies, hash those too and record match/mismatch
   against the download. This is a cross-check only; do not use the candidates.

STEP D — FALLBACK (only if STEP C step 2 shows ada cannot reach the official URL)
Use a STEP B candidate only if (i) a README, notes file or other record beside it documents an
official origin, and (ii) it passes STEP F. Record origin_status as "ada-copy-documented-origin,
not independently verified". If no candidate has a documented origin, or none exists: STOP and
report every candidate you found and what was documented. The user decides next. Offer these
options in the report without choosing: user places the files, a different route, or fetching
from this Mac.

STEP E — TRANSFER
1. `scp -o BatchMode=yes` the downloaded archive (or the documented file set) into
   data/raw/nsl_kdd/_source/ on this Mac.
2. Compare shasum -a 256 here with sha256sum on ada. They must be identical, otherwise STOP.
3. `unzip -l` first. If any entry path is absolute or contains "..", STOP. Otherwise extract into
   data/raw/nsl_kdd/ preserving archive paths. Do not rename or flatten. Record the resulting
   relative paths.
4. chmod a-w on the archive and extracted files.
5. `git check-ignore -v` on one file under data/raw/nsl_kdd/ to prove it is ignored.

STEP F — INTEGRITY SCRIPT (evidence, stdlib only)
Write docs/evidence/provenance/nsl_kdd.json: dataset, acquired_by_session, route, ada_host,
source_url, terms_quote, retrieved_at_utc, remote_path, remote_sha256, origin_status, archive
layout, and per extracted file: relative path, size, sha256. Every value copied from the
commands you ran.
Write docs/evidence/nsl_kdd_integrity.py in the style of paper_arithmetic.py. It reads that JSON
and, for every listed file, checks that it exists and that its size and SHA-256 equal the
recorded ones. For each KDD*.txt it checks the structure: no header line (first field of the
first line parses as a number); every line has exactly 43 comma-separated fields; field 42 is
non-empty; field 43 parses as an integer. It records the observed min/max of field 43
(informational only). It records line counts and compares them to the RECALLED counts: KDDTrain+
125,973 and KDDTest+ 22,544 (these equal the sums of the recalled per-class counts in
PROJECT_STATE/DEV-16), plus KDDTrain+_20Percent 25,192 and KDDTest-21 11,850 as informational.
Exit codes: 0 all gates pass; 1 hash/structure gate failed; 2 a recalled row count for KDDTrain+
or KDDTest+ differs (the files or the recall are wrong: do NOT "fix" either side, STOP and
report). It writes a sidecar results/logs/nsl_kdd_integrity_<first 16 hex of sha256 of the
sorted "relpath:sha256" manifest>.json. It does NOT compute class distributions.
Run it. Show the exit code and the sidecar.

STEP G — DOCS
- Find where evidence tags are defined (grep for "[VERIFIED]"). Add "[VERIFIED-DATA]: an
  executed script against real data files, with a sidecar in results/logs/". Do not duplicate if
  it exists.
- README.md Datasets section only: replace "Download manually..." / "cannot be auto-accepted"
  with the true state. Acquisition is done by a Claude Code session on the user's behalf from the
  official source via keyless SSH to ada. It stops if a click-through or registration is
  required. NSL-KDD is acquired (point to docs/evidence/provenance/nsl_kdd.json). The other
  three are not yet acquired. Touch nothing else in README.
- PROJECT_STATE.md: rewrite, do not append (under 200 lines). Sessions completed: 7. Data layer:
  NSL-KDD acquired and [VERIFIED-DATA]. Remove the "user will need to manually source" wording.
  The next task is Session 8, M2a: NSL-KDD loader plus pre-registered evidence checks, file
  sessions/2026-10-01-07-m2a-nsl-kdd.md, count to 8. This supersedes the forward note left by
  Session 6, which named a different file and count.
- RESULTS.md: no append (no model run). DEVIATIONS.md: no change unless something departs from
  the paper. State "N/A" for both in the checklist.
- Finish the session file: What was done, Findings (include every surprise, e.g. http vs https,
  layout, candidates found), Numbers (hashes, row counts), Handover, Checklist.
- Run `make lint && make test`; report whether lint covers docs/evidence/.

COMMIT
`git add` explicit paths only (never -A). Confirm `git --no-optional-locks status` shows nothing
under data/. One commit; the message explains why; end it with the attribution lines your harness
specifies.

STOP HANDLING
Pre-flight failure: change nothing. Any later STOP: write the failure (exact command, exact
stderr, what was already done on ada including any directory you created) into the session file
and set the blocker in PROJECT_STATE. Commit only those two files. Never commit data or a
provenance JSON that claims success. Failures count; record them.

FINAL REPORT (max 25 lines): route used (A/C/D), source URL or ada path, sha256 of the archive
and of KDDTrain+.txt and KDDTest+.txt, row counts, integrity script exit code, commit hash,
`git status` clean or not, whether Desktop looks iCloud-synced (check
`defaults read com.apple.finder FXICloudDriveDesktop` or whether ~/Desktop resolves under
~/Library/Mobile Documents; observation only, do not move anything), and anything unexpected. No
recap of steps.
```

```
2. (supplementary message from the user, same turn, "some info about ada")
The Ada cluster upgrade is complete. Please note the following changes:

1. The old Ada login node, ada (10.4.24.24), will no longer be
available. Please use ada-gw1 (10.4.24.30) as the login and job
submission node. (A second login node, ada-gw2 (10.4.24.29), will be
available in the next few days. Its availability will be announced on
the mailing list).

2. When connecting to ada-gw1 for the first time, you may see an SSH
certificate/host key warning. Type "yes" when prompted to confirm the
connection.

3. The OS version on the new login node is different from the old Ada
login node. If you had set up a Conda environment on the old master node
(Ada), you will need to set it up again. If your Conda environment was
set up on the compute nodes (Ubuntu 22.04), you can continue using it as
before. (The compute nodes are expected to be upgraded to Ubuntu 24.04
sometime during the third week of December.)

4, On ada-gw1, each user is restricted to 1 CPU core and a maximum of 2
GB of memory.

5. Use the sinteractive command for interactive jobs.

Examples:

sinteractive -c 2 -A research
sinteractive -c 10 -g 1 -A research -t 01:00:00
sinteractive -c 10 -g 1 -A cvit
sinteractive -c 10 -g 1 -p ihub -A d4

(The defaults are -p u22 , -A research and -t 06:00:00)

You can use the myallocation command to find the Slurm accounts and QoS
options you have access to.

6. The ada-gw1 login node has been set up without compilers and many
other packages. This is to prevent compute intensive jobs from being run
directly on the login node. Please use sinteractive for interactive jobs
and sbatch for batch jobs. If any editors or other simple tools that you
normally use are missing, please let us know.

7. Use the myquota command on ada-gw1 to view your disk quotas.
```

---

## Start-of-session checks (recorded BEFORE any change)

Pre-flight, run from the repo root:

```
$ pgrep -a git
(no output)
$ ls .git/index.lock*
zsh: no matches found: .git/index.lock*     (no lock files)
$ git --no-optional-locks status --porcelain
(no output; clean)
$ git log --oneline | wc -l
       7
$ grep -n "2b" CLAUDE.md | head -3
66:## 2b. Working agreement (project owner's directive, 2026-10-01)
157:   before any change (see §2b rule 4).
$ command -v ssh scp shasum unzip
/usr/bin/ssh
/usr/bin/scp
/usr/bin/shasum
/usr/bin/unzip
$ ls -A data/raw/nsl_kdd 2>&1
ls: data/raw/nsl_kdd: No such file or directory
```

All required conditions hold. PROJECT_STATE.md at start said "Sessions completed: 6".

---

## STOP — Step A (SSH gate) failed

Command, exactly as specified:
```
ssh -o BatchMode=yes -o ConnectTimeout=15 sukhraj.singh@ada.iiit.ac.in 'hostname; whoami; date -u +%FT%TZ; uname -sr; echo "$HOME"'
```
Exact stderr (exit code 255, no stdout):
```
ssh: connect to host ada.iiit.ac.in port 22: Operation timed out
```
This is a TCP-level timeout, before any key or host-trust exchange, so it says nothing about keys or known_hosts. Not diagnosed further (no key/config/known_hosts inspection, per the prompt).

**Done on ada:** nothing. No connection was made; no directory created. **Done locally:** only this session file (and the PROJECT_STATE blocker). No data, no `data/raw/nsl_kdd/`, no provenance JSON, no integrity script.

**Observation, not acted on.** The user's supplementary note says the old login node `ada` (10.4.24.24) is no longer available and the login node is now `ada-gw1` (10.4.24.30), with a possible first-connect host-key prompt. The authorization names `ada.iiit.ac.in`. I did not retry against `ada-gw1`: it is a different host from the one authorized, the prompt says STOP rather than substitute, and a first-time host key cannot be accepted under `BatchMode=yes` without touching host trust (forbidden). Whether `ada.iiit.ac.in` is the retired node, or this Mac is simply off the IIIT network/VPN, is unknown. Both are untested hypotheses.

**Dead ends:** none beyond the one failed command (not retried).

## What was done

- Created this session file (AI-generated; Prompts block is the owner's text, verbatim).
- `PROJECT_STATE.md`: blocker updated, session count to 7, forward note re-pointed. AI-generated.
- Nothing else touched. Steps B–G not started.

## Findings

SSH to `ada.iiit.ac.in:22` times out from this Mac. See STOP section.

## Numbers

None. No benchmark; no `RESULTS.md` line.

## Deviations opened or changed

None.

---

## Handover *(written last, this is what the next session actually depends on)*

**State after:** NSL-KDD is NOT acquired. `data/raw/nsl_kdd/` does not exist. Nothing on ada was created.

**Next task:** Owner decision needed first (see blocker). Once resolved, re-run the acquisition (the Session 7 prompt, with the corrected ada host if that was the cause) as a new session file, then M2a: `sessions/2026-10-01-07-m2a-nsl-kdd.md` only after acquisition succeeds.

**New blockers:** Cannot reach `ada.iiit.ac.in:22` from this Mac. Owner must say: (a) the correct login host (`ada-gw1`, 10.4.24.30, per their note) and that this session may use it, including how first-connect host trust should be handled, since this session may not touch known_hosts; (b) whether the Mac needs the IIIT VPN/network; or (c) one of the prompt's other options: user places the files, a different route, or fetching from this Mac.

**Questions opened / closed:** none opened or closed (Q1–Q5 unchanged).

## Checklist

- [x] Start-of-session tree and .git lock check recorded; no out-of-band changes, or they are recorded and explained (none found)
- [x] `PROJECT_STATE.md` rewritten (not appended) and still under 200 lines
- [x] `RESULTS.md` appended, one line per run (N/A: no runs)
- [x] `docs/ROADMAP.md` boxes ticked (N/A: M2 not progressed)
- [x] `docs/DEVIATIONS.md` updated if the paper was departed from (N/A)
- [x] Committed, message explains *why*
