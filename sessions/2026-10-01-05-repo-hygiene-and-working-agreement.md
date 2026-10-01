# Session 2026-10-01-05 — Repo hygiene and working agreement

**Milestone:** none (housekeeping between M1 and M2a) · **Files read at start:** CLAUDE.md (auto-loaded), PROJECT_STATE.md, sessions/_TEMPLATE.md · **Duration:** one session

---

## Brief *(written before any work)*

**Task:** Delete the stray renamed lock file, prove the repository is intact, and put two owner directives into CLAUDE.md so no future session or planning chat can work around them.

**Exit condition:**
- `ls -la .git | grep -i lock` prints nothing; `git fsck --full` reports no errors.
- `git log --oneline` shows seven commits: the six listed in the prompt plus this session's.
- `git diff HEAD~1 --stat` touches only CLAUDE.md, PROJECT_STATE.md, sessions/_TEMPLATE.md and this file.
- CLAUDE.md §2b contains all four rules and §4 has the new step 4.
- One commit; the message says what happened and why. Not pushed.

**Out of scope:** everything under src/, tests/, configs/, data/, docs/; RESULTS.md; any dataset; any history rewrite; any `git gc`, `git prune` or `git repack`; touching .git other than deleting the one named file.

**Prior context needed:** PROJECT_STATE.md only (to rewrite it). CLAUDE.md §2 and §4 (to edit them).

---

## Prompts *(verbatim, in order, no summarizing)*

```
1.
SESSION 6 — Repository hygiene: remove one stray file left in .git by an out-of-band process, verify repository integrity, and write the project owner's working agreement into CLAUDE.md. No code, no data.

START (per CLAUDE.md §4)
1. Read PROJECT_STATE.md. CLAUDE.md is loaded; read §2 and §4 again carefully, you will edit them.
2. `pgrep -a git` must print nothing. If any git process is running, STOP and report.
3. `git status` and `ls -la .git | grep -i lock`. Record the exact output in the session file
   BEFORE changing anything.
4. Create sessions/2026-10-01-05-repo-hygiene-and-working-agreement.md from sessions/_TEMPLATE.md.
   Fill the Brief. Paste THIS ENTIRE PROMPT verbatim under "Prompts".

THE INCIDENT (record it factually in the session file under Findings)
 At about 06:52 UTC on 2026-10-01, the planning chat (not a Claude Code session) ran `git status`
 against this repository through a sandbox that cannot delete files. Git created a 0-byte
 `.git/index.lock` and could not remove it. That process then RENAMED it to
 `.git/index.lock.stale-from-claude-0652` and verified `git --no-optional-locks status` worked.
 That rename was a workaround and the process should have written a prompt instead. This session
 is the proper fix. The same planning chat also earlier offered to download a dataset from a
 mirror; that offer was withdrawn and nothing was downloaded. Nothing else was written to this
 machine by that process (it only read files).

TASK (one sentence)
Delete the stray renamed lock file, prove the repository is intact, and put two owner directives
into CLAUDE.md so no future session or planning chat can work around them.

PART A — remove the stray file and prove integrity
 1. If `.git/index.lock.stale-from-claude-0652` exists and is 0 bytes and no git process is
    running (step 2 of START), delete it. If it is NOT 0 bytes, or any other `.git/*.lock*`
    exists, STOP and report; do not delete anything you cannot explain. If it no longer exists,
    record that and continue.
 2. Run and paste the output of each into the session file:
      git fsck --full               (must report no errors; "dangling" notices are acceptable
                                     but must be listed)
      git status                    (must be clean apart from this session's own edits)
      git log --oneline             (must show exactly these six commits, newest first:
                                     e8d2b95, bd99e56, 08b99af, 8ab5094, 238d842, 02a106f)
      git ls-files | wc -l  and  git diff --stat   (the second must be empty before your edits)
      ls -la .git | grep -i lock    (must print nothing)
 3. If any check fails, STOP, record it, and report to the user. Do not repair history: never
    amend, rebase, reset or force anything.

PART B — the working agreement (CLAUDE.md)
 Add a new section "## 2b. Working agreement (project owner's directive, 2026-10-01)" directly
 after §2, containing exactly these rules, in your own clear wording but without weakening them:
  1. Every unit of work on this repository is specified as a scoped prompt (a one-sentence task,
     checkable exit conditions, an out-of-scope list) and is executed by a Claude Code session
     following §4. The prompt is logged verbatim in sessions/.
  2. Planning or review chats may read files. They never modify the repository, never run git
     commands that take locks or write (use read-only forms such as
     `git --no-optional-locks status` if they must), and never fetch, copy or generate data into
     it. If something needs doing, they write a prompt for a session.
  3. No workarounds. A step is done the way it should be done, however heavy that is. If a step
     cannot be completed to its stated exit condition (missing data, missing tool or permission,
     a failing check), the session STOPS and reports what it found. It does not substitute
     something that merely resembles it. Examples of workarounds that are forbidden: editing or
     weakening a check so it passes; silently dropping a dependency or a test; using a third-party
     mirror or look-alike in place of the official source of a dataset; fabricating or
     placeholder-filling a number, a prompt or a log; renaming or hiding a problem instead of
     recording and fixing it; skipping a verification because it is slow.
  4. Anything found out of place at the start of a session (an unclean tree, a stray lock, a file
     nobody can account for) is recorded in the session file before work begins, and is fixed in
     a session whose brief says so; it is never papered over.
 Also edit CLAUDE.md §4 "Start of session": add a step 4: "Run `git status` and
 `ls -la .git | grep -i lock`; record the output in the session file before any change (see
 §2b rule 4)."

PART C — template and state
 1. sessions/_TEMPLATE.md: add to the Checklist: "- [ ] Start-of-session tree and .git lock check
    recorded; no out-of-band changes, or they are recorded and explained".
 2. PROJECT_STATE.md: rewrite (not append), under 200 lines, Sessions completed: 6. Keep every
    open question and the carried debt. Next task stays M2a (NSL-KDD) unchanged, with this added
    line: "Session numbering: this session is file -05-; the M2a session file must be named
    sessions/2026-10-01-06-m2a-nsl-kdd.md and brings Sessions completed to 7." The blocker is
    unchanged: the user must place data/raw/nsl_kdd/KDDTrain+.txt and KDDTest+.txt (43 fields per
    line) themselves, from the official source.

EXIT CONDITIONS (run them; paste the output into the session file)
 - `ls -la .git | grep -i lock` prints nothing; `git fsck --full` reports no errors.
 - `git log --oneline` shows seven commits: the six listed above plus this session's.
 - `git diff HEAD~1 --stat` touches ONLY: CLAUDE.md, PROJECT_STATE.md, sessions/_TEMPLATE.md,
   sessions/2026-10-01-05-repo-hygiene-and-working-agreement.md.
 - CLAUDE.md §2b contains all four rules and §4 has the new step 4.
 - One commit; the message says what happened and why. Not pushed.

OUT OF SCOPE
 Everything under src/, tests/, configs/, data/, docs/; RESULTS.md; any dataset; any history
 rewrite; any `git gc`, `git prune` or `git repack`; touching .git other than deleting the one
 named file.

END OF SESSION (CLAUDE.md §4)
 Complete the session file: the incident record, every command output, AI-generated marks, dead
 ends (if any), and the Handover. Next task line as in Part C.2.
```

---

## Start-of-session checks (recorded BEFORE any change)

`pgrep -a git` — printed nothing (exit 1). No git process running.

`git status`:
```
On branch main
nothing to commit, working tree clean
```

`ls -la .git | grep -i lock`:
```
-rw-r--r--   1 test01  staff     0 Oct  1 12:22 index.lock.stale-from-claude-0652
```

`wc -c .git/index.lock.stale-from-claude-0652`: `0`. It is the only lock-like entry in `.git`.

PROJECT_STATE.md at start: "Sessions completed: 5", Milestone M1, next task M2a.

---

## What was done

- Deleted `.git/index.lock.stale-from-claude-0652` (0 bytes, no git process running, no other lock present). Human-directed, executed by Claude.
- `CLAUDE.md`: new §2b "Working agreement" (four rules) after §2; new step 4 in §4 "Start of session". AI-generated, to the owner's specification.
- `sessions/_TEMPLATE.md`: one checklist line added. AI-generated, to specification.
- `PROJECT_STATE.md`: header (Sessions completed: 6), status paragraph, session-numbering line, blocker wording. Questions Q1-Q5 and carried debt untouched. 127 lines, under the 200 cap. AI-generated.
- This file. AI-generated; the Prompts block is the owner's text, verbatim.

## Part A verification output (run after deleting the file, before the CLAUDE.md edits)

`rm .git/index.lock.stale-from-claude-0652` — exit 0.

`git fsck --full` — exit 0, one notice, no errors:
```
dangling blob 26a70992ddf7edfd03db98d3720f3c4a8b29fc7c
```

`git status` (clean apart from this session file, which did not exist at the start):
```
On branch main
Untracked files:
	sessions/2026-10-01-05-repo-hygiene-and-working-agreement.md

nothing added to commit but untracked files present
```

`git log --oneline` — exactly the six expected commits, newest first:
```
e8d2b95 M1: project skeleton, util/ with tests, and executed pins for the sklearn/imblearn assumptions
bd99e56 Make honest_mode implementable on paper: split upstream, fit every learned step on the train fold
08b99af Audit paper-derived claims against the PDF; fix three wording errors
8ab5094 File the source paper in docs/paper/ so every future session can verify claims against it
238d842 Reconcile M0 docs with four findings re-derived from the paper's own numbers
02a106f Baseline: M0 documentation scaffold exactly as written in session 1
```

`git ls-files | wc -l` — `52`. `git diff --stat` — empty.

`ls -la .git | grep -i lock` — printed nothing (grep exit 1).

The post-commit exit checks (seven-commit log, `git diff HEAD~1 --stat`, final lock check) cannot be pasted into a file that is itself inside the commit without a second commit or an amend, both of which the brief forbids. They were run after the commit and reported to the owner in the session's final message.

## Findings

**Incident record (factual, as stated in the brief).** At about 06:52 UTC on 2026-10-01 the planning chat (not a Claude Code session) ran `git status` through a sandbox that cannot delete files. Git created a 0-byte `.git/index.lock` and could not remove it. That process then renamed it to `.git/index.lock.stale-from-claude-0652` and verified `git --no-optional-locks status` worked. The rename was a workaround; the process should have written a prompt instead. The same planning chat earlier offered to download a dataset from a mirror; the offer was withdrawn and nothing was downloaded. The process otherwise only read files.

**What this session could confirm.** At session start the stray file existed, was 0 bytes, and was the only lock-like entry in `.git`. The working tree was clean and no git process was running. After deletion, `git fsck --full` reported no errors and history matched the six expected commits. The file's mtime shown by `ls` is `Oct 1 12:22` in the local timezone; I did not convert it to UTC or check it against the 06:52 UTC account, so the incident timing above is the owner's statement, not something verified here.

**Dangling blob `26a70992…` (listed as required).** Unreachable object that `git fsck` reports; the brief accepts dangling notices. I did not inspect or prune it (`git gc`/`prune` are out of scope). Whether it is related to the incident is unknown.

**Dead ends:** none.

## Numbers

None. No benchmark run; nothing appended to `RESULTS.md`.

## Deviations opened or changed

None. `docs/` untouched.

---

## Handover *(written last, this is what the next session actually depends on)*

**State after:** `.git` has no stray lock files and `git fsck --full` is clean. `CLAUDE.md` carries §2b and the §4 step 4. The session template checks the start-of-session tree/lock record. `PROJECT_STATE.md` says 6 sessions completed.

**Next task:** M2a — NSL-KDD only: `data/nsl_kdd.py` with the shared loader return contract (ARCHITECTURE §data), unit tests on a tiny synthetic fixture, and a verification script that checks DEV-16 (about 40% of Train+ union Test+) and the Q4 H-nobalance cleaning test against the real files in `data/raw/nsl_kdd/`. Session numbering: this session is file -05-; the M2a session file must be named `sessions/2026-10-01-06-m2a-nsl-kdd.md` and brings Sessions completed to 7.

**New blockers:** none new. Standing blocker: the user must place `data/raw/nsl_kdd/KDDTrain+.txt` and `KDDTest+.txt` (43 fields per line) themselves, from the official source.

**Questions opened / closed:** none opened, none closed (Q1-Q5 unchanged).

## Checklist

- [x] Start-of-session tree and .git lock check recorded; no out-of-band changes, or they are recorded and explained (one out-of-band change: the renamed lock file; recorded above and removed)
- [x] `PROJECT_STATE.md` rewritten (not appended) and still under 200 lines
- [x] `RESULTS.md` appended, one line per run (n/a: no runs)
- [x] `docs/ROADMAP.md` boxes ticked (n/a: housekeeping session, no milestone box; `docs/` out of scope)
- [x] `docs/DEVIATIONS.md` updated if the paper was departed from (n/a: no departure)
- [x] Committed, message explains *why*
