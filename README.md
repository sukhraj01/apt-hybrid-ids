# APT Hybrid Ensemble Detection

A from-scratch Python implementation and independent evaluation of the hybrid ensemble
(Random Forest + XGBoost) APT-detection model described in:

> N. Saini, V. Bhat Kasaragod, K. Prakasha, A. K. Das, "A hybrid ensemble machine learning
> model for detecting APT attacks based on network behavior anomaly detection,"
> *Concurrency and Computation: Practice and Experience*, vol. 35, no. 28, e7865, 2023.
> DOI: 10.1002/cpe.7865

M.Tech course project. Built as an extendable research base rather than a one-shot reproduction.

---

## What it does

Trains and evaluates a soft-voting hybrid of `RandomForestClassifier` + `XGBClassifier`
(Algorithm 1 of the paper) against 10 classical-ML baselines (KNN, Decision Tree, SVM, standalone
Random Forest, standalone XGBoost, Gradient Boosting, Kernel SVM, AdaBoost, Naive Bayes, Logistic
Regression) and 3 deep-learning baselines (CNN, ANN, MLP), across four public network-intrusion
benchmark datasets:

- **CSE-CIC-IDS2018** — 10-day AWS testbed capture, CIC FlowMeter features
- **CIC-IDS2017** — 5-day testbed capture, CIC FlowMeter features
- **NSL-KDD** — improved KDD'99
- **UNSW-NB15** — UNSW Canberra Cyber Range Lab hybrid synthetic/real traffic

All attack classes in each dataset are aggregated into one binary `anomalous` label, matching
the paper's framing: this is an APT/anomaly detector, not an attack classifier.

---

## Three things this repo does that the paper does not

**Reproduces honestly.** The paper balances classes with SMOTETomek *before* splitting into
train/test — synthetic minority samples and under-sampled boundary pairs are computed using
information from what becomes the test set, a standard leakage pattern. We reproduce this exactly
(`paper_mode`) *and* rerun with the split done first and balancing applied only to the training
fold (`honest_mode`), reporting stratified k-fold cross-validation and PR-AUC at each dataset's
true (unbalanced) class prior rather than the paper's artificially rebalanced 50/50 test set. Both
sets appear side by side in every report. See `docs/DEVIATIONS.md` DEV-01/02/13/14.

**Flags what the paper's own numbers don't add up to.** The CNN/ANN/MLP rows in all four of the
paper's result tables are byte-identical to two decimal places — not plausible for independently
trained models on four structurally different datasets, and almost certainly one results block
reused across tables. One table's Logistic Regression F1-score is numerically impossible given
its own stated precision and recall (it exactly equals recall, not the harmonic mean Eq. 4
defines). We train our own CNN/ANN/MLP per dataset and compute F1 from one shared metrics module,
so neither error can recur in our own numbers — and we report the paper's inconsistencies
alongside ours rather than silently correcting them. See `docs/DEVIATIONS.md` DEV-06/DEV-07.

**Audits the top feature for shortcut learning.** `Dst Port`/`Destination Port` ranks first or
second by both mutual information and SHAP in every feature-importance figure the paper produces
— a well-documented artifact of how the CIC testbeds generated attack traffic (fixed target
ports per attack script) rather than necessarily real attacker behaviour. `honest_mode` reports
every dataset's metrics with and without this feature, to quantify how much of the reported
accuracy depends on it. See `docs/DEVIATIONS.md` DEV-08.

---

## Safety statement

This project consumes only pre-captured, pre-labeled public benchmark CSVs. It never constructs,
sends, or replays network traffic, and never acquires or synthesizes new malicious
samples/traffic. Any adversarial-robustness work is restricted to offline, in-memory feature-vector
perturbation for research reporting — never a tool that could be pointed at a real target. See
`CLAUDE.md` §2 and `docs/DEVIATIONS.md` DEV-11/DEV-12.

---

## Layout

```
docs/       reading notes, notation, algorithm mapping, deviations, experiments, roadmap
src/        apt_ids: util, data, preprocess, balance, features, models, eval, bench
configs/    YAML run configurations (per dataset, paper_mode / honest_mode)
tests/      unit + integration
results/    tables, figures, run logs
```

Start with `CLAUDE.md`. Then `docs/PAPER_NOTES.md` for what the paper says and where it breaks,
`docs/DEVIATIONS.md` for exactly how this implementation departs from it, and
`docs/EXPERIMENTS.md` for every number we're trying to reproduce.

---

## Quick start

```
make setup        # not yet implemented — lands in M1, see docs/ROADMAP.md
make test
make repro         # paper_mode reproduction of Tables 7-11 and Figures 3-27
make honest         # honest_mode: leakage-safe split, stratified k-fold, PR-AUC, Dst-Port ablation
```

**Current status: scaffold only (M0). No code exists yet.** See `PROJECT_STATE.md` for exactly
what's built and what's next.

---

## Datasets

None are bundled (`data/raw/` is gitignored; every dataset carries its own usage terms). Acquisition
is done by a Claude Code session on the owner's behalf: official sources are preferred; when an
official host has withdrawn a dataset, the data provenance rule (`CLAUDE.md` §2b rule 6) applies;
licence click-throughs and registrations are never automated. `make data` (once implemented) only
verifies checksums and layout.

| Dataset | Official source | State |
|---|---|---|
| CSE-CIC-IDS2018 | https://www.unb.ca/cic/datasets/ids-2018.html | acquired 2026-10-02, `[VERIFIED-DATA]`: the ten processed daily CSVs ("Processed Traffic Data for ML Algorithms/", 6,886,649,507 B = 6.41 GiB) from the official page's public S3 bucket `s3://cse-cic-ids2018/` (anonymous, ungated; region ca-central-1; `aws s3 sync --no-sign-request --region <your-region> "s3://cse-cic-ids2018/" dest-dir`). origin_status official-live, one source; S3 ETags are multipart so no plain MD5 exists, the composite ETag was recomputed and equals the listing for all ten. Data lives on **both** machines: the Mac at `data/raw/cse_cic_ids2018/` (git-ignored, read-only) and ada at `~/apt-ids-data/cse_cic_ids2018/`; SHA-256 manifests identical. 16,233,002 CSV records incl. 59 repeated header lines (= the paper's Table 2 sum), 80 columns (84 in the 02-20 file); provenance in `docs/evidence/provenance/cse_cic_ids2018.json` |
| CIC-IDS2017 | https://www.unb.ca/cic/datasets/ids-2017.html | acquired 2026-10-02, `[VERIFIED-DATA]`: `MachineLearningCSV.zip` (235,102,953 B, SHA-256 `c3f26274...7928`), downloaded by the owner through the registration-gated page (`cicresearch.ca`; the link answers 403 "Registration required." to a plain client). One source, no publisher checksum (origin_status official-gated). 8 daily CSVs under `data/raw/cic_ids2017/MachineLearningCVE/`, 2,830,743 data rows, 79 columns; provenance in `docs/evidence/provenance/cic_ids2017.json` |
| NSL-KDD | https://www.unb.ca/cic/datasets/nsl.html (download withdrawn) | acquired 2026-10-01, `[VERIFIED-DATA]`; provenance in `docs/evidence/provenance/nsl_kdd.json` |
| UNSW-NB15 | https://research.unsw.edu.au/projects/unsw-nb15-dataset | acquired 2026-10-01 from the official page's anonymous share, `[VERIFIED-DATA]` (official-live, two identical downloads); provenance in `docs/evidence/provenance/unsw_nb15.json`. The four raw CSVs (586 MB) are kept on ada only (`/home2/sukhraj.singh/apt-ids-data/unsw_nb15/`); the two partition files and the support files are in `data/raw/unsw_nb15/` |

Official pages of CIC-IDS2017 and CSE-CIC-IDS2018 were read on 2026-10-01 (observation only, nothing downloaded); details in `sessions/2026-10-01-11-unsw-nb15-acquisition.md`.

UNSW-NB15 licence (official page, verbatim): "Free use of the UNSW-NB15 dataset for academic research purposes is hereby granted in perpetuity. Use for commercial purposes should be agreed by the authors. Nour Moustafa and Jill Slay have asserted their rights under the Copyright. To whom intend the use of the UNSW-NB15 dataset have to cite the above five papers." Citation, as the official page gives it
(verbatim, including its own wording): The details of the UNSW-NB15 dataset were published in following the papers. For the academic/public use of this dataset, the authors have to cities the following papers: Moustafa, Nour, and Jill Slay. "UNSW-NB15: a comprehensive data set for network intrusion detection systems (UNSW-NB15 network data set)." Military Communications and Information Systems Conference (MilCIS), 2015. IEEE, 2015. Moustafa, Nour, and Jill Slay. "The evaluation of Network Anomaly Detection Systems: Statistical analysis of the UNSW-NB15 dataset and the comparison with the KDD99 dataset." Information Security Journal: A Global Perspective (2016): 1-14. Moustafa, Nour, et al. "Novel geometric area analysis technique for anomaly detection using trapezoidal area estimation on large-scale networks." IEEE Transactions on Big Data (2017). Moustafa, Nour, et al. "Big data analytics for intrusion detection system: statistical decision-making using finite dirichlet mixture models." Data Analytics and Decision Support for Cybersecurity. Springer, Cham, 2017. 127-156. Sarhan, Mohanad, Siamak Layeghy, Nour Moustafa, and Marius Portmann. NetFlow Datasets for Machine Learning-Based Network Intrusion Detection Systems. In Big Data Technologies and Applications: 10th EAI International Conference, BDTA 2020, and 13th EAI International Conference on Wireless Internet, WiCON 2020, Virtual Event, December 11, 2020, Proceedings (p. 117). Springer Nature.

CIC-IDS2017 licence (official page, verbatim): "The CICIDS2017 dataset consists of labeled network flows, including full packet payloads in pcap format, the corresponding profiles and the labeled flows (GeneratedLabelledFlows.zip) and CSV files for machine and deep learning purpose (MachineLearningCSV.zip) are publicly available for researchers. If you are using our dataset, you should cite our related paper which outlining the details of the dataset and its underlying principles:" Citation (verbatim): Iman Sharafaldin, Arash Habibi Lashkari, and Ali A. Ghorbani, “Toward Generating a New Intrusion Detection Dataset and Intrusion Traffic Characterization”, 4th International Conference on Information Systems Security and Privacy (ICISSP), Portugal, January 2018.

CSE-CIC-IDS2018 licence (official page, verbatim): "You may redistribute, republish, and mirror the CSE-CIC-IDS2018 dataset in any form. However, any use or redistribution of the data must include a citation to the CSE-CIC-IDS2018 dataset and a link to this page in AWS." (link: https://registry.opendata.aws/cse-cic-ids2018). Citation (verbatim, as the page gives it): Iman Sharafaldin, Arash Habibi Lashkari, and Ali A. Ghorbani, “Toward Generating a New Intrusion Detection Dataset and Intrusion Traffic Characterization”, 4th International Conference on Information Systems Security and Privacy (ICISSP), Portugal, January 2018.

NSL-KDD citation, as the official page gives it: M. Tavallaee, E. Bagheri, W. Lu, and A. Ghorbani,
"A Detailed Analysis of the KDD CUP 99 Data Set," Submitted to Second IEEE Symposium on Computational
Intelligence for Security and Defense Applications (CISDA), 2009. Licence (official page): "You may
redistribute, republish, and mirror the ISCX NSL-KDD dataset in any form. However, any use or
redistribution of the data must include a citation to the NSL-KDD dataset and the paper referenced
below."

---

## Reproduction targets (hybrid model, `paper_mode`, all `paper_reported` until M7 lands)

| Dataset | Accuracy | F1 | AUC | Status |
|---|---|---|---|---|
| CSE-CIC-IDS2018 | 98.92% | 98.90% | 98.91% | not started |
| CIC-IDS2017 | 99.91% | 99.91% | 99.91% | not started — DEV-03, subsampling undocumented |
| NSL-KDD | 99.24% | 99.18% | 99.23% | not started |
| UNSW-NB15 | 97.11% | 97.44% | 96.87% | not started |

Full 14-model × 7-metric tables: `docs/EXPERIMENTS.md`. Every number above traces to a line in
`RESULTS.md`.
