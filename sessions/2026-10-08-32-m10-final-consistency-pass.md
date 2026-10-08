# Session 2026-10-08-32 — M10: final consistency pass (documentation sync; no new experiments)

**Milestone:** M10 *as named in the brief* (a documentation sync; not the stretch milestone "M10, offline adversarial robustness" of `docs/ROADMAP.md`, see Findings) · **Files read at start:** CLAUDE.md, PROJECT_STATE.md, the M9 session file, `README.md`, `docs/{AUTHORSHIP,OPEN_ITEMS,ROADMAP,FINDINGS (section h)}.md`, `docs/authorship_sessions.csv`, `docs/doc_claims.csv`, `REPRODUCING.md`, `docs/report/` (main.tex and the sections), `scripts/{build_docs,check_docs}.py`, `src/apt_ids/bench/{docs_check,docs_blocks}.py` (the parts that matter), DEV-38 (+ Am. 1, 2) · **Duration:** _

---

## Start-of-session state (CLAUDE.md §2b rule 4)

`git status`: "On branch main, nothing to commit, working tree clean", HEAD `288858e`. `ls -la .git | grep -i lock`: no output. `make check-docs` before any change: 5 documents, 35 generated blocks, 37 registry claims, 0 issues. Nothing out of place.

## Brief

**Task:** Bring README, AUTHORSHIP, OPEN_ITEMS, the report skeleton, REPRODUCING, ROADMAP and PROJECT_STATE in line with the finished M9 study, and run the final consistency checks, without any new experiment or number.

**Exit condition:** the seven items of the prompt done; `make check-docs` (generated blocks, claims registry = number trace, links, paths, LaTeX syntax, privacy) exit 0 with the new text; `make lint`, mypy and the full tests green; a secrets / PII scan over every tracked file reported with its command; repository size and the five largest tracked files reported; `PROJECT_STATE.md` <= 200 lines; tree clean; nothing pushed.

**Out of scope:** any run or re-run, any new number, other datasets, pushing, a LICENSE, deciding any owner-only question, editing the frozen evidence scripts or their sidecars, `data_cic_ids2017.py --write-sidecar`.

**Prior context needed:** the M8 session file (the document tooling, DEV-37) and the M9 session file / DEV-38 (the numbers).

---

## Prompts *(verbatim, in order, no summarizing)*

```
1.
SESSION: M10 — final consistency pass (documentation sync; no new experiments)

Read first: CLAUDE.md, PROJECT_STATE.md, docs/FINDINGS.md (section (h) from M9), README.md, docs/AUTHORSHIP.md, docs/OPEN_ITEMS.md, docs/ROADMAP.md, REPRODUCING.md, the M8 and M9 session files, DEV-37 and DEV-38 (+ amendments). Log this prompt verbatim in a new sessions/ file per repo convention. §2b rule 5 applies; NAMING RULE: if an identifier named here does not exist, find it by description; only stop if it truly does not exist. No new experiments, no re-runs, no new numbers; every number comes from committed files by code or traceable reference.

1. README.md: add the M9 headline finding to the headline list with its evidence tag and file pointer, worded as "under this construct" (CIC-IDS2017, day-split, unseen attack families): A1 TPR@1%FPR X0 / X1 / X2, the families essentially missed (Bot, PortScan), and the three hypothesis outcomes (H-port NOT SUPPORTED, H-weight NOT SUPPORTED, H-threshold SUPPORTED). State the limitation: one dataset, one split design, 3 model seeds, deterministic splits. Do not claim the paper is wrong.
2. docs/AUTHORSHIP.md: add the M9 and M10 sessions to the per-session table (regenerate the table from sessions/ by the existing script if there is one), keeping the decision-maker column truthful (owner chose to take one more step; planner chat designed M9; Claude Code implemented and ran it).
3. docs/OPEN_ITEMS.md: update with the M9 outcomes (what remains: other datasets for the cross-day study, CSE day split, other repairs, near-duplicate analysis, extra seeds), the renumbering of the stretch milestone to M12, and the owner-only decisions (push/remote, LICENSE, visibility, publication, filling the TODO-owner placeholders in docs/report/).
4. docs/report/: add the M9 section skeleton (inputs from results/tables or results/analysis m9 CSVs and the m9 figures), same minimal-prose rule as M8, placeholders marked TODO-owner.
5. REPRODUCING.md: add the M9 commands, compute used (from the session file), and the Slurm resource note (--mem=14G yields 5 CPUs; two jobs at a time).
6. Checks: run the number-trace script from M8 over all documents including the new text; run make lint, mypy, the full tests, the relative-link check, and a final scan that no email address, registration detail, token or tokenised URL appears in any tracked file (report the scan command and result). Report the total repo size and the five largest tracked files again.
7. PROJECT_STATE.md (<=200 lines): mark the project complete pending owner review, list the owner-only decisions, and keep the known debt list. Tree clean at the end; nothing pushed; do NOT run data_cic_ids2017.py --write-sidecar.

REPORT (short): commit hashes; test count; the number-trace result (any untraced number); the secrets/PII scan result; repo size; owner-only decisions list; anything you stopped for.
```

---

## What was done

All AI-generated (Claude Code, Sonnet 5.5); nothing human-edited.

- `README.md`: headline 10 (M9, `measured`, "under this construct", pointer to FINDINGS (h) and `results/analysis/m9_*.csv`), the old limits item is now 11, the scope list names the cross-day study. The three numbers (A1 TPR at 1% FPR on X0 / X1 / X2) and "1% FPR", "70:30" are registered in `docs/doc_claims.csv` and checked against `results/analysis/m9_gap.csv`, `configs/m9_crossday.yaml` and `docs/DEVIATIONS.md`.
- `docs/authorship_sessions.csv` (CRLF kept) and, by `scripts/build_docs.py`, the per-session table of `docs/AUTHORSHIP.md`: session 31 gets the owner's decision to take one more step (stated in this session's prompt; the session 31 file does not say it), session 32 is added (planner chat: scope and checks; Claude Code: all edits).
- `docs/OPEN_ITEMS.md`: M9 outcome paragraph, G3 / G5 updated, new G12-G15, D11 / G11 explain the M12 renumbering, new D13 (TODO-owner placeholders and whether M9 goes in the write-up), D12 and H11 updated with the scan result, new H12 (name collision).
- `docs/report/sections/cross_day_generalization.tex` (new, no numbers, TODO-owner markers, the four `m9_fig*` figures, the seven CSVs named as inputs) and its `\input` in `main.tex`. Compiled with tectonic to the scratchpad: exit 0, layout warnings only (overfull boxes from long file names, like the older sections).
- `REPRODUCING.md`: M9 bullet in Level 1, the M9 row in the Level 2 table (counts-only, per-unit and report commands), an M9 compute paragraph (wall time per unit job, peak memory, `n_jobs`, quoted from the M9 session file and DEV-38 Am. 2, registered in the claims file) and the Slurm note (`--mem=14G` gives 5 CPUs, two jobs at a time; a first 15G submission gave 6 CPUs, one job, cancelled).
- `docs/ROADMAP.md`: current-state line and an entry for this pass. `docs/DEVIATIONS.md`: Amendment 2 to DEV-37. `PROJECT_STATE.md` rewritten (176 lines): complete pending owner review, the owner-only decisions, debt list kept and extended.
- Code: `gen_figures` in `src/apt_ids/bench/docs_blocks.py` and one test in `tests/unit/test_docs_blocks.py` (see Findings). No other source file.

## Findings

- **Real inconsistency found and fixed:** the generated figure table in `REPRODUCING.md` had family rows summing to 55 and a total of 59 (the `m9_fig*` files matched no family). Fixed in the generator; the block now lists `m9_fig | 4`.
- **Brief-versus-record notes (decided, not stops):** (1) "the M9 and M10 sessions" in the AUTHORSHIP item: M9 already had its row (session 31); the row was amended and session 32 added. (2) The brief's "M10" collides with the stretch "M10" in the roadmap; both names kept, recorded as H12. (3) "the number-trace script from M8" = `scripts/check_docs.py` (`make check-docs`); it scans the five Markdown documents, not the `.tex` files (those carry no numbers by construction) and not `PROJECT_STATE.md`, `ROADMAP.md` or the session files. (4) "regenerate the table from sessions/ by the existing script" = `scripts/build_docs.py`, driven by `docs/authorship_sessions.csv` for the two judgement columns.
- **Privacy scan: not clean, as expected from H11; nothing new.** Command (also in `.claude`-free form, runs from the repository root):
  `git ls-files -z | grep -zv '\.\(png\|pdf\)$' | xargs -0 grep -IcE '[A-Za-z0-9._%+-]+@[A-Za-z0-9-]+\.[A-Za-z]{2,}|sharepoint\.com/:|[?&](e|token|sig|key|sv|se|X-Amz-[A-Za-z]+)=[A-Za-z0-9_%-]{4,}|/Users/[A-Za-z]|/home[0-9]?/[a-z]|ghp_[A-Za-z0-9]{10}|AKIA[0-9A-Z]{12}|xox[bp]-|BEGIN [A-Z ]*PRIVATE KEY|Bearer [A-Za-z0-9._-]{12}|iiit\.ac\.in' | grep -v ':0$'`
  Result before this session's commits: matches in 11 files: `docs/evidence/provenance/unsw_nb15.json` (15: a tokenised UNSW share URL, a dataset author's university account, the owner's cluster home path), the session files of sessions 06, 07, 08, 11, 13, 18, 22, 23 (the owner's cluster login in 06 / 07 / 08, a home path in 07 / 11 / 13, the cluster host name in 18 / 22 / 23) and two synthetic fixtures in `tests/unit/test_docs_blocks.py` and `tests/unit/test_docs_check.py` (fake addresses for the privacy-check tests). All but the fixtures and the host-name-only hits are the items H11 already lists. No registration form content is in any tracked file (the CIC-IDS2017 provenance says only that the owner completed the form; no field values). **No match in any document written or changed in M8, M9 or this session** (re-run at the end, below). Not edited: the session files are an append-only archive, the provenance JSON is read by the integrity script, and removing the items from history is irreversible (CLAUDE.md section 2b rule 5b, `docs/OPEN_ITEMS.md` D12). Outside the files: all 78 commits carry the owner's personal e-mail address as git author (metadata; now stated in H11).
- A first pattern without a top-level-domain requirement matched `tpr@1%fpr` in 30 `RESULTS.md` lines (false positives); the pattern above requires a domain.
- **Not done, on purpose:** the ROADMAP box states of M2-M7 (H4) and the Makefile targets `repro` / `honest` / `data` (H1) were not touched; reconciling them is a scoped task, not a wording fix.

## Numbers

None new. **Final scan (end of session, working tree):** the same 11 files, the same counts as at the start (15 / 7 / 11 / 1 / 2 / 1 / 1 / 1 / 1 / 2 / 2); the privacy pattern over the documents and report files this pass wrote or changed (README, REPRODUCING, FINDINGS, AUTHORSHIP, OPEN_ITEMS, ROADMAP, PROJECT_STATE, both CSVs, `docs/report/`, the M8, M9 and this session file) matched nothing. **Repository size** (tracked blobs at `4c01c23`, from the generated block in `docs/OPEN_ITEMS.md` section 4): 544 files, 35.14 MB (33.29 MB at the M8 start); `.git` directory 22 MB. Five largest tracked files: `docs/paper/saini2023-hybrid-ensemble-apt.pdf` 4.20 MB, `results/tables/provenance.csv` 0.62, three SHAP swarm SVGs of CIC-IDS2017 0.55 / 0.54 / 0.53 (unchanged from M8). The git history holds 79 commits up to `4c01c23`, all with the Co-Authored-By trailer.
 Tests: 795 passed (`pytest -o addopts="" -W ignore`; 794 at the end of M9 plus one), `tests/integration`: 6 passed, 3 skipped (raw data absent for those three). `make lint` and mypy clean. `make check-docs`: 5 documents, 35 generated blocks, 44 registry claims (0 not machine-checked), 48 relative links, 252 named paths, 0 issues.

## Deviations opened or changed

DEV-37 Amendment 2 (content, the `gen_figures` fix, the name collision). Nothing else.

---

## Handover

**State after:** the documents agree with the committed M9 results; the project is complete pending the owner's review and decisions; nothing pushed; no LICENSE.

**Next task:** Owner review (`docs/AUTHORSHIP.md` section 3), the owner-only decisions in `docs/OPEN_ITEMS.md` section 1 (D1-D5, D9, D10, D12, D13), and the report prose. A further session starts only from a new scoped prompt; candidates are in `docs/OPEN_ITEMS.md` (G1-G15, H1-H12).

**New blockers:** none.

**Questions opened / closed:** none.

## Checklist

- [x] Start-of-session tree and .git lock check recorded
- [x] `PROJECT_STATE.md` rewritten and under 200 lines
- [x] `RESULTS.md` appended (nothing to append: no run)
- [x] `docs/ROADMAP.md` ticked
- [x] `docs/DEVIATIONS.md` updated (DEV-37 Am. 2)
- [x] Committed (two commits: content `4c01c23`; then the pins of the generated size and attribution blocks moved to `4c01c23`, the sizes and the final scan recorded below)
