# Session 2026-10-01-08 — Acquire NSL-KDD from provenance-verified sources; add decision rights to CLAUDE.md §2b

**Milestone:** M2 prerequisite (data acquisition) · **Files read at start:** CLAUDE.md, PROJECT_STATE.md, sessions/-07-, sessions/_TEMPLATE.md, README Datasets, docs/ROADMAP.md M2, docs/evidence/paper_arithmetic.py (head) · **Duration:** one session

---

## Brief *(written before any work)*

**Task:** Acquire NSL-KDD from public sources whose provenance is established by byte-identical independent copies (plus the archived official page), and record decision rights and the data provenance rule in CLAUDE.md §2b.

**Exit condition:** `data/raw/nsl_kdd/` holds the accepted official-named files (read-only, git-ignored); `docs/evidence/provenance/nsl_kdd.json` and `docs/evidence/nsl_kdd_integrity.py` exist and the script exits 0 (or 2 with a recorded finding) with a sidecar in `results/logs/`; CLAUDE.md §2b has the qualified rule 3 and new rules 5 and 6; README Datasets, PROJECT_STATE.md, session file updated; `make lint && make test` run; one commit with no dataset bytes. Or a recorded STOP under the decision-rights stop list.

**Out of scope:** `~/.ssh`/known_hosts, `-k`/StrictHostKeyChecking=no, credentials/accounts/click-throughs, executing downloaded content, other users' files on ada, committing dataset bytes, class distributions (M2a), src/ tests/ configs/ RESULTS.md, the other three datasets, DEVIATIONS.md unless something departs from the paper.

**Prior context needed:** sessions/-07- (ada host, official page withdrawn), CLAUDE.md §2/§2b.

---

## Prompts *(verbatim, in order, no summarizing)*

```
1.
NEXT SESSION (use the next free NN in sessions/; count in PROJECT_STATE goes up by one)
TASK: Acquire NSL-KDD from provenance-verified sources, and add "decision rights" to CLAUDE.md §2b.

CONTEXT
The previous acquisition session (commit b744886) found that the official CIC page
(https://www.unb.ca/cic/datasets/nsl.html) now says "We apologize, this dataset is no longer
available", that ada has no copy, and it stopped. The user's response: Claude Code must solve this on its own;
he will not download data and does not want to be asked for tactical decisions. That page's
licence says: "You may redistribute, republish, and mirror the ISCX NSL-KDD dataset in any form.
However, any use or redistribution of the data must include a citation to the NSL-KDD dataset
and the paper referenced below." So a mirror is permitted here. What makes a copy trustworthy is
evidence of its provenance, not who hosts it. That evidence is what this session produces.

AUTHORIZATION
The user, Sukhraj Singh, delegates acquisition fully. You choose the machine: download directly
on this Mac with curl, or on ada via keyless ssh (use the working host recorded in the b744886
session file, `ssh -o BatchMode=yes`), whichever works. You may read public web pages, public
GitHub repositories and the Internet Archive. You may NOT: touch ~/.ssh or known_hosts, use -k /
StrictHostKeyChecking=no, use credentials or accounts of any kind, accept a registration/login/
click-through, execute anything downloaded from a source (data files only), read other users'
files on ada, commit dataset bytes. CLAUDE.md §2 is unchanged.

DECISION RIGHTS (this governs the whole session, and you will write it into CLAUDE.md §2b)
You decide on your own, and note in the session file: which sources, hosts, tools and flags to
try and in what order; retries and alternative hostnames; fixing paths, quoting and flags;
installing missing dev tooling into the project venv; choosing between equivalent
implementations; fixing small doc inconsistencies in files you are already touching (list them).
You stop and ask ONLY for: (a) anything that would breach CLAUDE.md §2; (b) an irreversible
action or one that leaves this machine/ada beyond the task (deleting the user's files, pushing,
sending messages); (c) a licence acceptance, registration or credential the user has not
supplied; (d) a choice that changes scientific results or experimental design (which data subset,
which hypothesis, which paper number to trust); (e) a blocker that survives at least three
genuinely different approaches, each logged with its exact error. A stop report must list the
options and name a recommended default, so the user can answer in one word.

START
1. Read CLAUDE.md (incl. §2b), PROJECT_STATE.md, sessions/ newest two files (especially the
   b744886 one), README Datasets section, docs/ROADMAP.md M2, docs/evidence/paper_arithmetic.py.
2. Pre-flight: `pgrep -a git` empty; no .git/index.lock*; `git --no-optional-locks status
   --porcelain` empty; `git log --oneline | head -3` shows b744886 or later; data/raw/nsl_kdd
   absent or empty. Fix anything small yourself and log it; a dirty tree you didn't create is a
   stop (a).
3. Create the session file from the template, write the Brief first, log THIS prompt verbatim.

PART 1 — CLAUDE.md §2b
Read §2b as it stands. Make minimal edits:
- Rule 3 currently lists "a mirror instead of the official dataset source" as a workaround.
  Qualify it: a mirror is a workaround only while the official source is available. When the
  official source is withdrawn, a mirror is acceptable if its provenance is established under
  the DATA PROVENANCE RULE (new rule 6 below).
- Add rule 5, DECISION RIGHTS, the block above, concise.
- Add rule 6, DATA PROVENANCE RULE: when a dataset is not available from its official host, it may
  be taken from other public sources only if (i) its licence permits it and the licence text and
  required citation are recorded; (ii) at least two independent copies are byte-identical by
  SHA-256 (independent = different owner/host and not a fork or re-upload of each other;
  check repository metadata); (iii) structural checks pass; (iv) the archived official page or file
  is included in the agreeing set when the Internet Archive has it; (v) the origin_status recorded in
  the provenance JSON says what was and was not verified. Never fabricate a hash or a source.

PART 2 — FIND AND FETCH (you drive; try in this order, adapt freely)
1. Internet Archive: look up captures of https://www.unb.ca/cic/datasets/nsl.html from when it
   still offered downloads (the Wayback availability/CDX APIs). Read the capture, find the file
   links it gave, and fetch those files from the Wayback capture (raw form
   https://web.archive.org/web/<timestamp>if_/<original-url>) and, if the original host still
   serves them, from there too. Record capture timestamps and URLs.
2. Other public copies: search for public GitHub repositories and other open hosts that carry the
   original files (KDDTrain+.txt, KDDTest+.txt, and the _20Percent and Test-21 variants).
   Do not trust my recall of names; find them. Prefer plain file hosts that need no login. Collect at
   least three candidates from different owners. Check GitHub metadata (fork flag, parent) via the
   API so forks do not count as independent. Download into data/raw/nsl_kdd/_candidates/<source>/ (gitignored).
3. Hash every candidate file (shasum -a 256). Build a table: source x file -> sha256, size, lines.
   Reject candidates with a header line, a different column count (the official .txt files have
   no header and 43 comma-separated fields: 41 features + label + difficulty), or any
   modification. When two different hashes exist for the same file name, figure out which
   candidate is derived/modified (line counts, headers, trailing whitespace, line endings) and
   record why. Do not average or pick silently.
4. ACCEPT when at least two independent sources agree byte-for-byte on the full set you need
   (KDDTrain+.txt and KDDTest+.txt at minimum; the others if available). Record origin_status:
   "official-archived (Wayback of CIC)" if the archived official file is in the agreeing set,
   otherwise "mirror-corroborated (n independent identical copies)". If you cannot reach
   agreement after trying at least 6 distinct sources, that is a genuine blocker (e): stop with the
   hash table and a recommended default.
5. Copy the accepted files to data/raw/nsl_kdd/ (preserve official file names), chmod a-w.
   Keep rejected candidates in _candidates/ (gitignored) so the record is reproducible. Prove
   ignore status with `git check-ignore -v`.

PART 3 — EVIDENCE
- docs/evidence/provenance/nsl_kdd.json (committed): dataset, acquired_by_session, licence_quote
  and required citation copied verbatim from the page (use the archived capture if the live page
  lacks it), the official page status (withdrawn, with the date you checked), every candidate
  source (URL, retrieved_at_utc, owner/fork metadata, per-file sha256), the accepted set, per-file
  relative path/size/sha256, origin_status. Every value copied from commands you ran.
- docs/evidence/nsl_kdd_integrity.py, stdlib only, in the style of paper_arithmetic.py. It reads
  that JSON; for each accepted file it checks existence, size and SHA-256. For each KDD*.txt it
  checks: no header line (first field of first line is numeric); every line has exactly 43
  comma-separated fields; field 42 non-empty; field 43 an integer, and records its min/max
  (informational). It records line counts and compares them with the RECALLED counts: KDDTrain+
  125,973 and KDDTest+ 22,544 (equal to the sums of the recalled per-class counts in DEV-16);
  KDDTrain+_20Percent 25,192 and KDDTest-21 11,850 informational. Exit 0 = all gates pass;
  1 = hash/structure gate failed (that is your bug or a bad copy: fix and rerun, do not
  stop); 2 = recalled count differs while independent sources agree. Treat 2 as a FINDING: the recall
  is the suspect, not the data. Record it, set recalled_mismatch in the sidecar, flag it in
  PROJECT_STATE for M2a's D1 to adjudicate, and carry on (not a stop). Do NOT compute class
  distributions; those belong to M2a's pre-registered checks.
  Sidecar: results/logs/nsl_kdd_integrity_<first 16 hex of sha256 of sorted "relpath:sha256"
  manifest>.json. Run it, show exit code and sidecar.
- Find where evidence tags are defined (grep "[VERIFIED]") and add "[VERIFIED-DATA]: an executed
  script against real data files, with a sidecar in results/logs/", unless it already exists.

PART 4 — DOCS AND COMMIT
- README.md, Datasets section only: replace "download manually / cannot be auto-accepted" with
  the true state: acquisition is done by a Claude Code session for the user; official sources are
  preferred; when an official host is withdrawn, the DATA PROVENANCE RULE applies; click-throughs
  are never automated. Add the NSL-KDD citation exactly as the official page gives it. Mark
  NSL-KDD acquired, the other three not yet. While there, record in one line that the other three
  official pages have NOT been checked yet. Touch nothing else.
- PROJECT_STATE.md: rewrite (under 200 lines). Data layer: NSL-KDD acquired, [VERIFIED-DATA],
  origin_status as recorded, any recalled_mismatch. Remove the stale "user must source manually"
  wording and the stale ada-host note (record the working ada host). Next task: M2a, NSL-KDD
  loader plus pre-registered evidence checks, in the next numbered session file.
- DEVIATIONS.md only if something departs from the paper (likely a short note that the dataset
  was obtained from a mirror set; your call). RESULTS.md: no append (no model run).
- Finish the session file: What was done, Findings (every surprise, including each rejected
  candidate and why), Numbers, Handover, Checklist, and the list of small decisions you made under
  decision rights.
- `make lint && make test`; report whether lint covers docs/evidence/.
- Commit: `git add` explicit paths only, verify `git --no-optional-locks status` shows nothing
  under data/, one commit, message explains why, with the attribution lines your harness specifies.

FINAL REPORT (max 25 lines): sources tried and which agreed, origin_status, sha256 of
KDDTrain+.txt and KDDTest+.txt, row counts and whether they matched the recalled ones, integrity
exit code, commit hash, `git status` state, whether ~/Desktop looks iCloud-synced (observation only),
the list of decisions you made on your own, and anything unexpected. No recap of steps.
```

```
2.
ada command
ssh sukhraj.singh@ada-gw1.iiit.ac.in
```

---

## Start-of-session checks (recorded BEFORE any change)

- `pgrep -a git`: empty. `ls .git | grep -i lock`: empty. `git --no-optional-locks status --porcelain`: empty.
- `git log --oneline | head -3`: b744886, 9569511, be25fa8. `data/raw/nsl_kdd`: absent.
- `PROJECT_STATE.md`: 134 lines. Makefile `lint` target covers `src tests` only (not `docs/evidence/`).


## What was done

- `CLAUDE.md` §2b: rule 3 mirror bullet qualified; rule 5 (decision rights) and rule 6 (data provenance rule) added. AI-generated.
- Wayback: read 9 captures of the CIC page and the iscx.ca page; CDX queries for `nsl.cs.unb.ca/NSL-KDD/`, `205.174.165.80/CICDataset/NSL-KDD/`; fetched archived official `KDDTest+.txt`, `KDDTest-21.txt`, `KDDTrain+_20Percent.txt` (raw `id_` form).
- GitHub (public API, no credentials): 5 repositories fetched at pinned commits; 5 rejected derived variants fetched; zip inspected with python zipfile (data only, nothing executed).
- Accepted 4 files into `data/raw/nsl_kdd/` (read-only, `git check-ignore` confirms ignored).
- `docs/evidence/provenance/nsl_kdd.json`, `docs/evidence/nsl_kdd_integrity.py` (exit 0), sidecar `results/logs/nsl_kdd_integrity_0e9e90d54ec8d71d.json`. AI-generated.
- `docs/EXPERIMENTS.md` tag line: `[VERIFIED-DATA]` added. `README.md` Datasets section rewritten. `PROJECT_STATE.md` rewritten (125 lines). `docs/DEVIATIONS.md`: amendment under DEV-16.
- Ada: temporary `$HOME/apt-ids-acq-nslkdd` created for downloads and removed (listed first; 30 files, all mine).

## Findings

1. **Official download history.** 2013 `iscx.ca/NSL-KDD/` linked individual files at `nsl.cs.unb.ca/NSL-KDD/`; 2020-2022 unb.ca page linked `205.174.165.80/CICDataset/NSL-KDD/`, whose `Dataset/` listing (Wayback 20220606180415) shows `NSL-KDD.zip 2019-09-05 6.3M`. Live hosts now redirect to the unb.ca index; nothing is served.
2. **Wayback holds the official individual files except full `KDDTrain+.txt`** (only 302/404 or `-` captures). So KDDTrain+ cannot be "official-archived"; origin_status is per-file MIXED (recorded in JSON). The official `NSL-KDD.zip` was never archived.
3. **Agreement is complete.** One sha256 per file across 5 GitHub repos (Jehuty4949, thinline72, jmnwong, HoaNP, arjbah; none are forks per API; created 2015-2019; thinline72 lacks KDDTest-21.txt, HTTP 404), plus Wayback captures from 2010-2015 for three files. Jehuty4949's "Original NSL KDD Zip.zip" (6,587,584 B = 6.28 MiB) matches the official listing size and its inner .txt files hash identically; same repo, so not counted as independent.
4. **Independence caveat:** the 5 repos could still copy one another; repository metadata cannot rule that out. The Wayback match for three files shows the mirrors faithfully carry the official bytes, which supports (not proves) the same for Train+.
5. **Rejected candidates:** Mamcose and CynthiaKoopman train CSVs (identical to each other, 42 fields, difficulty column removed); jeremy191 `KDDTrain+.csv` (difficulty/label fields swapped, different hash); InitRoot `KDDTrain+.csv` (header, 125,974 lines); Jehuty4949 `KDDTrain+.csv` (CR line endings). Not downloaded: other InitRoot ARFF subsets, `.arff` files (not needed).
6. **Recalled counts confirmed:** KDDTrain+ 125,973, KDDTest+ 22,544, 20Percent 25,192, Test-21 11,850. No recalled_mismatch. Difficulty (field 43) ranges 0-21 (Test-21: 0-20).
7. The live and archived page text also carry the paper-adjacent record-reduction table (311,027 -> 77,289 for the test set); not used here, may help M2a.
8. **Dead ends:** Mac downloads were very slow (3.4 MB in >2 min from Wayback and GitHub); ada fetched the whole set in seconds. First attempt at `set -- $spec` failed because zsh does not word-split. A README edit with a bad section marker was caught in the diff and redone. CDX queries intermittently return 503; retrying worked.

## Numbers

No benchmark. sha256: KDDTrain+.txt `1b86d2f9...8aadf95` (125,973 lines), KDDTest+.txt `fa46b093...f84` (22,544 lines); full values in the JSON.

## Deviations opened or changed

DEV-16 amendment (data came from a mirror set; recalled line totals confirmed).

## Decisions made under decision rights (CLAUDE.md §2b rule 5)

- Ran downloads on ada, copied back with scp, re-hashed on the Mac.
- Pinned GitHub commits; chose Jehuty4949 (oldest) as the copy source for `data/raw/nsl_kdd/`.
- Retrieval times in the JSON are ada file mtimes converted from IST to UTC (approximate to the second).
- Kept rejected variants in `_candidates/rejected_variants/`; used `.arff` files only by listing, never downloaded.
- Put `[VERIFIED-DATA]` in `docs/EXPERIMENTS.md` (where tags are defined). Did not extend `make lint` to `docs/evidence/` (not in scope); ruff run by hand there flags `print` (T201) and formatting, as `paper_arithmetic.py` also uses `print`.
- Small doc fixes in touched files: README Datasets table restructured; PROJECT_STATE wording about "owner must source manually" and the retired ada host removed.

---

## Handover

**State after:** NSL-KDD raw files are in `data/raw/nsl_kdd/`, integrity script exits 0, provenance recorded with per-file origin_status. CLAUDE.md §2b has rules 5 and 6.

**Next task:** M2a, NSL-KDD only: `data/nsl_kdd.py` with the shared loader return contract (ARCHITECTURE §data), unit tests on a tiny synthetic fixture, and a verification script that checks DEV-16 (about 40% of Train+ union Test+) and the Q4 H-nobalance cleaning test against the real files in `data/raw/nsl_kdd/`.

**New blockers:** none. The official pages of the other three datasets are unchecked.

**Questions opened / closed:** none opened; DEV-16's line-count recall is confirmed (class counts still open for M2a).

## Checklist

- [x] Start-of-session tree and .git lock check recorded; no out-of-band changes (clean)
- [x] `PROJECT_STATE.md` rewritten (not appended) and still under 200 lines (125)
- [x] `RESULTS.md` appended (N/A: no runs)
- [x] `docs/ROADMAP.md` boxes ticked (N/A: M2 loader not built; no box covers acquisition)
- [x] `docs/DEVIATIONS.md` updated (DEV-16 amendment)
- [x] Committed, message explains *why*
