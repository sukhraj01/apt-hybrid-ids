# Session 2026-10-07-30 — M8: write-up skeleton (README, REPRODUCING, FINDINGS, AUTHORSHIP, LaTeX report skeleton, open items)

**Milestone:** M8 of ROADMAP · **Files read at start:** CLAUDE.md, PROJECT_STATE.md, docs/ROADMAP.md, docs/PAPER_NOTES.md, DEVIATIONS.md (headings and DEV-01/06/07/15/23/33-36 bodies), README.md, the M7b session file, `results/tables/*`, `results/analysis/*` (headers and samples), `bench/tables.py` · **Duration:** _

---

## Start-of-session state (CLAUDE.md §2b rule 4)

`git status --short`: no output (clean, branch main, HEAD `c8c5a1f`). `ls -la .git | grep -i lock`: no output. Working tree size 5.7 GB (data/raw is git-ignored), `.git` 20 MB, 477 tracked files. No LaTeX toolchain on the Mac (`latexmk`, `pdflatex` not found). Nothing out of place.

## Brief

**Task:** Write the documentation skeleton (README, REPRODUCING, FINDINGS, AUTHORSHIP, a LaTeX report skeleton, OPEN_ITEMS) from committed evidence only, with a tested script that traces every generated number to its CSV/log and checks relative links.

**Exit condition:** DEV-37 committed before the documents; the six deliverables exist; `scripts/check_docs.py` exits 0 (generated blocks equal a fresh regeneration, listed hand-typed numbers re-verified, links resolve) and is covered by unit tests; `make lint`, mypy and the full test suite green; ROADMAP M8 ticked, DEV-37 closed, PROJECT_STATE.md (<= 200 lines) updated; tree clean; no experiment, re-run or new number.

**Out of scope:** any run, any new number, any LICENSE, any push or remote, frozen evidence scripts, `data_cic_ids2017.py --write-sidecar`, committing data or model artifacts, personal data (email, registration details, tokenised URLs).

**Prior context needed:** DEV-01/06/07/08/15, DEV-23, DEV-33..36, the M5-M7b session files (via their Findings).

---

## Prompts *(verbatim, in order, no summarizing)*

```
1.
SESSION: M8 — write-up skeleton: README, REPRODUCING, FINDINGS, AUTHORSHIP/AI-assistance record, LaTeX report skeleton, open-items list

Read first, in order: CLAUDE.md (§1-§2b, §7), PROJECT_STATE.md, docs/ROADMAP.md, docs/ARCHITECTURE.md, docs/PAPER_NOTES.md, docs/DEVIATIONS.md (DEV-01..DEV-36), RESULTS.md, every file under sessions/, results/tables/*, results/analysis/*, results/figures/*, git log (all commits). Log this prompt verbatim in a new sessions/ file per repo convention. Use the ROADMAP heading M8 (tick under it).

DECISION RIGHTS: §2b rule 5 applies. Solve tactical problems yourself. This session is documentation only: NO new experiments, NO re-runs, NO new numbers. Every number in any new document must be copied by code or by traceable reference from committed tables/CSVs/logs (cite the file and, where one exists, the log SHA-256); nothing is hand-typed from memory. NAMING RULE: if an identifier named here does not exist in the repo, find its definition by description in the session files; only if it truly does not exist, stop for that one item and say exactly what is missing. Never invent a definition. Do not push anything to a remote; do not create a LICENSE (that is the owner's decision).

PART A — decisions to record first (DEV-37, committed BEFORE the documents)
1. Documents are written in the repository only; claims are limited to what the committed evidence shows, each tagged with the evidence tags from CLAUDE.md ([PAPER-ARITHMETIC], [VERIFIED-DATA], [OBSERVED-ADHOC], ...) and a pointer to its source file.
2. The wording rule for the paper: "does not reproduce", "consistent with", "under this construct"; never "the authors did X" or "the paper is wrong" unless it is a [PAPER-ARITHMETIC] fact (impossible/identical rows F2, the LR 99.66 vs 96.66 and KNN 95.53 vs 95.93 errors, the hard-label AUC F1 definition) and then state the check.
3. Authorship and AI assistance are recorded plainly and truthfully (see Part B.4).

PART B — documents (commit A)
1. README.md (top level): what the project is (an independent, from-scratch implementation and evaluation of Saini et al. 2023, DOI 10.1002/cpe.7865), scope, headline findings in 8-10 lines (each with an evidence tag and a link to the file), repository map, how to run the tests, and the data policy (datasets are never committed; how they are acquired and verified; licences recorded in docs/evidence/provenance/).
2. REPRODUCING.md: environment (Python versions, pinned libraries, ada vs Mac and why single-platform headline results), data acquisition and verification steps per dataset with the provenance files, the exact commands that regenerate: the runs (by study), tables and figures (scripts/emit_m7a.py and the SHAP emit step), the compute used per study (wall times from the session files), and the known platform sensitivity (SMOTETomek Mac vs ada).
3. docs/FINDINGS.md: the findings, in this order, each as claim -> evidence tag -> numbers (by reference to files) -> limitations:
   (a) paper audit: F1 hard-label AUC, F2 impossible/identical DL rows and the arithmetic errors, F3 sampling rule (per-file stratified, round_half_up) reproduced exactly for Tables 3-5, F4 prevalence/size windows, F5 SMOTETomek cannot give the reported .463/.555 prevalence;
   (b) what did NOT reproduce: Table 6 (UNSW), the paper's n_final (H-ST outcomes per dataset), the CIC-IDS2017 Protocol one-hot (column absent in the 78-feature files), the DL rows, the SVM family under the iteration cap (NOT RUN counts);
   (c) paper_mode vs the paper's reported numbers: one compact table per dataset (generated), with the F1/prevalence caveats;
   (d) the honest-mode decomposition (M6b): D_synth, D_leak, D_bal, D_prev definitions and results, the prevalence effect vs the leakage effect, the CSE leakage result, the hybrid_combo balancing sensitivity; state the construct exactly;
   (e) Dst Port: ablation, single-feature check, SHAP ranks (M7b), MI ranks;
   (f) hybrid variants: OR-rule (combo) vs probability averaging, with the "consistent with" wording only;
   (g) limitations and threats to validity: 3 seeds / 5 folds / 1 fold seed in places, no hyperparameter tuning, DL architectures are documented defaults, libsvm cap, single-platform choice, unstratified paper_mode split, sampling-rule evidence strength per dataset (NSL exact; CIC-IDS2017 one discriminating integer; CSE non-discriminating), no temporal split, no near-duplicate analysis beyond exact-row dedupe, UNSW source choice (partition) and its Table 6 gap.
4. docs/AUTHORSHIP.md: a truthful record. Sections: (i) project owner: Sukhraj Singh, M.Tech CSIS, IIIT Hyderabad; his decisions and actions as recorded in the session files and CLAUDE.md (project direction, standing working rules, dataset registration and the browser download of CIC-IDS2017, decisions made in chat on his behalf only where he made them); (ii) AI assistance disclosure: the code, documents and analyses in this repository were produced by Claude (Anthropic) via Claude Code sessions executing scoped prompts written in a separate planning chat with Claude; list the tools/models by name only as far as the repo records them; (iii) a per-session table generated from sessions/: date, session file, task, what was produced, decisions reached (who decided: owner / planner chat / Claude Code); (iv) a short "what the owner can claim and what needs his own work" section stating factually which parts require the owner's own understanding and verification before he presents them as his (to be completed by him), without overclaiming. Do not embellish the owner's role and do not understate the AI's.
5. docs/report/ LaTeX skeleton: main.tex, sections (abstract placeholder marked TODO-owner, introduction, the paper and its pipeline, audit findings, replication setup, results, honest-mode analysis, Dst Port analysis, limitations, conclusion, appendices), \input of results/tables/*.tex where they exist, figure includes from results/figures/*.png, a references.bib with the paper itself and the four datasets' canonical citations as far as the provenance files record them (no invented citations; mark any missing as TODO-owner). Prose should be minimal and factual, placeholders for the owner's own writing; compile it if a LaTeX toolchain exists (try latexmk/pdflatex on the Mac or ada); if none, say so and run a syntax-level check only.
6. docs/OPEN_ITEMS.md: every open question (Q4 time-boxed, the GeneratedLabelledFlows Protocol check, temporal-split and near-duplicate analyses, extra seeds, DL tuning, the remaining carried debt, the repo-size question: the SVG figures are 8.5 MB, report total repo size and tracked-file sizes), with owner/decision-needed flags, and the list of decisions that belong to the owner (remote/push, LICENSE, repo visibility, whether to publish).

PART C — checks (commit B)
- A script (tested) that scans the new documents for numeric claims in the form of generated blocks and verifies each against the CSV/log source; hand-typed numbers in documents must be limited to those quoted with a file pointer, listed, and re-checked by code where possible. Report any number you could not trace.
- make lint, mypy, full tests green (728). Link check for relative links in the markdown files (script). Tree clean.

PART D — records (commit C)
Update ROADMAP ticks, DEV-37 closure, PROJECT_STATE.md (<=200 lines) with the next task (owner review; then the owner decides on publication), a short session summary in the session file. Never commit data or model artifacts; no personal data (no email addresses, no registration details, no tokenised URLs) in any committed document; frozen evidence scripts untouched; do NOT run data_cic_ids2017.py --write-sidecar.

REPORT (short): commit hashes; test count; file list with line counts; the numbers you could not trace (if any); whether the LaTeX compiled; total repo size and the five largest tracked files; decisions you made yourself; decisions that remain the owner's; anything you stopped for.
```

---

## What was done

All AI-generated (Claude Code, Sonnet 5.5); nothing human-edited.

- Commit 1 (`f13a967`): DEV-37 and this file with the verbatim prompt, before any document.
- Commit A (`b07f6a2`): `README.md` (rewritten; old per-dataset licence paragraphs replaced by a short citation table that points to the provenance JSON), `REPRODUCING.md`, `docs/FINDINGS.md`, `docs/AUTHORSHIP.md`, `docs/OPEN_ITEMS.md`, `docs/authorship_sessions.csv`, `docs/report/` (main.tex, 10 section files, references.bib), `src/apt_ids/bench/docs_blocks.py` (20-odd generators), `scripts/build_docs.py`, `tests/unit/test_docs_blocks.py`.
- Commit B (`e11898f`): `src/apt_ids/bench/docs_check.py`, `scripts/check_docs.py`, `make check-docs`, `docs/doc_claims.csv` (33 registry rows), `tests/unit/test_docs_check.py`.
- Commit C (this one): ROADMAP M8 ticks and the stale "Current milestone" line, DEV-37 Amendment 1, PROJECT_STATE, RESULTS line, this summary.

## Findings

- **Checks pass:** `scripts/check_docs.py` exit 0 (31 generated blocks, 33 registry claims, none unchecked, 45 relative links, 219 named paths); `make lint` and mypy clean; 755 tests pass on the Mac (728 + 27 new).
- **LaTeX:** no TeX Live on the Mac or on ada. `tectonic` is installed on the Mac; `tectonic -X compile main.tex` exit 0, PDF written (kept in the scratchpad, not committed), warnings are overfull boxes only. The wide SHAP tables (17 columns) do not fit a page as generated, so they are left out of the skeleton with a TODO-owner note.
- **Personal identifiers in older committed files** (not fixed; `docs/OPEN_ITEMS.md` H11, D12): the cluster login in sessions 06-08, home-directory paths in sessions 11 and 13, `PROJECT_STATE.md` and the old README (the last two rewritten now), a tokenised UNSW share URL and a dataset author's university address in `docs/evidence/provenance/unsw_nb15.json` and session 11.
- **Stale numbers found and not repeated:** the PROJECT_STATE line for session 27 quoted `hybrid_combo` accuracies from before the M7a-r re-runs (Table 11 now differs for NSL-KDD and UNSW-NB15); the documents use the generated table instead. The README's old "14 comparison models" was wrong (the paper's 14 models include the hybrid).
- **`scripts/emit_m7a.py --help` runs the whole emit** (no argument parsing). Observed: it rewrote 85 table / figure files with no `git status` change on the Mac, i.e. byte-identical regeneration `[OBSERVED-ADHOC]`.
- **Contradictions with the brief:** the evidence tags are not defined in CLAUDE.md (legend written from usage in FINDINGS); the SVG figures total about 9 MB (the 8.5 MB in the brief is the M7b SHAP SVGs; the block in OPEN_ITEMS has the real figure).
- **Dead ends:** a first version of the AUC audit block used the table row that carries the figure note, which for KNN is the kernel-SVM line (RESULTS.md quirk); fixed by selecting the model's own row.
- **Numbers not traced:** none. Exempt by rule (DEV-37 Am. 1): integers up to 20, years, one half. Qualitative statements are checked by reading the generated tables.

## Numbers

One `RESULTS.md` line (document checks). No run.

## Deviations opened or changed

- DEV-37 (frozen in commit 1) + Amendment 1 (outcome).

---

## Handover

**State after:** the documentation skeleton exists and is machine-checked; nothing pushed; no LICENSE.

**Next task:** owner review, then the owner decides on publication (`docs/OPEN_ITEMS.md` section 1); no session until a new scoped prompt exists.

**New blockers:** none for code; D1-D12 are the owner's.

**Questions opened / closed:** opened H11 (personal identifiers in old files), D8 (tag legend in CLAUDE.md); M8 closed.

## Checklist

- [x] Start-of-session tree and .git lock check recorded; no out-of-band changes
- [x] `PROJECT_STATE.md` rewritten (not appended) and under 200 lines
- [x] `RESULTS.md` appended
- [x] `docs/ROADMAP.md` boxes ticked
- [x] `docs/DEVIATIONS.md` updated (DEV-37 + Amendment 1)
- [x] Committed (commit C)

## Notes recorded at the start

- **Evidence-tag legend.** The prompt says the tags are "from CLAUDE.md". CLAUDE.md has no tag legend; the tags are used throughout `docs/` and `sessions/` (`[VERIFIED-DATA]` 88 uses, `[PAPER-ARITHMETIC]` 46, `[RECALLED]` 45, `[PDF-CHECKED]` 45, `[FIGURE]` 10, `[VERIFIED]` 9, `[SOURCE-READ]` 7, `[EXTERNAL]` 7, `[OBSERVED-ADHOC]` 5, `[HYPOTHESIS]` 3). The legend in FINDINGS.md is written from how they are used; no tag is invented. Not a blocker (rule 5: small doc inconsistency in files being touched).
- **Identifier check.** F1-F5 are defined in `docs/PAPER_NOTES.md` (F1 hard-label AUC, F2 duplicated / impossible DL rows, F3 the sampling rule, F4 prevalence / n windows, F5 default SMOTETomek always ends at .5). D_synth / D_leak / D_bal / D_prev are defined in DEV-33. All named identifiers exist.
