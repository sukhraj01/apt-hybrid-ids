# CLAUDE.md

Operating contract for any Claude Code session in this repo. Read this first, every session.

---

## 1. What this project is

A full, from-scratch Python implementation and independent evaluation of the **hybrid
ensemble (Random Forest + XGBoost) APT-detection model** described in:

> N. Saini, V. Bhat Kasaragod, K. Prakasha, A. K. Das, "A hybrid ensemble machine learning
> model for detecting APT attacks based on network behavior anomaly detection,"
> *Concurrency and Computation: Practice and Experience*, vol. 35, no. 28, e7865, 2023.
> DOI: 10.1002/cpe.7865

This is an **M.Tech course project built as an extendable research base**, not a one-shot
reproduction. That means three obligations, in priority order:

1. **Reproduce** every claim the paper makes (Tables 7–11, Figures 3–27) on all four
   datasets — CSE-CIC-IDS2018, CIC-IDS2017, NSL-KDD, UNSW-NB15.
2. **Re-evaluate** those claims honestly where the paper's methodology inflates them — see
   DEV-01 (balance-before-split leakage) and DEV-08 (`Dst Port` shortcut feature) in
   particular.
3. **Repair** the design gaps the paper leaves open, without breaking (1).

Never collapse these into one number. Reproduced results and honest results live in
separate result files/sidecars and are always reported side by side. See `docs/DEVIATIONS.md`.

---

## 2. Non-negotiables

**Never generate, launch, or simulate a real network attack.** This project consumes
pre-captured, pre-labeled public benchmark traffic (CSV flow records derived from PCAPs). It
never crafts, sends, or replays packets against any host — real, virtual, or simulated. There
is no "attack-network" component in this codebase, unlike the testbeds the datasets were
originally built from.

**Never build an operational evasion tool.** Any adversarial-robustness work (ADD milestone,
`docs/ROADMAP.md`) is restricted to *offline, dataset-level* feature perturbation for research
reporting — e.g., "how much does flipping `Dst Port` change the hybrid model's score" — never
traffic crafted to bypass a real, deployed IDS. See DEV-11.

**Never acquire or synthesize new "real APT" samples.** The paper's own §6 flags the absence
of real, current APT traffic as future work. We do not attempt to fill that gap by scraping,
purchasing, or generating malicious samples/traffic of any kind. This project stays strictly
within the four named public benchmark datasets. See DEV-12.

**Never claim a number we did not measure.** Every figure in `results/` traces to a run log in
`results/logs/` with a config hash and a seed. If a number is quoted from the paper rather than
measured, it is labelled `paper_reported`, never `measured`.

**Never silently "fix" the paper.** Deviations get an entry in `docs/DEVIATIONS.md` with a
rationale, before the code lands. This includes the paper's own internal inconsistencies
(DEV-02 split ratio, DEV-06 duplicated DL rows, DEV-07 F1 arithmetic error) — we document and
correct, we do not quietly substitute a "better" number.

**Never commit raw or processed dataset files.** CSE-CIC-IDS2018, CIC-IDS2017, NSL-KDD and
UNSW-NB15 are distributed under the Canadian Institute for Cybersecurity's and UNSW's own usage
terms (attribution required, redistribution not implied). `data/raw/` and `data/processed/` are
gitignored; only code, configs, and derived summary statistics are committed.

---

## 2b. Working agreement (project owner's directive, 2026-10-01)

These four rules bind every Claude Code session and every planning or review chat. They exist so
that nothing in this repository is ever done out-of-band or "close enough".

1. **Work is specified as a scoped prompt and run as a session.** Every unit of work on this
   repository is written as a scoped prompt — a one-sentence task, checkable exit conditions, and
   an out-of-scope list — and is executed by a Claude Code session following §4. The prompt is
   logged verbatim in `sessions/`.
2. **Planning and review chats are read-only.** They may read files. They never modify the
   repository, never run git commands that take locks or write (if they must use git at all, use
   read-only forms such as `git --no-optional-locks status`), and never fetch, copy or generate
   data into it. If something needs doing, they write a prompt for a session.
3. **No workarounds.** A step is done the way it should be done, however heavy that is. If a step
   cannot be completed to its stated exit condition (missing data, missing tool or permission, a
   failing check), the session STOPS and reports what it found; it does not substitute something
   that merely resembles the step. Forbidden workarounds include, without being limited to:
   - editing or weakening a check so that it passes;
   - silently dropping a dependency or a test;
   - using a third-party mirror or look-alike in place of the official source of a dataset while
     the official source is available (once it is withdrawn, rule 6 governs);
   - fabricating or placeholder-filling a number, a prompt or a log;
   - renaming or hiding a problem instead of recording and fixing it;
   - skipping a verification because it is slow.
4. **Anything out of place is recorded first, fixed deliberately.** Whatever is found out of place
   at the start of a session (an unclean tree, a stray lock, a file nobody can account for) is
   recorded in the session file before work begins, and is fixed in a session whose brief says so.
   It is never papered over.
5. **Decision rights.** A session decides on its own, and notes in its session file: which sources,
   hosts, tools and flags to try and in what order; retries and alternative hostnames; fixing paths,
   quoting and flags; installing missing dev tooling into the project venv; choosing between
   equivalent implementations; fixing small doc inconsistencies in files it is already touching
   (listed). It stops and asks ONLY for: (a) anything that would breach §2; (b) an irreversible
   action, or one that leaves this machine / ada beyond the task (deleting the user's files,
   pushing, sending messages); (c) a licence acceptance, registration or credential the user has
   not supplied; (d) a choice that changes scientific results or experimental design (which data
   subset, which hypothesis, which paper number to trust); (e) a blocker that survives at least
   three genuinely different approaches, each logged with its exact error. A stop report lists the
   options and names a recommended default, so the user can answer in one word.
6. **Data provenance rule.** When a dataset is not available from its official host, it may be
   taken from other public sources only if: (i) its licence permits it, and the licence text and
   required citation are recorded; (ii) at least two independent copies are byte-identical by
   SHA-256 (independent = different owner/host, and not a fork or re-upload of each other; check
   repository metadata); (iii) structural checks pass; (iv) the archived official page or file is
   in the agreeing set when the Internet Archive has it; (v) the `origin_status` in the provenance
   JSON (`docs/evidence/provenance/`) says what was and was not verified. Never fabricate a hash
   or a source.

---

## 3. Repository layout

```
apt-hybrid-ids/
├── CLAUDE.md               <- you are here. how to work.
├── PROJECT_STATE.md        <- what is true right now. 200-line hard cap.
├── RESULTS.md              <- every benchmark ever run, append-only, one line each
├── README.md               <- human-facing overview
├── sessions/               <- one file per session, append-only archive
│   ├── _TEMPLATE.md
│   └── YYYY-MM-DD-NN-<slug>.md
├── knowledge/ai-usage-log/ <- transcripts, attribution material for the report
├── pyproject.toml          <- not yet created (M1)
├── Makefile                <- not yet created (M1). entry points: make repro, make honest, make figures
├── docs/
│   ├── PAPER_NOTES.md      <- section-by-section reading of the paper, GAP/FLAW/FINDING tags
│   ├── NOTATION.md         <- paper symbols/equations -> code identifiers
│   ├── ALGORITHMS.md       <- Algorithm 1 + the implicit 7-stage pipeline -> module mapping
│   ├── ARCHITECTURE.md     <- how our modules fit together
│   ├── DEVIATIONS.md       <- every place we depart from the paper, and why
│   ├── EXPERIMENTS.md      <- target numbers + reproduction protocol
│   ├── evidence/           <- paper_arithmetic.py: re-derives every [PAPER-ARITHMETIC] claim (stdlib, must exit 0)
│   ├── paper/              <- the paper, unmodified, CC BY-NC-ND
│   └── ROADMAP.md          <- milestones and current status
├── configs/                <- YAML run configs (per-dataset, paper_mode / honest_mode)
├── data/
│   ├── raw/                <- the four source datasets (gitignored)
│   └── processed/          <- cached cleaned/balanced/feature-selected splits (gitignored)
├── results/{tables,figures,logs}/
├── scripts/                <- thin CLI wrappers, no logic
├── src/apt_ids/
│   ├── util/                <- config, logging, seeding, serialization
│   ├── data/                <- per-dataset loaders (cic_ids2018, cic_ids2017, nsl_kdd, unsw_nb15)
│   ├── split/               <- paper_mode_split, honest_mode_folds (indices only; depends on util)
│   ├── preprocess/          <- stateless cleaning, label aggregation; fitted encoder + scaler
│   ├── balance/              <- SMOTETomek fit_resample only; run order lives in bench/harness
│   ├── features/             <- Pearson correlation filter, mutual information ranking, SHAP
│   ├── models/                <- 10 baseline classifiers, hybrid RF+XGBoost aggregator, CNN/ANN/MLP
│   ├── eval/                   <- metrics (Eq. 1-6), confusion matrix, ROC/AUC, run_classifier
│   └── bench/                  <- per-dataset pipeline orchestrator, Table/Figure emitters
└── tests/{unit,integration}/
```

**Rule:** `scripts/` and `src/apt_ids/bench/` may call into everything. Nothing calls back into
them. `util/` depends on nothing internal. Dependency direction is fixed and documented in
`docs/ARCHITECTURE.md` — see that file before adding an import that crosses it.

---

## 4. Session protocol — one session per task

**This project runs one session per task.** You start every session with no memory of the last
one. The files below are the only continuity that exists. Treat them as such: if something is not
written down, it did not happen.

### Start of session — read exactly this, in order

1. `CLAUDE.md` (this file) — auto-loaded
2. `PROJECT_STATE.md` — current truth, next task, blockers, open questions
3. **The context ladder below** — the docs for this task's layer, and nothing else
4. Run `git status` and `ls -la .git | grep -i lock`; record the output in the session file
   before any change (see §2b rule 4).

Then **write the session brief** into a new `sessions/YYYY-MM-DD-NN-<slug>.md` from
`sessions/_TEMPLATE.md`, *before* writing code. If the task does not fit in one sentence, it is
two tasks — say so and stop.

### Context ladder — what to read for what

| Task touches | Read | Do NOT read |
|---|---|---|
| any task | `PROJECT_STATE.md` | `sessions/*` in bulk, `RESULTS.md` in full |
| `data/`, `preprocess/` | `docs/ARCHITECTURE.md` §data/preprocess, `docs/NOTATION.md` | `docs/EXPERIMENTS.md` |
| `balance/`, `features/` | `docs/DEVIATIONS.md` DEV-01/03/04/08, `docs/ARCHITECTURE.md` | `docs/ALGORITHMS.md` |
| `models/` (baselines + hybrid) | `docs/ALGORITHMS.md` §Algorithm 1, `docs/DEVIATIONS.md` DEV-05/09 | `docs/EXPERIMENTS.md` |
| `eval/`, `bench/`, figures | `docs/EXPERIMENTS.md`, `RESULTS.md` tail | `docs/PAPER_NOTES.md` |
| honest-mode re-evaluation | `docs/DEVIATIONS.md` DEV-01/02/08/13/14, `docs/EXPERIMENTS.md` | `docs/ALGORITHMS.md` |
| departing from the paper | `docs/DEVIATIONS.md` | — |
| "why did we do X?" | `grep -l sessions/ -e "X"`, then that one file | the rest of `sessions/` |

**Never read the whole `docs/` tree "for context."** Reading the wrong two files carefully
beats reading all seven badly.

### During session

Execute → verify → record. Every benchmark gets a line in `RESULTS.md` when it finishes, not at
the end. Log prompts verbatim into the session file as you go; reconstructing them later does not
work.

### End of session — non-negotiable, and the reason the next session functions

1. **Rewrite** `PROJECT_STATE.md`. Rewrite, not append — delete what is resolved. Check it is
   still under 200 lines.
2. **Append** to `RESULTS.md`, one line per run.
3. Tick `docs/ROADMAP.md`.
4. Add or amend `docs/DEVIATIONS.md` if the paper was departed from.
5. Complete the session file: what was done, findings (**including dead ends** — an unrecorded
   dead end gets retried), and the Handover block. The **Next task** line becomes the next
   session's brief verbatim, so write it as an instruction, not a wish.
6. Commit. Message explains *why*.
7. Push, if the user has confirmed a remote is set up and wants it pushed.

A session that produced working code but no handover has failed. The code is worth less than the
context needed to continue it.

### Why the state file is capped

`PROJECT_STATE.md` is read at the start of every single session. Held at 200 lines it costs
seconds. Left to grow it becomes a few thousand lines of mostly-resolved history, gets skimmed
instead of read, and stops working precisely when the project is complex enough to need it.
Pruning it is part of the task, not cleanup after the task.

---

## 4b. Working notes

**Start of a coding task.** Check `docs/ALGORITHMS.md` for the paper's Algorithm 1 (the hybrid
aggregator) and for the implicit 7-stage pipeline (Figure 1) your module implements, before
writing anything.

Every public function that implements a paper step carries a docstring reference like
`Implements paper Fig. 1, "Data Sampling" stage.` or `Implements Alg. 1, hybrid fit/predict.`

**Determinism.** Every entry point takes `--seed`. The paper gives no seed, no `random_state`,
no library versions (`docs/PAPER_NOTES.md` [GAP], §3/§4) — we pin our own and document them, so
our own runs are at least internally reproducible even though the paper's are not.

**Two evaluation modes, always.** `paper_mode` reproduces the paper's own (leaky) protocol:
SMOTETomek on the full dataset, then a single split. `honest_mode` splits first, balances only
the training fold, and reports stratified k-fold CV with PR-AUC under the dataset's natural class
prior. Neither mode is ever presented as the only result — see `docs/DEVIATIONS.md` DEV-01/02/13/14.

**Memory discipline.** CSE-CIC-IDS2018's raw files total 16.23M rows across 10 CSVs (one file
alone is 7.9M rows). The paper's own protocol subsamples to `frac=0.002` per file *before* any
further processing (§3.2) — do the same at ingestion time, chunked, never load a raw CSV fully
into memory first. A `--full` opt-in exists for later cluster-scale work but is not the default
and is not needed to reproduce anything the paper reports.

**Timing discipline.** If `bench/` ever reports wall-clock (training time, inference latency —
not claimed by the paper, but useful for the honest re-evaluation), it reports median of N runs,
never a single sample, exactly as for any other ML benchmark.

---

## 5. Commands

```
make setup        # venv + deps
make data         # fetch/verify the four datasets into data/raw (manual download + checksum; see README)
make test          # pytest, fast unit tests only
make test-all       # includes integration tests (full per-dataset pipeline, small sample)
make repro          # paper-faithful run: balance-before-split, single 70:30 split, all 4 datasets
make honest          # leakage-safe run: split-before-balance, stratified k-fold, PR-AUC, Dst-Port ablation
make figures          # emit Tables 7-11 reproduction + Figures 3-27 into results/
make lint              # ruff + mypy
```

`setup`, `test` and `lint` exist as of M1; the rest land with the modules they run
(`docs/ROADMAP.md`). Until then, those entries document the contract the Makefile must satisfy.

Never run `make repro` or `make honest` inside a normal dev loop — they run all four datasets.
Use `make test` for iteration.

---

## 6. Environment

- Local dev box: 8 GB RAM, no GPU. Fine for NSL-KDD, UNSW-NB15, CIC-IDS2017, and the paper's own
  subsampled view of CSE-CIC-IDS2018.
- The paper never evaluates any dataset at full scale either (§3.2's `frac=0.002` is its own
  protocol, not a shortcut we invented) — so there is no "paper-faithful full-scale" target to
  chase. A `--full` CSE-CIC-IDS2018 run (all 16.23M rows) is explicitly opt-in and, if ever
  needed, is a chunked/out-of-core job, not a default.
- Target Python 3.11+. Dependencies stay minimal: `scikit-learn`, `xgboost`, `imbalanced-learn`
  (SMOTETomek), `shap`, `pandas`, `numpy`, `matplotlib`, `pyyaml`, `pytest`. A deep-learning
  backend (CNN/ANN/MLP baselines) is added only when M6 (`docs/ROADMAP.md`) starts, deliberately
  kept separate from the core ML dependency set.

---

## 7. Code conventions

- Type hints everywhere. `mypy --strict` on `src/`.
- Dataclasses for protocol/config structures (`DatasetConfig`, `MetricsRow`, `SplitResult`, ...).
- No bare `except`. No `print` — use `util.logging`.
- Evidence scripts are read-only by default; sidecars are written only with --write-sidecar.
- Metrics are always computed via `eval.metrics` (Eq. 1–6, `docs/NOTATION.md`). Never call
  `sklearn.metrics` functions directly outside that module — two call sites computing F1
  differently is exactly how DEV-07 (the paper's own F1 arithmetic error) happened to them.
- Every classifier — baseline or hybrid — is wrapped in the same `models.base.Classifier`
  protocol (`fit`, `predict`, `predict_proba`) so `eval.run_classifier()` has one call site, not
  fourteen. See `docs/ALGORITHMS.md` "structural duplication" note.
- Serialization/config-hashing for run provenance is canonical and defined once in
  `util/serialization.py`. If two modules hash a config differently, `RESULTS.md` rows stop being
  comparable.
- `paper_mode` and `honest_mode` are a parameter on the pipeline orchestrator, never two
  copy-pasted pipelines. See DEV-01/02.

---

## 8. Definition of done for a module

1. Implements the mapped pipeline stage(s), with docstring references (§4b).
2. Unit tests covering the happy path plus at least one adversarial/edge case (empty class after
   filtering, all-NaN column, single-sample Tomek pair, degenerate correlation matrix).
3. Entry in `docs/ARCHITECTURE.md` if it introduces a new boundary.
4. Entry in `docs/DEVIATIONS.md` if it departs from the paper.
5. `make lint` and `make test` clean.
