# Session 2026-10-01-07 — Acquire NSL-KDD via ada-gw1 (re-run of the stopped session 06)

**Milestone:** M2 prerequisite (data acquisition) · **Files read at start:** same as session 06 (CLAUDE.md, PROJECT_STATE.md, sessions/-05- and -06-, README Datasets, ROADMAP M2, paper_arithmetic.py) · **Duration:** one session

---

## Brief *(written before any work)*

**Task:** Download the official NSL-KDD distribution on ada-gw1 (keyless SSH), copy it into `data/raw/nsl_kdd/`, and record provenance and integrity as executed evidence.

**Exit condition:** as in `sessions/2026-10-01-06-data-acquisition-nsl-kdd-ada.md` Brief, with ada host `ada-gw1.iiit.ac.in`: archive hashes equal on both machines; `docs/evidence/provenance/nsl_kdd.json`; `nsl_kdd_integrity.py` exits 0 with a sidecar; data ignored by git; docs updated; one commit. Or a recorded STOP.

**Out of scope:** same as session 06 (no ~/.ssh or known_hosts, no scheduler, no installs, no other users' homes, nothing heavy on the login node, no mirrors, no class distributions, no src/tests/configs/RESULTS/DEVIATIONS).

**Prior context needed:** session 06 file (the full SESSION 7 prompt, which still governs every step, hard rule and exit code).

---

## Prompts *(verbatim, in order, no summarizing)*

```
1.
use this command 
ssh sukhraj.singh@ada-gw1.iiit.ac.in
```

Interpretation (recorded, not part of the prompt): this answers the blocker in session 06 by naming `ada-gw1.iiit.ac.in` as the host. The SESSION 7 prompt in session 06's file (Steps A-G, hard rules, STOP HANDLING, final report) is otherwise unchanged and still applies, including `-o BatchMode=yes -o ConnectTimeout=15`; the user's command omitted those options and they were kept. The login-node limits from the user's ada note (1 CPU core, 2 GB RAM, no compilers) apply.

---

## Start-of-session checks (recorded BEFORE any change)

Local tree at start of this re-run: HEAD `9569511`, `git --no-optional-locks status --porcelain` empty, no lock files, `data/raw/nsl_kdd` absent (state left by session 06's commit).

## Step A — SSH gate: passed

```
$ ssh -o BatchMode=yes -o ConnectTimeout=15 sukhraj.singh@ada-gw1.iiit.ac.in 'hostname; whoami; date -u +%FT%TZ; uname -sr; echo "$HOME"'
ada-gw1.iiit.ac.in
sukhraj.singh
2026-10-01T07:28:30Z
Linux 5.14.0-687.53.1.el9_8.x86_64
/home2/sukhraj.singh
exit=0
```
Session 06's timeout on `ada.iiit.ac.in` is thereby explained as most likely the retired login node (consistent with the user's note); not independently confirmed.

## Step B — Discovery on ada-gw1 (read-only)

- `$HOME` = `/home2/sukhraj.singh`; `df -h`: 50G size, 21G used, 30G avail (NFS `ada5:/home2/sukhraj.singh`). `quota -s`: filesystem `192.168.10.1:/share1`, space 3672K, quota 25000M, limit 27000M, files 554 (quota 3000, limit 3200). Observation for later large datasets: the files quota (3000) is tight for CSE-CIC-IDS2018-style many-file layouts; space quota is fine.
- `ls -la $HOME` listed entries only (no file contents read). Contains project dirs unrelated to this work (e.g. `a2`, `bsfr-sh`, `independent_study`, `meltwater`, `perf_bench`) and dotfiles; I did not open any of them.
- `timeout 60 find "$HOME" -maxdepth 5 \( -iname '*nsl*' -o -iname '*kdd*' \) -print`: **no output**.
- Top level of `/`: afs bin boot data3 dev etc home home2 lib lib64 media misc mnt net opt proc root run sbin share1 share2 share3 share6 share7 software srv sys tmp usr var. From `df -h`, the only mount named as datasets is `172.16.0.9:/data/datasets` mounted at `/share7` (29T, 20T used). `/share7` contains one directory, `dataset_backups`.
- `find /share7 -maxdepth 3` for `*nsl*`, `*kdd*`: **no output**. Same for `*cic*`, `*unsw*`, `*ids201*`: **no output** (so no CIC-IDS2017, CSE-CIC-IDS2018 or UNSW-NB15 there either).
- `ls -l /share7/dataset_backups` (first 40 lines only): vision/robotics datasets (KITTI, Cityscapes, nuscenes, Matterport3D, etc.), no network-security data seen in those 40 lines. Remaining entries were not listed; the bounded find above covers the rest to depth 3.
- No README/notes files beside any candidate, because there are no candidates.
- Local touch on ada: temporary files `/tmp/nsl_page_*.html`, `/tmp/nsl_p2_*.html`, `/tmp/nsl_p3_*.html` were created by `curl` and removed in the same command. `$HOME/apt-ids-acquisition/` was NOT created.

## STOP — Step C: the official page offers no download

`curl -fsSL --max-time 30 https://www.unb.ca/cic/datasets/nsl.html` on ada-gw1 returned the page (exit 0, 70,055 bytes). Its content, copied from the fetched HTML:

- Heading `ISCX NSL-KDD dataset 2009` followed immediately by: **"We apologize, this dataset is no longer available."**
- A "Data files" list naming KDDTrain+.ARFF/.TXT, KDDTrain+_20Percent.ARFF/.TXT, KDDTest+.ARFF/.TXT, KDDTest-21.ARFF/.TXT as plain text list items, **not links**.
- Terms, verbatim: "You may redistribute, republish, and mirror the ISCX NSL-KDD dataset in any form. However, any use or redistribution of the data must include a citation to the NSL-KDD dataset and the paper referenced below."
- Reference given: M. Tavallaee, E. Bagheri, W. Lu, A. Ghorbani, "A Detailed Analysis of the KDD CUP 99 Data Set", CISDA 2009 (link https://ieeexplore.ieee.org/document/5356528).
- Registration/form/login: none stands in front of a download, because there is no download. Extracting every URL in the HTML that matches nsl|kdd|205.|cicdataset|datasets/|download|zip|gz|tgz|txt|arff|csv returned only the page itself and two navigation links (`datasets/index.html`, `datasets/android-validation.html`).

So Step C step 1 yields **no download link**; steps 2 and 3 cannot be performed (nothing to test or fetch). Step D (fallback) is for the case "ada cannot reach the official URL": ada reaches it fine; and Step D has no candidate anyway (Step B found none). Per CLAUDE.md §2b rule 3 and the prompt, the session stops. Not done, deliberately: using a mirror (Kaggle, GitHub, HuggingFace, pip/conda packages), the original KDD'99 source, or a link from another page. The page's licence permits mirroring, but the prompt forbids mirrors and the choice of an alternative source is the owner's.

**Dead ends:** none besides the above.

## What was done

- New session file (this one), AI-generated; Prompts block is the owner's text verbatim.
- Steps A, B, and C step 1 executed on ada-gw1; nothing created on ada that remains.
- `PROJECT_STATE.md`: blocker rewritten. AI-generated.
- Not done: Steps C2-C3, D, E, F, G (no `data/raw/nsl_kdd/`, no provenance JSON, no integrity script, no README/tag edits).

## Findings

1. `ada.iiit.ac.in` timeout (session 06) is resolved by using `ada-gw1.iiit.ac.in`; BatchMode key login works there and the host key was already trusted (no prompt).
2. **The official NSL-KDD page no longer offers the dataset** ("We apologize, this dataset is no longer available."). The files are listed but unlinked. This contradicts the README's and the prompt's premise that an official download exists, and it was unknown to the planning docs.
3. Nothing in `/home2/sukhraj.singh` or the shared datasets root `/share7` matches nsl/kdd/cic/unsw.
4. The page's own licence text explicitly permits redistribution and mirroring with citation; that is relevant to the owner's choice of a documented-origin alternative, but it does not itself make any particular mirror "official".
5. Ada quota note: files quota 3000 (limit 3200) may matter for many-file datasets.

## Numbers

None. No benchmark; no `RESULTS.md` line.

## Deviations opened or changed

None. (If the owner later picks a non-official-page source, that is an acquisition-provenance decision for `docs/evidence/provenance/nsl_kdd.json` `origin_status`, not a paper deviation.)

---

## Handover *(written last, this is what the next session actually depends on)*

**State after:** NSL-KDD is NOT acquired. `data/raw/nsl_kdd/` does not exist. Ada access via `ssh -o BatchMode=yes -o ConnectTimeout=15 sukhraj.singh@ada-gw1.iiit.ac.in` works.

**Next task:** Owner decision needed (see blocker). Then a new acquisition session whose prompt names the chosen source; M2a (`sessions/2026-10-01-08-m2a-nsl-kdd.md`, or next free number) follows only after acquisition succeeds.

**New blockers:** The official source has withdrawn the dataset. Owner must choose, and name explicitly: (a) another documented-origin source they accept as "official enough" (the prompt currently forbids mirrors, so the prompt must be amended by the owner); (b) place the four NSL-KDD files themselves from a copy they already hold; (c) obtain the files from the paper authors / their institution; (d) drop NSL-KDD and say how DEV-16/Q4 should be handled. This session chose none of them.

**Questions opened / closed:** none opened or closed (Q1-Q5 unchanged), but Q4/DEV-16 checks depend on this blocker.

## Checklist

- [x] Start-of-session tree and .git lock check recorded; no out-of-band changes, or they are recorded and explained (clean, none)
- [x] `PROJECT_STATE.md` rewritten (not appended) and still under 200 lines
- [x] `RESULTS.md` appended, one line per run (N/A: no runs)
- [x] `docs/ROADMAP.md` boxes ticked (N/A)
- [x] `docs/DEVIATIONS.md` updated if the paper was departed from (N/A)
- [x] Committed, message explains *why*
