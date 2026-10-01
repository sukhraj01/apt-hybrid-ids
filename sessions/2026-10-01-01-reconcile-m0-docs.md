# Session 2026-10-01-01 — Reconcile M0 docs with four verified findings

**Milestone:** M0 (amendment) · **Files read at start:** `CLAUDE.md`, `PROJECT_STATE.md`, `docs/DEVIATIONS.md` (full), `docs/PAPER_NOTES.md`, `docs/EXPERIMENTS.md`, `RESULTS.md`; grep only of `docs/ALGORITHMS.md`, `docs/NOTATION.md` · **Duration:** one sitting

---

## Brief *(written before any work)*

**Task:** Replace the M0 docs' incorrect or weaker claims with four findings re-derived from the paper's own printed numbers or from library source, labelling every claim with its evidence class.

**Exit condition:** `git log` shows two commits (baseline, reconciliation), not pushed; `python docs/evidence/paper_arithmetic.py` exits 0; `git diff <baseline>..HEAD --stat` touches only CLAUDE.md (one line), PROJECT_STATE.md, RESULTS.md (+1 line), docs/{DEVIATIONS,PAPER_NOTES,EXPERIMENTS,ALGORITHMS,NOTATION}.md, docs/evidence/paper_arithmetic.py, this file; every DEV-NN cited exists; no `[RECALLED]` item stated as fact.

**Out of scope:** src/, tests/, pyproject.toml, Makefile, configs/; docs/ARCHITECTURE.md; README.md; docs/ROADMAP.md; the PAPER_NOTES tag tally; downloading any dataset; network use other than combo `pip download`. No `paper_reported` value changed.

**Prior context needed:** DEVIATIONS (all), PAPER_NOTES, EXPERIMENTS; grep of ALGORITHMS/NOTATION for DEV-09.

---

## Prompts *(verbatim, in order, no summarizing)*

```
1.
SESSION 2 — Amend the M0 docs with four verified findings about the paper. Docs only, no code.

START (per CLAUDE.md §4)
1. Read PROJECT_STATE.md.
2. Context ladder, row "departing from the paper": read docs/DEVIATIONS.md in full. For this
   task also read docs/PAPER_NOTES.md and docs/EXPERIMENTS.md, and GREP (do not read whole)
   docs/ALGORITHMS.md and docs/NOTATION.md for "DEV-09" / "SimpleClassifierAggregator".
   Do NOT read ARCHITECTURE.md, README.md, ROADMAP.md, or RESULTS.md beyond the grep in step
   "Edits" below.
3. `git status`, then make a BASELINE COMMIT of the M0 scaffold exactly as it is (nothing has
   ever been committed). Message must say why: this makes every later edit a reviewable diff.
4. Create sessions/2026-10-01-01-reconcile-m0-docs.md from sessions/_TEMPLATE.md. Fill the
   Brief. Paste THIS ENTIRE PROMPT verbatim under "Prompts".

TASK (one sentence)
Replace the M0 docs' incorrect or weaker claims with four findings that were re-derived from
the paper's own printed numbers or from library source, labelling every claim with its
evidence class.

EVIDENCE CLASSES — tag every claim you write with exactly one:
  [PAPER-ARITHMETIC] derived only from numbers printed in the paper; reproduced by the script
                     you write below.
  [SOURCE-READ]      read from library source code.
  [EXTERNAL]         checked against a public page.
  [RECALLED]         from memory, UNVERIFIED. Write it as a hypothesis to confirm at M2 when
                     the real data exists. Never as fact.
If any [PAPER-ARITHMETIC] claim fails when you re-run it, STOP, do not write it as true, and
record it under "dead ends" in the session file.

THE FOUR FINDINGS (evidence appendix is in the next section)

F1. The paper's "hybrid" and its AUC are hard-label, not soft-voting. [SOURCE-READ + PAPER-ARITHMETIC]
 - combo 0.1.3, combo/models/classifier_comb.py, SimpleClassifierAggregator.predict():
   builds all_scores[:, i] = clf.predict(X) (hard 0/1 labels), takes average(...) across
   estimators, returns (agg_score >= self.threshold).astype(int), default threshold=0.5.
   With exactly 2 estimators that is an OR rule: attack if EITHER RF or XGB says attack.
   predict_proba() separately averages predict_proba (soft). Re-verify if you can with
   `pip download combo==0.1.3 --no-deps --no-binary :all:`; if the network blocks it, record
   "re-verify at M5" instead. The version the paper used is unknown: record that as an open
   question.
 - Every AUC legend in the paper's ROC figures equals (TPR+TNR)/2 computed from the hard-label
   confusion matrix, to 6 digits, in all six cases (appendix A). So the paper's "AUC" is
   balanced accuracy on hard predictions, not ranking quality from scores. This also matches
   the ROC curves being single-vertex polylines (Figs 12, 14, 18, 20, 22, 24).
 - Consequence: DEV-09's stated rationale ("AUC needs a continuous score") is false, and its
   chosen reading (soft voting) is not what combo's predict() does.
 - Supporting, weaker: hybrid recall exceeds BOTH standalone RF and standalone XGB recall on
   all four datasets (Tables 7-10), which an OR rule produces and soft voting does not
   guarantee. Do not present this as proof; the standalone baselines' hyperparameters are
   unknown.

F2. The CNN/ANN/MLP rows are impossible on their own terms, and there is a second F1 error.
    [PAPER-ARITHMETIC]
 - For ANY class prevalence p: Acc = p*TPR + (1-p)*TNR, and Prec = p*TPR / (p*TPR + (1-p)*FPR).
   For CNN (Acc .9822, Prec .9825, Rec .9821, TNR .9951, FPR .0049) the accuracy-implied p is
   0.992 and the precision-implied p is 0.219. Same disagreement for ANN (0.994 vs 0.188) and
   MLP (1.000 vs 0.228). No prevalence satisfies both. So DEV-06 stops being only "identical
   across tables is implausible"; each of those rows is internally inconsistent.
 - Table 10 KNN: P=.9630, R=.9556 gives F1 = .9593 by Eq. 4; the paper prints .9553. This is a
   second Eq. 4 violation beside the LR row already in DEV-07 (LR: .9666 vs printed .9966).
   Re-check all 56 paper_reported rows: those two are the only F1 violations (tolerance 0.0015).

F3. The sampling protocols are recoverable. Three sub-findings, three different strengths.
 a. CSE-CIC-IDS2018 [PAPER-ARITHMETIC]: round(0.002 * per-class total across the 10 files of
    Table 2) reproduces ALL 13 rows of Table 3 exactly (sum 32,464), with the same result
    per-file or per-class. Web-Attack XSS (230) and SQL-Injection (87) round to 0, which is
    why they are absent from Table 3. floor() does NOT match (5 rows off). The Table 2 total is
    16,233,002 rows, NOT the 16,228,322 in PAPER_NOTES. The "Label: 1/33/25" entries in Table 2
    are stray header rows embedded in 02-16, 02-28 and 03-01; the loader must drop them.
    Also: 26,969 - 25,971 = 998 Tomek pairs, symmetric, consistent with imblearn's default
    TomekLinks(sampling_strategy='all').
 b. CIC-IDS2017 [EXTERNAL for 6 classes, RECALLED for the rest]: Table 4 equals
    round(0.02 * full-class-count), i.e. FRAC 0.02, not 0.002. [EXTERNAL] from
    https://deapsecure.gitlab.io/deapsecure-lesson02-bd/x30-case-network-flow/30-intrusion-analytics/index.html :
    DDoS 128,027 -> 2,561 | DoS Hulk 231,073 -> 4,621 | slowloris 5,796 -> 116 |
    Slowhttptest 5,499 -> 110 | GoldenEye 10,293 -> 206 | Heartbleed 11 -> 0 (absent in
    Table 4). [RECALLED, unverified]: BENIGN 2,273,097 -> 45,461 | PortScan 158,930 -> 3,179 |
    FTP-Patator 7,938 -> 159 | SSH-Patator 5,897 -> 118 | Bot 1,966 -> 39 | Web BF 1,507 -> 30 |
    XSS 652 -> 13 | Infiltration 36 -> 1 | SQL Injection 21 -> 0. Write this as the leading
    hypothesis for DEV-03/Q1, to be confirmed against the real files at M2.
 c. NSL-KDD [RECALLED, unverified]: Table 5 is about 40% of KDDTrain+ UNION KDDTest+.
    Recalled counts Train+ 67,343/45,927/11,656/995/52 (normal/DoS/probe/R2L/U2R), Test+
    9,711/7,458/2,421/2,754/200, combined 77,054/53,385/14,077/3,749/252. 0.4x gives
    30,821.6/21,354.0/5,630.8/1,499.6/100.8 vs Table 5's 30,821/21,354/5,630/1,500/101: all
    within 1 row but the rounding is NOT uniform, so it is a hypothesis, not a rule. Table 5
    total 59,406 vs 0.4 x 148,517 = 59,406.8.

F4. The test sets are not all ~50/50, and the balanced sizes can be pinned. [PAPER-ARITHMETIC]
 - Test prevalence (positives/n) from the hybrid confusion matrices: CSE .498, CIC-IDS2017
   .502, NSL-KDD .463, UNSW-NB15 .555. NSL and UNSW are >=9 sigma from 0.5 (sigma ~0.4%).
   imblearn SMOTETomek with defaults ends exactly balanced (CSE shows 25,971/25,971), so NSL
   and UNSW were NOT processed as the paper describes. The docs' blanket "balanced ~50/50 test
   set" (DEV-14, EXPERIMENTS.md) is wrong for those two.
 - ASSUMPTION (state it as one): split used sklearn train_test_split(test_size=0.3), so
   n_test = ceil(0.3 * n). Then the balanced size n is in: CSE [51,941, 51,943] (paper says
   51,942, consistent), CIC-IDS2017 [89,051, 89,053], NSL-KDD [57,771, 57,773], UNSW-NB15
   [42,601, 42,603]. This tightens DEV-10's "cannot derive exactly".
 - UNSW-NB15 does not reconcile: Table 6 has 61,472 attack + 19,488 normal = 80,960. SMOTETomek
   cannot shrink the 61,472 majority to the ~23.6k positives implied by the test matrix
   (7,090 positives / 0.3), so Table 6 is probably not the data that was split. Record as an
   OPEN QUESTION. Do not invent an explanation.

EVIDENCE APPENDIX
A. Hybrid / baseline confusion matrices as (TN, FP, FN, TP) and the AUC printed in the figure legend:
   CSE hybrid (7783, 41, 128, 7631)    AUC 0.9891314   [Fig 16, 18]
   CSE RF     (7792, 32, 177, 7582)    AUC 0.9865489   [Fig 11, 12]
   CSE KNN    (7713, 111, 138, 7621)   AUC 0.9840135   [Fig 13, 14]
   CIC17 hyb  (13283, 16, 7, 13410)    AUC 0.9991376   [Fig 19, 20]
   NSL hybrid (9243, 58, 73, 7958)     AUC 0.9923372   [Fig 21, 22]
   UNSW hyb   (5390, 301, 68, 7022)    AUC 0.9687592   [Fig 23, 24]
   Test sizes: 15,583 / 26,716 / 17,332 / 12,781. Check (TPR+TNR)/2 against each AUC to 1e-6.
B. Table 2 per-class totals across the 10 files: Benign 13,484,708 | DDOS-HOIC 686,012 |
   DDoS-LOIC-HTTP 576,191 | DoS-Hulk 461,912 | Bot 286,191 | FTP-BruteForce 193,360 |
   SSH-Bruteforce 187,589 | Infiltration 161,934 (68,871+93,063) | SlowHTTPTest 139,890 |
   GoldenEye 41,508 | Slowloris 10,990 | LOIC-UDP 1,730 | BruteForce-Web 611 (249+362) |
   XSS 230 (79+151) | SQL 87 (34+53).
   Table 3: 26,969 / 1,372 / 1,152 / 924 / 572 / 387 / 375 / 324 / 280 / 83 / 22 / 3 / 1
   in the same order as the first 13 classes above, XSS and SQL absent.
   Table 2 row counts: seven files of 1,048,575, plus 7,948,748 / 613,104 / 331,125.
C. The DL and F1 rows are already in RESULTS.md (paper_reported). Parse them from there.

EDITS (targeted; no wholesale rewrites; keep every DEV ID; do not renumber)
1. docs/evidence/paper_arithmetic.py (NEW, stdlib only). Re-derives every [PAPER-ARITHMETIC]
   claim above, ASSERTS the stated values, prints a one-screen summary. Add one line to the
   CLAUDE.md §3 layout for docs/evidence/. Run it; it must pass.
2. docs/DEVIATIONS.md. Keep the original text of each entry; add an
   "Amendment 2026-10-01" block under it (the original reading stays visible):
   - DEV-02: n_test = ceil(0.3 n) matches exactly (51,942 -> 15,583).
   - DEV-03: F3b hypothesis (frac 0.02), with evidence tags and "confirm at M2".
   - DEV-06: F2 (rows internally impossible).
   - DEV-07: second instance, UNSW KNN.
   - DEV-09: F1. Both aggregation readings become explicit: paper_mode default = combo
     behaviour (hard-label mean thresholded at 0.5 = OR for two estimators); soft voting is a
     documented VARIANT, and comparing the two is recorded as a candidate contribution.
   - DEV-10: F4 pinned n ranges and the UNSW inconsistency.
   - DEV-14: correct the "~50/50" claim (F4).
   NEW entries: DEV-15 FIX "Paper's AUC is hard-label balanced accuracy". paper_mode reports
   it that way, labelled "AUC (paper definition)". honest_mode additionally reports score-based
   ROC-AUC and PR-AUC. DEV-16 FILL "NSL-KDD sampling protocol" (F3c, tagged RECALLED).
3. docs/PAPER_NOTES.md: fill the FINDING placeholders that F1-F4 resolve; correct the
   16,228,322 sentence (F3a); amend the [GAP] paragraph that endorses soft voting. Add a line
   citing docs/evidence/paper_arithmetic.py.
4. docs/EXPERIMENTS.md: AUC lines get "paper AUC = (TPR+TNR)/2 on hard labels"; each
   confusion-matrix line gets test prevalence and implied n; Target 1 gets "Table 3 must be
   reproduced EXACTLY" as the M2 acceptance test; Target 2's caveat gets the frac-0.02
   hypothesis; the setup table gets a "hybrid aggregation" row; fix the "~50/50" wording in
   "Two evaluation modes".
5. docs/ALGORITHMS.md, docs/NOTATION.md: update only the DEV-09 rows to say the aggregation
   is the combo hard-label OR in paper_mode, with soft-vote as a variant.
6. RESULTS.md: APPEND exactly one line (never edit existing lines):
   2026-10-01 | detection/unsw-nb15 | knn | f1=0.9553 | paper_reported | — | DEV-07 second instance; Eq. 4 gives 0.9593
7. PROJECT_STATE.md: REWRITE (not append), under 200 lines. Sessions completed: 2. Open
   questions: update Q1 (leading hypothesis frac 0.02, confirm at M2); add Q4 (UNSW and NSL
   pipeline does not match the described protocol); add Q5 (combo version used by the paper
   unknown; re-verify at M5).

EXIT CONDITIONS (all checkable)
 - `git log` shows two commits: baseline, then reconciliation. Not pushed.
 - `python docs/evidence/paper_arithmetic.py` exits 0.
 - `git diff <baseline>..HEAD --stat` touches ONLY: CLAUDE.md (one layout line),
   PROJECT_STATE.md, RESULTS.md (+1 line), docs/{DEVIATIONS,PAPER_NOTES,EXPERIMENTS,ALGORITHMS,
   NOTATION}.md, docs/evidence/paper_arithmetic.py, sessions/2026-10-01-01-*.md.
 - Every DEV-NN cited anywhere exists in DEVIATIONS.md; every new claim carries an evidence tag.
 - No [RECALLED] item is stated as fact anywhere.

OUT OF SCOPE
 src/, tests/, pyproject.toml, Makefile, configs/; docs/ARCHITECTURE.md (known issue,
 deferred to the next session); README.md; docs/ROADMAP.md; the PAPER_NOTES tag tally;
 downloading any dataset; any network use other than the optional combo `pip download`.
 Do not change any paper_reported value.

END OF SESSION (CLAUDE.md §4)
 Complete the session file: what was done (mark every file AI-generated), findings including
 dead ends, and the Handover. The Next task line must read:
 "Fix docs/ARCHITECTURE.md so honest_mode is implementable without violating the dependency
 direction (move splitting upstream of balance; scaler, correlation filter and MI selector
 fit on the training fold only), and clear the housekeeping list: M0 session stub; README
 CIC-IDS2017 URL typo (unb.ac.ca -> unb.ca); PAPER_NOTES tag tally (text has 18 GAP / 7 FLAW,
 summary says 14 / 8); DEV-08 wording (Dst Port is 2nd, not 1st, by SHAP on CSE-CIC-IDS2018);
 ALGORITHMS stage 4 says label-encode but Fig 8 shows Protocol_0 / Protocol_6, i.e. one-hot."
 Commit (message explains why). Do not push.

[Follow-up line from the user, same message: "the pdf of the paper is inthe directory as well"]
```

---

## What was done

All files below are **AI-generated** (Claude), not human-edited.

- `git`: baseline commit `02a106f` of the M0 scaffold untouched. The paper PDF in the repo root is deliberately left **untracked** (publisher copyright; also outside the exit-condition file list).
- `docs/evidence/paper_arithmetic.py` (new, stdlib): 81 assertions covering F1 AUC=balanced-accuracy (6 cases), F1 recall support, F2 DL impossibility, F2 Eq. 4 scan of 56 rows, F3a Table 2→3, F3b/F3c arithmetic, F4 prevalence/n ranges. Exits 0.
- `CLAUDE.md`: one layout line for `docs/evidence/`.
- `docs/DEVIATIONS.md`: Amendment blocks under DEV-02/03/06/07/09/10/14 (original text intact); new DEV-15, DEV-16.
- `docs/PAPER_NOTES.md`: CSE-count sentence corrected; soft-voting [GAP] paragraph marked superseded (original kept); F1–F4 findings added in place; script cited. Tag tally untouched (out of scope).
- `docs/EXPERIMENTS.md`: setup rows (hybrid aggregation, "AUC"), AUC/prevalence/implied-n lines per target, Table 3 exact-match acceptance test, frac-0.02 caveat, test-set-balance paragraph.
- `docs/ALGORITHMS.md`, `docs/NOTATION.md`: DEV-09 rows only (ALGORITHMS: the aggregator row and the adjacent predict/predict_proba output row, which also encoded the soft-vote reading).
- `RESULTS.md`: one line appended (UNSW KNN F1 flag).
- `PROJECT_STATE.md`: rewritten; Q1 updated, Q4/Q5 added.

## Findings

- **No `[PAPER-ARITHMETIC]` claim failed.** All four findings re-derive as stated. Dead ends in the arithmetic: none.
- **F1 `[SOURCE-READ]` verified, not just recalled.** `pip download combo==0.1.3 --no-deps --no-binary :all:` worked (via `python3 -m pip`; bare `pip` is not on PATH here). `classifier_comb.py`: `predict()` fills `all_scores[:, i] = clf.predict(X)`, applies `average`/`maximization`/`majority_vote`/`median`, returns `(agg_score >= self.threshold).astype('int').ravel()`; `threshold=0.5` default; `predict_proba()` is separate and soft. Matches the prompt. The paper (PDF line ~623) names the "combo" package but gives no version → Q5.
- **Single-vertex ROC polylines** are cited in DEV-09 as user-observed; I did not inspect the figures.
- **Added check (not in the prompt):** class totals sum to 16,232,943 and the file-row total is 16,233,002; the difference is exactly 59 = 1+33+25, the "Label" stray header rows. Strengthens F3a, though the *identification* of those as header rows still comes from the prompt, so the doc says to confirm at M2.
- **Weakness noted:** for CSE, `ceil(0.3n)` and `round(0.3n)` both give 15,583, so CSE alone cannot confirm "ceil". The `ceil` rule itself is `[RECALLED]` (scikit-learn is not installed here, so not source-read); confirm at M1/M2. Same for imblearn's `TomekLinks(sampling_strategy='all')` default and "ends exactly balanced" (`[RECALLED]`).
- **Wording discrepancy with the prompt:** the "~50/50" claim was **not present** in EXPERIMENTS.md's "Two evaluation modes" section (it lived in DEV-14 and PAPER_NOTES §5 [FLAW]). I added a "Test-set balance" paragraph there and amended DEV-14 and the PAPER_NOTES [FLAW].
- **RESULTS.md placement:** the format requires an append; the file's last section is the prose "Measured (ours)", so the new line sits after it, outside any code fence. Cosmetic; fix when the first `measured` rows land.
- **Script bug fixed during the session:** first run read the mode from the wrong column (index 5 instead of 4); no effect on any claim.
- No `[RECALLED]` item is stated as fact: each is tagged inline (DEV-02, DEV-03, DEV-14, DEV-16, PAPER_NOTES).

## Numbers

None measured. All numbers are `paper_reported` or `[PAPER-ARITHMETIC]`. One RESULTS.md line appended (UNSW KNN F1, DEV-07 second instance).

## Deviations opened or changed

- Amended: DEV-02 (exact `ceil`), DEV-03 (frac 0.02 hypothesis), DEV-06 (rows impossible), DEV-07 (UNSW KNN), DEV-09 (combo hard-label OR is the `paper_mode` default; soft voting a variant), DEV-10 (n ranges, UNSW inconsistency), DEV-14 (not all ~50/50).
- Opened: DEV-15 (paper AUC = hard-label balanced accuracy), DEV-16 (NSL-KDD sampling, `[RECALLED]`).

---

## Handover *(written last, this is what the next session actually depends on)*

**State after:** M0 docs now say what the paper's numbers and combo's source support; every amendment is evidence-tagged and `docs/evidence/paper_arithmetic.py` reproduces the arithmetic ones. No code exists.

**Next task:** Fix docs/ARCHITECTURE.md so honest_mode is implementable without violating the dependency direction (move splitting upstream of balance; scaler, correlation filter and MI selector fit on the training fold only), and clear the housekeeping list: M0 session stub; README CIC-IDS2017 URL typo (unb.ac.ca -> unb.ca); PAPER_NOTES tag tally (text has 18 GAP / 7 FLAW, summary says 14 / 8); DEV-08 wording (Dst Port is 2nd, not 1st, by SHAP on CSE-CIC-IDS2018); ALGORITHMS stage 4 says label-encode but Fig 8 shows Protocol_0 / Protocol_6, i.e. one-hot.

**New blockers:** none. (M2 still needs the four datasets downloaded by the user.)

**Questions opened / closed:** Q1 updated (frac 0.02 leading); Q4 opened (NSL/UNSW protocol mismatch); Q5 opened (combo version). None closed. The next session should also refresh the PAPER_NOTES tally, which this session's added `[FINDING]` tags make staler.

## Checklist

- [x] `PROJECT_STATE.md` rewritten (not appended) and still under 200 lines
- [x] `RESULTS.md` appended, one line per run
- [ ] `docs/ROADMAP.md` boxes ticked — n/a: out of scope this session, no milestone boxes completed
- [x] `docs/DEVIATIONS.md` updated if the paper was departed from
- [x] Committed, message explains *why*
