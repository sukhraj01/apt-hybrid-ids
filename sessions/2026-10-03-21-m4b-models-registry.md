# Session 2026-10-03-21 — M4b: model registry + 14 models (incl. DL baselines) + hybrid RF+XGB; closes Q3 and Q5

**Milestone:** M5 (models part) + M6 (DL baselines) of ROADMAP; planner label M4b · **Files read at start:** CLAUDE.md, PROJECT_STATE.md, docs/ROADMAP.md (M5/M6), docs/ARCHITECTURE.md (`models/`), docs/ALGORITHMS.md (Algorithm 1), docs/PAPER_NOTES.md §3.3, DEV-05/06/09/15, paper PDF (Algorithm 1, §5.1), session 20 file · **Duration:** _

---

## Start-of-session state (CLAUDE.md §2b rule 4)

`git status`: "On branch main, nothing to commit, working tree clean". `ls -la .git | grep -i lock`: no output (no lock files). Nothing out of place.

## Brief

**Task:** Build `src/apt_ids/models/` (registry, the 14 paper models incl. CNN/ANN/MLP, both hybrid variants) and record Q3 and Q5 and the hybrid/DL deviations, docs first.

**Exit condition:** DEV entries committed before the code; registry holds the 14 paper models plus `hybrid_proba_avg`; tests (synthetic data) pass, incl. the F1 OR-rule pin on the pinned combo version; `make lint` and `make test` clean; PROJECT_STATE.md rewritten (<= 200 lines) with the M5 next task; tree clean.

**Out of scope:** `eval/`, `bench/harness.py`, any real-data run, RESULTS.md, SHAP, editing frozen evidence scripts, `data_cic_ids2017.py --write-sidecar`, committing data.

**Conflict noted with PROJECT_STATE.md (resolved by the brief):** the previous "Next task" text said "OR aggregation implemented by us, no `combo`". The session brief (Part A.3/A.4) overrides it: `hybrid_combo` uses the real combo `SimpleClassifierAggregator`, pinned at 0.1.3.

## Prompts (verbatim)

```
1.
SESSION: M4b — model registry + the 14 models (incl. DL baselines) + hybrid RF+XGB; closes Q3 and Q5

Read first, in order: CLAUDE.md (§2, §2b rules 1-6, §7), PROJECT_STATE.md, docs/ROADMAP.md, docs/ARCHITECTURE.md, docs/PAPER_NOTES.md (model list, Algorithm 1, findings F1 and F2), docs/paper/saini2023-hybrid-ensemble-apt.pdf (model hyperparameters and DL architecture descriptions, if given), the M3/M4a session files. Log this prompt verbatim in a new sessions/ file per repo convention.

DECISION RIGHTS: §2b rule 5 applies. Solve tactical problems yourself (installs, versions, environments, Python version for a dependency). Stop only for rule-5 stop conditions, including a blocker surviving 3 distinct approaches (log all three). NAMING RULE: if an identifier named here does not exist in the repo, find its definition by description in the session files or the paper; only if it truly does not exist, stop for that single item and say exactly what is missing. Never invent a definition in a pre-registration or a DEV entry.

PART A — planner decisions to record (docs only, DEV entry written BEFORE the code, as in M4a)
1. Q3 DECIDED: the DL baselines (CNN, ANN, MLP) ARE implemented, so the registry has all 14 paper models. Their results are reported as our own measurements; they are never presented as a reproduction of the paper's DL rows (F2: those rows are impossible and identical across tables). Reports always show measured next to paper_reported with the F2 note.
2. DL architectures: use the paper's description if the PDF gives layer sizes/epochs/optimiser; where it does not, use a small documented default (one place in config, named, justified in one line each) and record every such choice in the DEV entry as "paper under-specifies". No architecture search, no tuning to match paper numbers.
3. Hybrid: register TWO variants. hybrid_combo = paper-faithful: RandomForest + XGBoost (Algorithm 1 hyperparameters: 100 trees, learning rate 1.0, max_depth 4 as the paper gives them) aggregated via combo SimpleClassifierAggregator(method='average') exactly as the paper's code path, so F1's OR-rule behaviour of predict() for two estimators is preserved and tested. hybrid_proba_avg = honest variant: mean of the two models' predicted probabilities, thresholded at 0.5, same base-model hyperparameters. paper_mode uses hybrid_combo; honest_mode reports both. Record the F1 consequence in the DEV entry.
4. Q5: pin the combo version actually used (the F1 finding was verified on combo 0.1.3) and record it. If combo will not install on the Mac's Python 3.14, try (1) pip install of 0.1.3 into the project env, (2) a dedicated env on a Python version it supports, (3) the project's pinned alternative resolver options; only if all three fail, stop under rule 5 and report; do not reimplement it silently.

PART B — code (commit A): src/apt_ids/models/
- registry.py: a typed registry mapping model name -> factory(config, seed) returning an object with fit/predict/predict_proba (scikit-learn style), all 14 paper models plus hybrid_proba_avg. Take the exact list and each model's hyperparameters from docs/PAPER_NOTES.md and the paper; where the paper gives none, use the library defaults and record "library default" in the registry docstring. No tuning.
- Backends: classical models via scikit-learn/xgboost; DL baselines via one framework chosen tactically (document the choice; prefer what installs cleanly on the Mac, CPU only, deterministic seeding). The DL wrappers must expose the same fit/predict/predict_proba interface and be seeded.
- hybrid.py: hybrid_combo and hybrid_proba_avg as in Part A.3.
- The models never see test rows in fit; they receive only matrices already produced by the preprocess/split code (no preprocessing inside models).
- Tests (synthetic data only, fast): every registered model fits and predicts on a tiny synthetic binary problem; seeds reproducible; predict output labels in {0,1}; Algorithm 1 hyperparameters asserted on the hybrid base models; a test pinning the F1 behaviour: on a constructed case where the two base models disagree, hybrid_combo.predict follows the OR rule while hybrid_proba_avg follows the probability mean (state the exact observed behaviour of the pinned combo version in the test and in the DEV entry); a test that no model accepts or reads metadata/label columns. mypy strict, ruff clean, make lint clean, all 392 existing tests pass.

PART C — records (commit B)
DEV entries (Q3, DL under-specification, hybrid variants, Q5 combo version), docs/ROADMAP.md ticks, PROJECT_STATE.md rewritten (<=200 lines) with the next task written in it (M5: eval.metrics incl. the paper's hard-label AUC finding F1, the harness bench/harness.py implementing the paper_mode and honest_mode run orders, and the first end-to-end run on NSL-KDD). RESULTS.md untouched (no measured numbers expected; no real-data runs in this session). Tree clean at the end. Never commit data; no personal data or tokenised URLs; frozen evidence scripts untouched; do NOT run data_cic_ids2017.py --write-sidecar.

REPORT (short): commit hashes; test count; the list of the 14 registered models with backend; the combo version pinned; which DL architecture values came from the paper and which are documented defaults; decisions you made yourself; anything you stopped for.
```

## Decisions made in-session (rule 5)

- **combo (Q5), approach (1) sufficed.** `pip install -c constraints.txt combo==0.1.3` built and imported on Python 3.14.0 (sdist SHA-256 6536d6d2...57f42a, in DEV-28); approaches (2) and (3) were not needed. 0.1.3 is the newest release on PyPI. The OR rule was re-verified on the installed copy (predict == rf | xgb on 300 rows, 34 disagreements).
- **combo is a core dependency** (`combo==0.1.3` in `pyproject.toml` `dependencies`), not an extra: `paper_mode`'s hybrid needs it. It pulls `pyod` (3.6.6); `numba` was already installed via shap.
- **Backend: PyTorch**, `dl` extra; `make setup` installs `.[dev,dl]` so DL tests run in `make test` and are never skipped (no `importorskip`; a missing torch fails loudly). The first `pip install torch` stalled (half-open connection, killed after about 8 min); the retry with `--default-timeout 30 --retries 5` completed.
- **Dead end / blocker found and fixed: torch segfault.** After `import xgboost`, multi-threaded torch crashed (SIGSEGV, exit 139) in `binary_cross_entropy_with_logits`; reproduced in a 10-line script (torch alone: fine; sklearn then torch: fine; xgboost then torch: crash; `OMP_NUM_THREADS=1`: fine). Cause: xgboost and torch each load their own `libomp.dylib`. Fix: `torch.set_num_threads(1)` at import of `models/deep.py` (verified: runtime call suffices, xgboost n_jobs=4 interleaved with torch still fine); recorded in DEV-26. Approaches tried: 1 (isolate: import orders), 2 (env var), 3 (runtime `set_num_threads`); no stop condition.
- **DEEP defaults live in a torch-free `models/deep_config.py`** so `ModelConfig` can hold a `DeepConfig` without importing torch; the factory imports `deep` lazily. DEV-05's promised `configs/model_defaults.yaml` was never built (configs/ is empty); the frozen dataclasses are the pinned config (stated in DEV-26).
- **`SVC(probability=True)`** emits a sklearn 1.9 FutureWarning (removed in 1.11). Kept: it is the library-default way to get `predict_proba`, versions are pinned, and swapping to `CalibratedClassifierCV` would change the model. Revisit before any sklearn upgrade.
- **Forbidden columns.** The guard cannot recognise numeric metadata by itself, so the caller passes `ModelConfig.forbidden_columns` (from `LoadedDataset.metadata_columns` + label columns); the harness (next session) must do so. Non-numeric columns are rejected regardless.
- **Docs touched beyond DEV entries:** ARCHITECTURE (`models/` table), ALGORITHMS and NOTATION (`HybridRFXGB` -> `HybridCombo`, registry), ROADMAP ticks (M5 models, M6 `deep.py`), `util/seeding.py` docstring (stale "added at M6").
- **Informal timing, not a benchmark and not in RESULTS.md:** synthetic 60,000 x 30, one thread: ann 0.8 s/epoch (includes warm-up), mlp 0.05 s, cnn 2.0 s, so a 200-epoch CNN is about 7 min per fit.

## What was done

- `src/apt_ids/models/{base,registry,hybrid,deep,deep_config,__init__}.py` (AI-generated); tests `tests/unit/test_models_{registry,hybrid,deep}.py` (76 tests, synthetic data only); DEV-26/27/28; docs and pins listed above.
- Registered models (backend): knn, decision_tree, svm (linear), random_forest, gradient_boosting, kernel_svm (rbf), adaboost, naive_bayes, logistic_regression: scikit-learn; xgboost: xgboost; hybrid_combo: combo 0.1.3 + scikit-learn + xgboost; cnn, ann, mlp: PyTorch; hybrid_proba_avg (extra): scikit-learn + xgboost.

## Findings

- F1 pinned on the installed combo 0.1.3: `predict` is the OR of the base models' hard labels; `predict_proba` is the soft mean, so `predict` and `predict_proba` of `hybrid_combo` disagree by construction.
- Paper gives DL: 200 epochs and the 80:20 inner split only (re-checked in the PDF text); Algorithm 1 gives 100 / 1.0 / 4; nothing for the ten baselines.

## Numbers

None measured (no real-data run; RESULTS.md untouched). Tests: 468 pass (392 before + 76).

## Deviations opened or changed

DEV-26 (Q3 + DL under-specification + one-thread note), DEV-27 (hybrid variants, F1 consequence), DEV-28 (combo pin, Q5).

---

## Handover

**State after:** `models/` complete; `create(name, ModelConfig, seed)` builds any of the 14 paper models or `hybrid_proba_avg`; combo 0.1.3 and torch 2.14.1 pinned; Q3 and Q5 closed.

**Next task:** see PROJECT_STATE.md "Next task" (M5: `eval/metrics.py` incl. the hard-label AUC, `eval/run_classifier.py`, `bench/harness.py` with both run orders, first NSL-KDD end-to-end run in both modes).

**New blockers:** none. Disk: Mac has about 4.1 GiB free.

**Questions opened / closed:** Q3 closed (DEV-26); Q5 closed (DEV-28); none opened.

## Checklist

- [x] Start-of-session tree and .git lock check recorded; no out-of-band changes
- [x] `PROJECT_STATE.md` rewritten (167 lines, under 200)
- [x] `RESULTS.md` untouched (no measured number)
- [x] `docs/ROADMAP.md` boxes ticked
- [x] `docs/DEVIATIONS.md` updated (DEV-26/27/28)
- [x] Committed, message explains why
