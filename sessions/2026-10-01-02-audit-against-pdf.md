# Session 2026-10-01-02 — Audit paper-derived numbers against the PDF

**Milestone:** M0 (amendment) · **Files read at start:** `CLAUDE.md`, `PROJECT_STATE.md`, `docs/DEVIATIONS.md` (full). PAPER_NOTES, EXPERIMENTS, `paper_arithmetic.py`, RESULTS.md deliberately NOT opened until after the independent transcription (anchoring) · **Duration:** one sitting

---

## Brief *(written before any work)*

**Task:** Independently transcribe every checklist number/figure claim from the paper PDF, diff it against the repo's transcription, correct disagreements, and file the PDF in `docs/paper/`.

**Exit condition:** `python docs/evidence/paper_arithmetic.py` exits 0; this file has one "N numbers checked, M discrepancies" line per checklist group, F-a/F-b/F-c answered with page; `git log` shows two new commits (PDF move; audit corrections), not pushed; PAPER_NOTES summary counts equal a recount from the file.

**Out of scope:** src/, tests/, pyproject.toml, Makefile, configs/; docs/ARCHITECTURE.md; README.md; docs/ROADMAP.md; downloading datasets; new analysis; new DEV entries; changing any `paper_reported` value except by append-only correction.

**Prior context needed:** DEVIATIONS (all), PAPER_NOTES, EXPERIMENTS, `docs/evidence/paper_arithmetic.py`.

---

## Prompts *(verbatim, in order, no summarizing)*

```
1.
SESSION 3 — Audit every paper-derived number and figure claim in the repo against the PDF itself, fix what disagrees, and file the PDF in the repo. Docs only, no code.

START (per CLAUDE.md §4)
1. Read PROJECT_STATE.md.
2. Context ladder, row "departing from the paper": read docs/DEVIATIONS.md. For this task also
   read docs/PAPER_NOTES.md, docs/EXPERIMENTS.md and docs/evidence/paper_arithmetic.py.
   DO NOT open RESULTS.md, the evidence script's constants, or EXPERIMENTS.md's tables to
   "check yourself" until step 5 (anchoring risk, see below). Do NOT read ARCHITECTURE.md,
   README.md, ROADMAP.md.
3. `git status`. The paper PDF is untracked, with a long filename containing spaces.
4. Create sessions/2026-10-01-02-audit-against-pdf.md from sessions/_TEMPLATE.md. Fill the
   Brief. Paste THIS ENTIRE PROMPT verbatim under "Prompts".

WHY THIS SESSION EXISTS
Every number in docs/evidence/paper_arithmetic.py and RESULTS.md was transcribed from page
images by a single reader (the person who drafted the previous session's prompt). The 81
passing checks prove the arithmetic is self-consistent, NOT that the transcription matches the
paper. A mistyped digit would produce a consistent but false claim. Your job is an INDEPENDENT
second read.

METHOD — independent transcription first, comparison second
 - Read the PDF with the Read tool, `pages` parameter, at most 20 pages per call. Printed page
   number = PDF page number (27 pages). For tables use the page image; for figure legends and
   confusion matrices rasterize at >=200 dpi and zoom on the legend/matrix (e.g. pdftoppm -r 220
   -f N -l N) so digits are not guessed.
 - Transcribe everything in the checklist below into ONE scratch file
   (/tmp/pdf_transcription.json) BEFORE you look at RESULTS.md or the script's constants.
 - THEN diff the scratch file against (a) the constants in docs/evidence/paper_arithmetic.py,
   (b) RESULTS.md paper_reported rows, (c) the numbers quoted in docs/EXPERIMENTS.md and
   docs/DEVIATIONS.md. Report per group: "N numbers checked, M discrepancies".
 - A discrepancy is never silently fixed. Record it in the session file (what the PDF says, what
   the repo said, which file), then correct the repo to the PDF value and re-run the script.
   If a correction breaks one of the 81 checks, that is a FINDING: stop, record it, and do not
   edit the check to make it pass. Report it in the session file for the user.
 - New evidence tag for this session: [PDF-CHECKED] = value confirmed by an independent read of
   the PDF page. Visual claims about a figure's shape use [FIGURE].

CHECKLIST (page = PDF page)
 p7   Table 2: per-file Features/Records and per-file class counts, including the stray
      "Label: N" entries (1, 33, 25) and the 84-column file.
 p8   Table 3: all 13 rows.
 p9   Table 4: all 13 rows.   p10 Table 5 (5 rows), Table 6 (7 rows), and the exact wording of
      the split ratio ("70:30") and of the Pearson 90% rule.
 p11  Fig 7 counts and the 25,971 text; Fig 8: the feature NAME LIST (every name, in order, with
      value) and the sentences "31 features ... more than 90% correlated" and "left with 40".
 p12  Fig 9: feature name list with values, count (expect 36).
 p14  Algorithm 1: the split line (80:20?), the hyperparameter block (100 / 1.0 / 4), the
      aggregator line; Fig 11 matrix (RF, CSE).
 p15  Figs 12, 13, 14: matrices + AUC legend digits (RF, KNN).   p17 Table 7 (14 rows x 7).
 p18  Fig 16 matrix, Table 8 (14 x 7).   p19 Fig 18 AUC legend + prose AUC "98.91%".
 p20  Fig 19, Fig 20 legend; the prose CNN/ANN/MLP accuracies for CIC-IDS2017 (99.71/98.51/99.29).
 p21  Table 9 (14 x 7), Fig 21 matrix.   p22 Fig 22 legend, Table 10 (14 x 7).
 p23  Fig 23 matrix, Fig 24 legend.   p24 Figs 25 and 26: top-3 features by SHAP, and where
      Dst Port / Destination Port sits in each.

FIGURE CLAIMS TO SETTLE (look at the pictures; do not infer)
 F-a. Are the ROC curves in Figs 12, 14, 18, 20, 22, 24 single-vertex polylines (one interior
      operating point: (0,0) -> (FPR,TPR) -> (1,1)), as opposed to curves with many points?
      Answer per figure. Pages 15, 19, 20, 22, 23.
 F-b. Does Fig 8 contain features named Protocol_6 and Protocol_0? Does Fig 9 contain any
      Protocol dummy? Count the names in each list.
 F-c. In Fig 25 (CSE-CIC-IDS2018) is Dst Port 1st or 2nd by SHAP? In Fig 26 (CIC-IDS2017) is
      Destination Port 1st?

EDITS (targeted; keep DEV IDs; no renumbering)
 1. Fix every discrepancy found (PDF value wins), in whichever file holds it. RESULTS.md is
    append-only: if a paper_reported ROW is wrong, do NOT edit it; append a correcting line:
    "YYYY-MM-DD | <component> | <config> | <corrected metrics> | paper_reported | — | corrects
    line above; PDF-CHECKED" and say so in the session file.
 2. Re-tag the claims F1/F4 and DEV-15 with [PDF-CHECKED]/[FIGURE] where F-a..F-c confirm
    them. If F-a is NOT confirmed (the ROC curves are not single-vertex), the "hard-label AUC"
    claim still stands arithmetically, but remove the figure-shape sentence and say so.
 3. docs/ALGORITHMS.md stage 4: if F-b confirms Protocol_6/Protocol_0, replace "label-encode"
    with "one-hot (dummy variables) for Protocol; binary 0/1 target" and cite Fig 8, p11. Also
    state the Fig 8 feature count (expected 40) and whether the 40 includes the dummies.
 4. docs/DEVIATIONS.md DEV-08 and docs/PAPER_NOTES.md §5.2: replace "first by SHAP in every
    analysis" with what F-c shows. docs/EXPERIMENTS.md Target 5 stays as is if it already
    matches.
 5. docs/PAPER_NOTES.md summary table: RECOUNT from the file. Count only section-body bullets
    that start with "- **[GAP]**", "- **[FLAW]**", "- **[FINDING" (exclude the legend at the
    top and the summary table). Rewrite the table from those counts with the actual section
    list per tag. Do not edit any bullet's text in this step.
 6. Move the PDF to docs/paper/saini2023-hybrid-ensemble-apt.pdf (mv, unchanged bytes), track
    it. Reason: it is an open-access article (CC BY-NC-ND per its page 1) and redistribution
    of the unmodified file for non-commercial use is permitted; it lets every future session
    verify against the source. Add ONE line to the CLAUDE.md §3 layout: docs/paper/ <- the
    paper, unmodified, CC BY-NC-ND. Do not add any dataset or other third-party file.
 7. PROJECT_STATE.md: rewrite (not append), under 200 lines, Sessions completed: 3. Keep
    Q1-Q5. If the audit found a discrepancy, add it as an open item with the file and number.
    The Next task line must stay exactly:
    "Fix docs/ARCHITECTURE.md so honest_mode is implementable without violating the dependency
    direction (move splitting upstream of balance; scaler, correlation filter and MI selector
    fit on the training fold only), and clear the remaining housekeeping: M0 session stub
    (sessions/2026-10-01-00-m0-scaffold.md; prompts not captured, leave a marked placeholder
    for the user); README CIC-IDS2017 URL typo (unb.ac.ca -> unb.ca) and 'All four attack
    classes' wording."

EXIT CONDITIONS (all checkable)
 - `python docs/evidence/paper_arithmetic.py` exits 0.
 - The session file has one line per checklist group: "N numbers checked, M discrepancies",
   F-a, F-b, F-c each answered yes/no with the page, and a list of every correction made.
 - `git log` shows two new commits: (1) the PDF move, (2) the audit corrections. Not pushed.
 - The audit commit touches only: docs/evidence/paper_arithmetic.py (only if a constant was
   wrong), RESULTS.md (appended lines only, if any), docs/{ALGORITHMS,DEVIATIONS,PAPER_NOTES,
   EXPERIMENTS}.md, PROJECT_STATE.md, sessions/2026-10-01-02-*.md. The PDF commit touches
   only the PDF and the one CLAUDE.md line.
 - PAPER_NOTES summary counts equal the recount from step 5.

OUT OF SCOPE
 src/, tests/, pyproject.toml, Makefile, configs/; docs/ARCHITECTURE.md; README.md;
 docs/ROADMAP.md; downloading any dataset; any new analysis. If you notice a NEW substantive
 problem in the paper while reading, write it in the session file and as an open question in
 PROJECT_STATE.md; do not add a DEV entry or change the docs for it in this session.
 Do not change any paper_reported value except via the append-only correction in edit 1.

END OF SESSION (CLAUDE.md §4)
 Complete the session file (mark every file AI-generated; include dead ends and any
 discrepancy you could NOT resolve, with the page and your best reading). Commit (messages
 explain why). Do not push.
```

---

## What was done

All files below are **AI-generated** (Claude Sonnet 5.5); none human-edited.

- `docs/paper/saini2023-hybrid-ensemble-apt.pdf` — `mv` of the untracked PDF, bytes unchanged (sha1 7098a593…); one line added to CLAUDE.md §3 layout. Licence confirmed on p.1 (CC BY-NC-ND). Commit 1.
- `/tmp/pdf_transcription.json` (scratch, not committed) — written from the PDF alone **before** opening `paper_arithmetic.py`, RESULTS.md, EXPERIMENTS.md tables or PAPER_NOTES. Generator: `/tmp/gen_tr.py`; diff: `/tmp/diff_tr.py`.
- `docs/ALGORITHMS.md` stage 4 — "label-encode" → one-hot for Protocol, binary 0/1 target; cites Fig 8 p11; Fig 8 = 40 features **including** the two dummies; Fig 9 = 36, no dummy.
- `docs/DEVIATIONS.md` — DEV-08 SHAP wording corrected (Dst Port 2nd in Fig 25); DEV-09 amendment and DEV-15 re-tagged `[PDF-CHECKED]`/`[FIGURE]`.
- `docs/PAPER_NOTES.md` — §5.2 FLAW wording corrected; hard-label-AUC FINDING re-tagged; summary table recounted (below).
- `docs/EXPERIMENTS.md` — evidence-tag legend gains the two new tags; one line recording the 392-cell check. Target 5 already matched and was not changed.
- `PROJECT_STATE.md` rewritten (Sessions completed: 3; Q6 added).
- Not touched: `paper_arithmetic.py` (no constant was wrong), `RESULTS.md` (no paper_reported row was wrong, so no correcting line appended), ARCHITECTURE/README/ROADMAP/src/tests.

## Findings

**Method note.** Table text, Algorithm 1 and prose were read from the PDF's own text layer (`pdftotext -layout`, same source as the page image); every figure (Figs 7-9, 11-14, 16, 18-27) was extracted at native 300 ppi with `pdfimages -j` and read visually, so confusion-matrix and legend digits were not guessed. Printed page = PDF page.

### Per-group result

| Group | Result |
|---|---|
| p7 Table 2 (10 files: features, records, class counts, stray Label 1/33/25, 84-column file) | 51 numbers checked (20 features/records + 31 class counts), 0 discrepancies (class totals 13,484,708 Benign / 161,934 Infil. / 611 / 230 / 87; Label 59; rows 16,233,002 all match the script) |
| p8 Table 3 (13 rows) | 13 checked, 0 discrepancies (sum 32,464) |
| p9 Table 4 (13 rows) | 13 checked, 0 discrepancies (sum 56,614) |
| p10 Table 5 (5), Table 6 (7), "70:30" wording, Pearson 90% rule | 12 checked + 2 wordings, 0 discrepancies (59,406; 80,960; attack sum 61,472) |
| p11 Fig 7 text (25,971), Fig 8 list (40 names + values), "31 features ... 90%", "left with 40" | 40 names/values + 3 text claims checked, 0 discrepancies against the docs (docs held no name list). Fig 7 bar heights: see unresolved item U1 |
| p12 Fig 9 list | 36 names/values, count 36 confirmed, 0 discrepancies |
| p14 Algorithm 1 (80:20, 100/1.0/4, aggregator line), Fig 11 matrix | 8 checked, 0 discrepancies |
| p15 Figs 12-14 matrices and AUC legends | 2 matrices (8) + 2 legends, 0 discrepancies |
| p17 Table 7 | 98 checked, 0 discrepancies |
| p18 Fig 16, Table 8 | 4 + 98 checked, 0 discrepancies |
| p19 Fig 18 legend + prose AUC 98.91% (and 98.65, 98.40) | 4 checked, 0 discrepancies |
| p20 Figs 19-20, prose DL 99.71/98.51/99.29, prose AUC 99.91/99.23/96.87 | 4 + 2 + 3 + 3 checked, 0 discrepancies |
| p21 Table 9, Fig 21 | 98 + 4 checked, 0 discrepancies |
| p22 Fig 22 legend, Table 10 | 1 + 98 checked, 0 discrepancies (incl. LR F1 99.66 and KNN F1 95.53 as printed) |
| p23 Fig 23, Fig 24 legend | 4 + 1 checked, 0 discrepancies |
| p24 Figs 25-26 top-3 | 6 names checked, 0 numeric discrepancies; **one wording discrepancy in prose docs** (see F-c) |

Totals: all 392 table cells vs RESULTS.md `paper_reported` rows **and** vs EXPERIMENTS.md Targets 1-4 (two independent diffs), 30 confusion-matrix/AUC values vs the script constants, Tables 2-6 vs the script and docs: **0 numeric discrepancies.** The three wording discrepancies are listed under corrections.

### Figure claims

- **F-a: YES, all six single-vertex polylines.** Fig 12 (p15) vertex ≈(0.005, 0.977); Fig 14 (p15) ≈(0.014, 0.982); Fig 18 (p19) ≈(0.005, 0.984); Fig 20 (p20) ≈(0.001, 1.000); Fig 22 (p22) ≈(0.006, 0.991); Fig 24 (p23) ≈(0.053, 0.990). Each is (0,0) → one point → (1,1).
- **F-b: YES.** Fig 8 (p11) contains `Protocol_6` (0.097663) and `Protocol_0` (0.012770); it has **40** names, and the 40 **includes** the two dummies. Fig 9 (p12) has **36** names and **no** Protocol dummy.
- **F-c:** Fig 25 (CSE-CIC-IDS2018, p24): **Dst Port is 2nd** (1st = Fwd Pkt Len Max, 3rd = Init Fwd Win Byts). Fig 26 (CIC-IDS2017): **Destination Port is 1st** (then Bwd Packet Length Min, Fwd Packet Length Max). The §5.2 prose (p21) agrees with both figures.

### Corrections made (every one, with what the repo said)

1. `docs/DEVIATIONS.md` DEV-08: repo said Dst Port is "first by SHAP ... in every feature-importance analysis"; PDF Fig 25 has it 2nd. Reworded; old wording noted in place.
2. `docs/PAPER_NOTES.md` §5.2 [FLAW] (Dst Port): same error, "top-ranked ... (both datasets, SHAP)". Reworded.
3. `docs/ALGORITHMS.md` stage 4: "label-encode" contradicted Fig 8's `Protocol_6`/`Protocol_0` dummies. Fixed per edit 3.
4. `docs/PAPER_NOTES.md` summary table: said GAP 14 / FLAW 8 / FINDING-placeholder 5; recount of the body gives **GAP 18 / FLAW 7 / FINDING 6** (2 resolved `[FINDING]`, 4 `[FINDING-placeholder]`). Table rewritten with per-section lists; no bullet text changed in that step. (Note: the old "FLAW 8" included the §5.1 triple-inconsistent DL numbers, which is tagged `[FINDING-placeholder]` in the body, not `[FLAW]`.)
5. Re-tags: DEV-09 amendment ("user-observed from the figures" → `[FIGURE]`), DEV-15, PAPER_NOTES AUC FINDING, EXPERIMENTS legend.

No constant in `paper_arithmetic.py` was wrong; no RESULTS.md correcting line was needed. None of the 81 checks broke (`python docs/evidence/paper_arithmetic.py` → ALL 81 CHECKS PASSED, exit 0).

### Unresolved / new observations (not acted on, per scope)

- **U1 (new, p11 Fig 7, visual estimate).** The "Imbalance Dataset" bars read ≈26,400 (class 0) and ≈4,600 (class 1) against the y-axis (±~100), not Table 3's 26,969 and 5,495 (total 32,464). If the benign count entering SMOTETomek is ≈26.4k rather than 26,969, then the "26,969 − 25,971 = 998 Tomek pairs per class" derivation (PAPER_NOTES §3, `paper_arithmetic.py`) rests on a number the paper's own figure does not show. Best reading: further cleaning (e.g. duplicate removal) between Table 3 and the balancing step. Recorded as Q6 in PROJECT_STATE; no DEV entry, no doc change.
- Tables 2-6 and the figures were checked for transcription only; no new analysis was done.

### Dead ends

- Tried `PIL` to crop figures: not installed. Switched to `pdfimages -j`, which gives the embedded 300 ppi originals and needed no cropping. Fig 23's image is a raw PPM; converted with `sips`.
- The Fig 9 text panel is clipped at the bottom (last row cut off); the 36th name was taken from the bar-label axis, which lists all 36.

## Numbers

None measured. No RESULTS.md line appended (nothing wrong to correct).

## Deviations opened or changed

None opened. DEV-08 wording corrected; DEV-09 and DEV-15 re-tagged (no change of substance).

---

## Handover *(written last)*

**State after:** the repo's paper-derived numbers are independently confirmed against the PDF (0 numeric discrepancies); the PDF is in `docs/paper/`; three wording errors fixed; PAPER_NOTES tally is now 18 / 7 / 6.

**Next task:** Fix docs/ARCHITECTURE.md so honest_mode is implementable without violating the dependency direction (move splitting upstream of balance; scaler, correlation filter and MI selector fit on the training fold only), and clear the remaining housekeeping: M0 session stub (sessions/2026-10-01-00-m0-scaffold.md; prompts not captured, leave a marked placeholder for the user); README CIC-IDS2017 URL typo (unb.ac.ca -> unb.ca) and 'All four attack classes' wording.

**New blockers:** none.

**Questions opened / closed:** opened Q6 (Fig 7 pre-balancing counts vs Table 3). None closed.

## Checklist

- [x] `PROJECT_STATE.md` rewritten (not appended) and still under 200 lines
- [x] `RESULTS.md` — nothing to append (no wrong row)
- [ ] `docs/ROADMAP.md` boxes ticked (out of scope this session)
- [x] `docs/DEVIATIONS.md` wording/tags updated
- [x] Committed, message explains *why* (not pushed)
