"""A miniature results/logs directory (four dataset names, synthetic data) and a RESULTS.md."""

from __future__ import annotations

from pathlib import Path

from bench_fixtures import config, make_dataset

from apt_ids.bench import harness
from apt_ids.bench.curves import CURVE_RUNS, curve_result
from apt_ids.bench.runlog import write_curve_log, write_run_log
from apt_ids.bench.study import StudyConfig
from apt_ids.util.config import DatasetConfig

MODELS = (
    "decision_tree",
    "naive_bayes",
    "logistic_regression",
    "knn",
    "random_forest",
    "hybrid_combo",
)
DATASET_KEYS = ("cse_cic_ids2018", "cic_ids2017", "nsl_kdd", "unsw_nb15")
SLUG = {
    "cse_cic_ids2018": "cse-cic-ids2018",
    "cic_ids2017": "cic-ids2017",
    "nsl_kdd": "nsl-kdd",
    "unsw_nb15": "unsw-nb15",
}
RESULTS_NAME = {
    "decision_tree": "decision-tree",
    "naive_bayes": "naive-bayes",
    "logistic_regression": "logistic-regression",
    "knn": "knn",
    "random_forest": "random-forest",
    "hybrid_combo": "hybrid-rf-xgb",
}


def paper_results_md() -> str:
    """A RESULTS.md in the real format: Table 7-10 rows for the models above, AUC notes."""
    lines = ["# Results Log", ""]
    for i, ds in enumerate(DATASET_KEYS):
        for j, m in enumerate(MODELS):
            acc = 0.90 + 0.01 * j + 0.001 * i
            body = (
                f"acc={acc:.4f} prec={acc - 0.005:.4f} rec={acc - 0.01:.4f} f1={acc - 0.0075:.4f} "
                f"tnr={acc + 0.002:.4f} fpr={1 - acc - 0.002:.4f} fnr={1 - acc + 0.01:.4f}"
            )
            note = "Table 7"
            if m == "hybrid_combo":
                body += f" auc={acc:.4f} tp=700 tn=800 fp=40 fn=60"
            if ds == "cse_cic_ids2018" and m == "random_forest":
                note += "; AUC 0.9865 (Fig. 12)"
            if ds == "cse_cic_ids2018" and m == "logistic_regression":
                note += "; AUC 0.9840 (Fig. 14)"  # the real file has KNN's note on another row
            lines.append(
                f"2023-06-26 | detection/{SLUG[ds]} | {RESULTS_NAME[m]:<20} | {body} "
                f"| paper_reported | — | {note}"
            )
    lines.append(
        "2023-06-26 | detection/cic-ids2017 | cnn-prose            | acc=0.9971 "
        "| paper_reported | — | prose"
    )
    return "\n".join(lines) + "\n"


def build_logs(
    directory: Path, datasets: tuple[str, ...] = DATASET_KEYS, curves: bool = True
) -> None:
    """Paper seeds 0-2, honest arms U and B (2 folds) and, optionally, the two curve logs."""
    ds = make_dataset()
    for key in datasets:
        cfg = config(MODELS, dataset=key, n_folds=2)
        for seed in (0, 1, 2):
            write_run_log(harness.run_paper_mode(ds, cfg, seed), directory)
        for arm in ("U", "B"):
            write_run_log(harness.run_honest_mode(ds, cfg, 0, arm), directory)  # type: ignore[arg-type]
        if curves:
            study = StudyConfig(
                dataset=DatasetConfig(name=key, raw_dir=Path("unused"), sample_frac=1.0),
                pipeline=cfg,
                paper_seeds=(0, 1, 2),
                honest_seed=0,
                honest_arms=("U", "B"),
            )
            for run in CURVE_RUNS:
                res = curve_result(study, ds, run, 20)
                write_curve_log(res, directory, 20, 1 if run.startswith("honest") else None)
