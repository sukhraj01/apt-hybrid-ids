# APT Hybrid Ensemble Detection

An independent, from-scratch Python implementation and evaluation of the hybrid ensemble (Random Forest +
XGBoost) APT-detection model described in:

> N. Saini, V. Bhat Kasaragod, K. Prakasha, A. K. Das, "A hybrid ensemble machine learning model for
> detecting APT attacks based on network behavior anomaly detection," *Concurrency and Computation:
> Practice and Experience*, vol. 35, no. 28, e7865, 2023. DOI: 10.1002/cpe.7865

M.Tech course project (Sukhraj Singh, M.Tech CSIS, IIIT Hyderabad), built as an extendable research base.
**All code, documents and analyses here were produced by Claude (Anthropic) through Claude Code sessions;
none of it has been reviewed or re-derived by a person yet.** See [docs/AUTHORSHIP.md](docs/AUTHORSHIP.md).

## Scope

- The paper's 14 models (10 classical baselines, the RF + XGBoost hybrid and 3 deep ones: CNN, ANN, MLP, which
  are our own documented defaults) plus a soft-vote hybrid variant, on four public benchmark datasets: CSE-CIC-IDS2018, CIC-IDS2017, NSL-KDD and
  UNSW-NB15, all attack classes aggregated into one binary label.
- Two evaluation modes, always side by side: `paper_mode` (our reading of the paper's order: SMOTETomek on
  the full cleaned data, then one split) and `honest_mode` (split first, balance only the training fold,
  stratified 5-fold, PR-AUC at the natural prevalence).
- Analyses beyond the paper: an audit of the paper's printed numbers, a decomposition of the
  `paper_mode` / `honest_mode` gap, a `Dst Port` ablation, SHAP for the two hybrid component families, and
  a cross-day generalization study on CIC-IDS2017 (M9).
- **Not in scope, by rule:** no attack or traffic is generated, sent or replayed; no new malicious samples
  are acquired; adversarial work is offline feature-space only (CLAUDE.md section 2).

## Headline findings

Each line is a claim, its evidence tag and where the numbers are. Full statements, numbers and
limitations: [docs/FINDINGS.md](docs/FINDINGS.md). The wording about the paper is deliberately narrow
(DEV-37): "does not reproduce", "consistent with", "under this construct".

1. `[PAPER-ARITHMETIC]` The paper's six "AUC" values equal (TPR + TNR) / 2 of the hard-label confusion
   matrices, so they are balanced accuracy, not threshold-swept AUC
   ([FINDINGS (a), F1](docs/FINDINGS.md#f1---the-papers-auc-is-balanced-accuracy-on-hard-labels)).
2. `[PAPER-ARITHMETIC]` The CNN / ANN / MLP rows are identical in all four result tables and internally
   impossible; two printed F1 values (Table 10, Logistic Regression and KNN) violate the paper's own Eq. 4
   ([F2](docs/FINDINGS.md#f2---the-cnn--ann--mlp-rows-are-identical-across-tables-and-internally-impossible-two-eq-4-errors)).
3. `[VERIFIED-DATA]` The paper's sampling counts for CSE-CIC-IDS2018, CIC-IDS2017 and NSL-KDD (Tables 3-5)
   are reproduced exactly from the real files by per-file stratified sampling; the evidence strength differs
   by dataset ([F3](docs/FINDINGS.md#f3---the-papers-sampling-counts-are-reproduced-exactly-by-a-per-file-stratified-rule)).
4. `[VERIFIED-DATA]` Does not reproduce: UNSW-NB15 Table 6, the paper's post-balancing sizes, the
   CIC-IDS2017 `Protocol` column, the deep-learning rows
   ([section (b)](docs/FINDINGS.md#b-what-did-not-reproduce)).
5. `[VERIFIED-DATA]` `[PAPER-ARITHMETIC]` Default SMOTETomek always ends exactly balanced, while the paper's
   hybrid confusion matrices imply a test prevalence far from one half on two of the four datasets
   ([F4, F5](docs/FINDINGS.md#f4---the-hybrid-test-matrices-pin-n_final-to-a-three-row-window-and-show-two-odd-prevalences)).
6. `measured` Under `paper_mode`, `hybrid_combo` (the paper-faithful OR rule) has lower accuracy than the
   paper's hybrid on all four datasets; in arm U, F1 is below `paper_mode` F1 for every model except
   `hybrid_combo` on two datasets, but test prevalence differs between the modes
   ([section (c)](docs/FINDINGS.md#c-paper_mode-against-the-papers-reported-numbers)).
7. `measured` Balancing before the split raises F1 on the same real test rows for `random_forest` and
   `xgboost` in every unit on all four datasets, most on CSE-CIC-IDS2018; scoring the synthetic rows that share
   a test fold adds a further positive effect in F1; at natural prevalence F1 is lower, as for any
   prevalence-sensitive metric
   ([section (d)](docs/FINDINGS.md#d-the-honest-mode-decomposition-m6b)).
8. `measured` Removing `Dst Port` / `Destination Port` changes the tree ensembles very little, yet a model
   given the port alone reaches high recall; the port ranks 1st to 3rd by mean |SHAP| in all eight units
   that have it ([section (e)](docs/FINDINGS.md#e-dst-port--destination-port)). Descriptive, no causal claim.
9. `measured` `hybrid_proba_avg` (probability mean) is closer than `hybrid_combo` to the paper's hybrid F1
   on three of four datasets; the paper's recall-above-both-components pattern is consistent with an OR
   rule, and equally with other explanations
   ([section (f)](docs/FINDINGS.md#f-the-two-hybrid-variants)).
10. `measured` Under this construct (CIC-IDS2017 only, full data, no SMOTETomek, day splits in which every
    test attack family is absent from the training rows), the soft-vote hybrid (arm A1) catches fewer attacks
    at a fixed false-positive rate than on a random split: TPR at 1% FPR is 0.9705 (X0, random 70:30),
    0.3929 (X1, train Monday-Wednesday, test Thursday-Friday) and 0.5664 (X2, train Monday-Thursday, test
    Friday). Bot and PortScan are essentially missed on both day splits. Of the three pre-registered
    hypotheses, H-port (removing `Destination Port` helps) is NOT SUPPORTED, H-weight (class-weighted base
    models help) is NOT SUPPORTED, and H-threshold (a threshold chosen on held-out training-day rows keeps
    the test false-positive rate near its target) is SUPPORTED; the effects in the first two change sign
    between X1 and X2. This describes one dataset, one split design, three model seeds and deterministic
    splits, so the seed spread understates split-to-split variability; it is not a statement about the
    paper's own protocol, which has no day split
    ([section (h)](docs/FINDINGS.md#h-cross-day-generalization-m9), `results/analysis/m9_*.csv`, DEV-38).
11. Limits: three seeds or one fold seed in places, no tuning, our own deep architectures, one platform,
    random splits in all studies but the cross-day one
    ([section (g)](docs/FINDINGS.md#g-limitations-and-threats-to-validity)).

## Repository map

```
CLAUDE.md          how to work in this repo (the operating contract); PROJECT_STATE.md = what is true now
REPRODUCING.md     how every table, figure and log regenerates (from the logs, and from raw data)
RESULTS.md         every benchmark ever run, append-only (measured vs paper_reported)
docs/              FINDINGS, AUTHORSHIP, OPEN_ITEMS, DEVIATIONS (every departure from the paper),
                   PAPER_NOTES, ARCHITECTURE, ALGORITHMS, NOTATION, EXPERIMENTS, ROADMAP,
                   evidence/ (read-only evidence scripts + data provenance), paper/, report/ (LaTeX skeleton)
src/apt_ids/       util, data, split, preprocess, balance, features, models, eval, bench
scripts/           thin command-line wrappers (runs, reports, emit_m7a.py, build_docs.py, check_docs.py)
configs/           frozen YAML study configs
tests/             unit tests (and data-marked integration tests that skip without the raw data)
results/           logs/ (one JSON per run), tables/, figures/, analysis/
sessions/          one file per Claude Code session: the prompt verbatim, what was done, findings, handover
data/              raw/ and processed/ are git-ignored and never committed
```

Start with `CLAUDE.md`, then `docs/FINDINGS.md`; `docs/DEVIATIONS.md` has every departure from the paper
with its rationale and `docs/OPEN_ITEMS.md` what is still open.

## Running the tests

```
make setup          # creates .venv, installs the pinned stack (Python 3.11 or newer)
make test           # unit suite (tests marked `data` skip when the raw data is absent)
make lint           # ruff, ruff format check, mypy --strict on src
make check-docs     # the documents: generated blocks, claim registry, links
```

Regenerating the tables, figures and documents from the committed run logs, and re-running the studies
from the raw data, are in [REPRODUCING.md](REPRODUCING.md).

## Data policy

No dataset file is ever committed (`data/raw/` and `data/processed/` are git-ignored; each dataset carries
its own terms). Only code, configs, logs of derived summary statistics, tables and figures are. Datasets
are acquired from their official hosts where those exist; a copy from anywhere else is accepted only under
the data provenance rule (CLAUDE.md section 2b rule 6: licence permitting, two independent byte-identical
copies, structural checks, an honest `origin_status`). The registration-gated CIC-IDS2017 download was
done by the owner. Provenance, licence text and the citation each dataset requires are recorded verbatim in
[docs/evidence/provenance/](docs/evidence/provenance/) (one JSON per dataset); integrity is re-checked by
the read-only scripts in `docs/evidence/`.

| Dataset | Official page | Cite (as the official page gives it) |
|---|---|---|
| CSE-CIC-IDS2018 | https://www.unb.ca/cic/datasets/ids-2018.html | Sharafaldin, Habibi Lashkari, Ghorbani, "Toward Generating a New Intrusion Detection Dataset and Intrusion Traffic Characterization", ICISSP 2018; link to https://registry.opendata.aws/cse-cic-ids2018 required |
| CIC-IDS2017 | https://www.unb.ca/cic/datasets/ids-2017.html | the same ICISSP 2018 paper |
| NSL-KDD | https://www.unb.ca/cic/datasets/nsl.html (download withdrawn) | Tavallaee, Bagheri, Lu, Ghorbani, "A Detailed Analysis of the KDD CUP 99 Data Set", CISDA 2009 |
| UNSW-NB15 | https://research.unsw.edu.au/projects/unsw-nb15-dataset | Moustafa and Slay, "UNSW-NB15: a comprehensive data set for network intrusion detection systems", MilCIS 2015, and the four further papers the licence names (full list in the provenance JSON); academic use, no redistribution grant |

## Safety statement

This project consumes only pre-captured, pre-labelled public benchmark CSVs. It never constructs, sends or
replays network traffic, and never acquires or synthesises new malicious samples or traffic. Any
adversarial-robustness work would be offline, in-memory feature-vector perturbation for research reporting,
never a tool that could be pointed at a real target (CLAUDE.md section 2, DEV-11, DEV-12).

No LICENSE file exists yet; the choice is the owner's (`docs/OPEN_ITEMS.md`).
