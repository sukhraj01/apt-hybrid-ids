# Open items

Everything that is still open after M9 (the cross-day study) and the final consistency pass (session 32, called "M10" in its brief), and the decisions that belong to the project owner. The flag
column says who has to act: **owner** (a decision or an action only the owner can take), **session** (a
scoped Claude Code session can do it once the brief exists), **none** (recorded, not planned).
`PROJECT_STATE.md` keeps the one next task; this file keeps the list.

## 1. Decisions that belong to the owner

| # | Decision | Why it is the owner's | Default if no answer |
|---|---|---|---|
| D1 | Whether and where to **push** (a remote) | outside this machine (CLAUDE.md section 2b rule 5b); nothing has been pushed | stay local |
| D2 | A **LICENSE** for the code | a legal choice; none was created; the datasets keep their own terms, and the paper PDF in `docs/paper/` is CC BY-NC-ND | none |
| D3 | **Repository visibility** (private / public) | publication; the repository holds the paper's PDF and derived tables of four third-party datasets (no raw data) | private |
| D4 | **Whether to publish** the findings or the report | the findings are AI-produced and unreviewed (`docs/AUTHORSHIP.md`) | do not publish |
| D5 | Course or institute **policy on AI-assisted work** and how to disclose it | not recorded in the repository | disclose as in `docs/AUTHORSHIP.md` |
| D6 | **Reopen Q4** (paper n_final, .463 / .555) | CLAUDE.md section 2b rule 5(d) and the planner time-box (session 20): needs a new logged clue | closed |
| D7 | **Acquire the labelled-flows CIC-IDS2017 files** (item G1) | registration is gated (rule 5c) and it changes the experimental frame (rule 5d) | do not acquire |
| D8 | Add the **evidence-tag legend** to CLAUDE.md | CLAUDE.md is the owner's contract; the legend lives in `docs/FINDINGS.md` for now | leave as is |
| D9 | Keep the **SVG figures** in git (item R1) | repository size against vector output | keep |
| D10 | Commit sanitised **Slurm job templates** (item R2) | they sit in the owner's cluster home directory and carry cluster-specific settings | not committed |
| D12 | What to do about **personal identifiers already in committed files and in commit metadata** (item H11) before any push or visibility change | removing them from history is irreversible and rewrites every commit hash | leave the history untouched; do not push (D1) |
| D11 | Which **stretch milestones** (M10-M12, `docs/ROADMAP.md`) to run, if any. M9 is the cross-day study (done); the old stretch "M9" is now M12 (renamed in session 31); the stretch M10 (offline robustness) is not the consistency-pass session that was called "M10" | a choice of scope | none |
| D13 | **Fill the `TODO-owner` placeholders in `docs/report/`** (abstract, introduction, prose of every section including the new M9 section, title, author line, date, figure captions) and **decide whether the M9 result goes into the write-up** | the prose and the claims made in it must be the owner's own; the placeholders are deliberately left unwritten | leave unwritten |

## 2. Open questions and gaps in the science

**M9 outcome (cross-day study, CIC-IDS2017 only; DEV-38, `docs/FINDINGS.md` section (h)).** Under that construct
H-port is NOT SUPPORTED, H-weight is NOT SUPPORTED and H-threshold is SUPPORTED; the soft-vote hybrid's TPR at a
fixed false-positive rate is lower on both day splits than on the random split, and Bot and PortScan are
essentially missed. The study is finished as designed; what it leaves open is below (G3, G5, G12-G15).

| ID | Item | Evidence now | Flag |
|---|---|---|---|
| Q4 | Paper's post-balancing sizes and the .463 (NSL-KDD) / .555 (UNSW-NB15) test prevalences are not explained; default SMOTETomek always ends at .5. **Time-boxed**: no new session unless a new concrete clue is logged first | DEV-23, F5 in `docs/FINDINGS.md` | owner (D6) |
| Q5 | The `combo` version the paper used is unknown; 0.1.3 is pinned (DEV-28) | `docs/FINDINGS.md` (f) | none |
| G1 | **GeneratedLabelledFlows `Protocol` check.** The paper's Figure 8 shows `Protocol_6` / `Protocol_0`; the 78-feature `MachineLearningCVE` files have no `Protocol` column. The other CIC-IDS2017 distribution (labelled-flows files) is `[RECALLED]` to have one, but was never acquired (DEV-31 item 3). Open: does it, and would adding it change any number | DEV-31, session 24 | owner (D7), then session |
| G2 | UNSW-NB15 **Table 6 not reproduced** by any source, rule or blank policy tried; every UNSW result is labelled so. Q8 (which source `paper_mode` uses) is settled as the partition testing file, not the paper's | DEV-10 Am. 3, DEV-19, DEV-30 | none (new idea first) |
| G3 | **Temporal split.** Except for the M9 day splits (CIC-IDS2017 only, split by capture day, not by timestamp), all splits are random. A train-on-earlier / test-on-later split by timestamp is not run. CSE-CIC-IDS2018 keeps `Timestamp` as metadata; the CIC-IDS2017 files we use do not carry it | `docs/FINDINGS.md` (g), (h) | session |
| G4 | **Near-duplicate analysis** beyond exact-row deduplication (features + binary label) | DEV-23 cleaning counts | session |
| G5 | **More seeds / fold seeds.** `paper_mode` has three seeds; M5 honest arms one fold seed; M6b three; SHAP units one seed and one fold; M9 three model seeds on fixed day splits (the spread understates split-to-split variability). No confidence intervals | `docs/FINDINGS.md` (g), (h) | session |
| G6 | **Deep-learning tuning.** CNN / ANN / MLP use documented default architectures (DEV-26); no search; the paper's DL rows are not reproducible (F2) | DEV-26 | session |
| G7 | **The hybrid's depth-4 base estimators are not explained by SHAP**: the SHAP units explain the registry `random_forest` and `xgboost` (library defaults), because the hybrid's components are not logged separately | DEV-36 | session |
| G8 | **`hybrid_combo` balancing sensitivity** (large negative `D_bal`) is described, not explained | `docs/FINDINGS.md` (d), (f) | session |
| G9 | **SMOTE after scaling** variant (ARCHITECTURE D4) not implemented | `docs/ROADMAP.md` | session |
| G10 | The `svm` (linear, libsvm) is NOT RUN where it hits the 10^8 iteration cap, in many runs and folds | `docs/FINDINGS.md` (b) | session |
| G11 | M12 (leave-one-feature-out sweep, renumbered from the stretch "M9" in session 31), M10 (offline feature-perturbation robustness, within DEV-11) and M11 (multiclass family breakdown) are unscheduled stretch work | `docs/ROADMAP.md` | owner (D11) |
| G12 | **The cross-day study on other datasets.** M9 is CIC-IDS2017 only. CSE-CIC-IDS2018 is delivered as per-day files, so a day split like X1 / X2 could be defined for it (it would need a new pre-registered design and the streaming loader); NSL-KDD and UNSW-NB15 have no capture-day structure in the files used | DEV-38, `docs/FINDINGS.md` (h) | session (new DEV entry first) |
| G13 | **Other repairs.** M9 tried three (class weights, a validation-selected threshold, removing the port column); H-port and H-weight were NOT SUPPORTED. No other repair was tried and nothing was tuned | DEV-38 | session (new pre-registration) |
| G14 | **Why the H-port and H-weight effects change sign between X1 and X2** is not explained; the section only describes it | `docs/FINDINGS.md` (h) | session |
| G15 | **Mixed seen / unseen test traffic.** The X1 and X2 test rows contain no attack family seen in training, so M9 says nothing about a test day that mixes both; the two ends (random split and unseen families) are measured, the middle is not | `docs/FINDINGS.md` (h) | session |

## 3. Carried debt and housekeeping

| ID | Item | Flag |
|---|---|---|
| H1 | `make repro`, `make honest` and `make data` (CLAUDE.md section 5) are not implemented; `REPRODUCING.md` gives the commands. `docs/ROADMAP.md` M7 still lists them, `docs/EXPERIMENTS.md` has no measured-vs-paper fill-in, and `RESULTS.md` has not been checked for a `measured` line against every `paper_reported` line | session |
| H2 | `ConstantColumnDropper` (the honest-mode constant-column step in `docs/ARCHITECTURE.md`) was not built (preprocess has row filters, one-hot, Pearson, MI, scaler) | session |
| H3 | The docstring of `scripts/run_curves.py` names a report script for the curve gate that does not exist (the gate runs inside `scripts/emit_m7a.py`); `scripts/emit_m7a.py` takes no arguments and has no `--help` | session |
| H4 | `docs/ROADMAP.md` still shows `[ ]` on the headings of M2-M7 although their items are mostly ticked; the box states were not reconciled in earlier sessions | session |
| H5 | The frozen evidence scripts and their sidecars must not be edited or regenerated; the two UNSW sidecars describe the pre-Q7 loader contract (DEV-19 Am. 3); `data_cic_ids2017.py --write-sidecar` must never be run again (DEV-22) | none |
| H6 | `results/logs/superseded/` keeps the Mac-made logs (DEV-35) as diagnostics | none |
| H7 | shap emits `PendingDeprecationWarning` on import; sklearn warns that `SVC(probability=True)` is deprecated (removed in a later release); harmless now, a pin-bump risk | session |
| H8 | `constraints.txt` is a macOS arm64 / Python 3.14 resolution; the ada runs agree on every pinned library but use Python 3.12 and Linux (`REPRODUCING.md`) | none |
| H9 | A Mac re-run of a study will not match the ada logs to the last digit (SMOTETomek platform sensitivity, DEV-33 Am. 1, DEV-35) | none |
| H10 | The document checks of M8 (`make check-docs`, `scripts/check_docs.py`) are not part of `make test` or `make lint`; they are run by hand | session |
| H11 | **Personal identifiers in files committed before M8** (found while writing the M8 documents; no committed M8 document repeats them): the owner's cluster login (user name and host) in the session files of sessions 06, 07 and 08, and as a home-directory path in the session 11 and 13 files, in `PROJECT_STATE.md` and in the old `README.md` (the last two rewritten in M8, still in history); an anonymous but tokenised UNSW-NB15 share URL and the university account address of a dataset author in `docs/evidence/provenance/unsw_nb15.json` and the session 11 file. The session files are an append-only archive and the provenance JSON is read by the integrity script, so no session edited them. Decide before any push (D12). **The M10 privacy scan (command in `sessions/2026-10-08-32-m10-final-consistency-pass.md`) found the same items and nothing new in any document written in M8, M9 or M10**; it also found the cluster host name (not a login) in sessions 18, 22 and 23, and the owner's personal e-mail address is the git author of every commit (history metadata, not a tracked file) | owner |
| H12 | **Milestone names.** The consistency-pass session (session 32) was called "M10" in its brief; `docs/ROADMAP.md` already has a stretch "M10" (offline adversarial robustness). The roadmap keeps the stretch name; the session is named in `sessions/` and `docs/AUTHORSHIP.md` | none (owner may rename, D11) |

## 4. Repository size (R1, R2)

Sizes of the tracked files at the commit named in the block below (the last commit of the session 32 content); the working tree is far larger
because the datasets under `data/raw/` are git-ignored and are never committed.

<!-- GEN:repo_sizes commit=4c01c23 -->
<sub>Generated by `scripts/build_docs.py` from `git ls-tree -r -l 4c01c23`. Do not edit by hand.</sub>

Tracked files at commit `4c01c23` (sizes are blob sizes in MB, 10^6 bytes):

| group | files | MB |
|---|---|---|
| results/logs | 88 | 10.68 |
| results/figures (.svg) | 55 | 9.28 |
| results/figures (.png) | 59 | 5.65 |
| docs | 43 | 4.90 |
| results/tables | 28 | 1.37 |
| results/figures (.json) | 59 | 0.90 |
| sessions | 34 | 0.62 |
| src | 63 | 0.55 |
| (top-level files) | 9 | 0.41 |
| tests | 59 | 0.39 |
| results/analysis | 20 | 0.35 |
| scripts | 16 | 0.05 |
| configs | 7 | 0.01 |
| data | 2 | 0.00 |
| knowledge | 1 | 0.00 |
| results/figures (.gitkeep) | 1 | 0.00 |
| all tracked files | 544 | 35.14 |

Five largest tracked files:

| file | MB |
|---|---|
| `docs/paper/saini2023-hybrid-ensemble-apt.pdf` | 4.20 |
| `results/tables/provenance.csv` | 0.62 |
| `results/figures/fig26_shap_swarm_cic_ids2017_honest_U_xgboost.svg` | 0.55 |
| `results/figures/fig26_shap_swarm_cic_ids2017_paper_mode_xgboost.svg` | 0.54 |
| `results/figures/fig26_shap_swarm_cic_ids2017_paper_mode_random_forest.svg` | 0.53 |
<!-- /GEN:repo_sizes -->

- **R1.** The SVG figures are the largest group of committed results after the run logs; the PNG and JSON
  sidecars regenerate them with `scripts/emit_m7a.py`. Options for the owner (D9): keep; drop the SVGs from
  git and regenerate them on demand; or move them to Git LFS. The paper PDF (`docs/paper/`) is the largest
  single file.
- **R2.** The Slurm job scripts used on the cluster are not in the repository (D10); the commands they ran
  are in `REPRODUCING.md`.
