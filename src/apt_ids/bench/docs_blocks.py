"""Generated blocks of the write-up documents (docs/DEVIATIONS.md DEV-37 item 1).

A document holds ``<!-- GEN:name key=value ... -->`` ... ``<!-- /GEN:name -->`` regions.
Everything between the two markers is produced here from committed files only (result CSVs, run
logs, ``RESULTS.md``, evidence sidecars, ``git ls-tree``), never typed by hand. ``replace_blocks``
rewrites the regions; ``stale_blocks`` reports the regions whose content differs from a fresh
render. No number is computed that is not a plain difference, count or ratio of committed numbers;
metrics themselves come from ``eval.metrics`` through the logs.

Implements no paper step; it is the traceability layer of the M8 documents.
"""

from __future__ import annotations

import csv
import json
import math
import re
import subprocess
from collections.abc import Callable, Sequence
from dataclasses import dataclass
from pathlib import Path

from apt_ids.bench.tables import PaperRow, parse_paper_rows

DATASETS: tuple[tuple[str, int, str], ...] = (
    ("cse_cic_ids2018", 7, "CSE-CIC-IDS2018"),
    ("cic_ids2017", 8, "CIC-IDS2017"),
    ("nsl_kdd", 9, "NSL-KDD"),
    ("unsw_nb15", 10, "UNSW-NB15"),
)
RESULTS_SLUG = {
    "cse_cic_ids2018": "cse-cic-ids2018",
    "cic_ids2017": "cic-ids2017",
    "nsl_kdd": "nsl-kdd",
    "unsw_nb15": "unsw-nb15",
}
DATASET_LABEL = {key: label for key, _, label in DATASETS}
PANELS = ("paper_reported", "paper_mode", "honest_U", "honest_B")

BLOCK_RE = re.compile(
    r"<!-- GEN:(?P<name>\w+)(?P<params>[^>]*?) -->\n(?P<body>.*?)<!-- /GEN:(?P=name) -->",
    re.DOTALL,
)

#: A generator returns (the repo-relative source files it read, the Markdown body).
Generated = tuple[list[str], str]


class BlockError(Exception):
    """A block names an unknown generator, a missing parameter or a missing source."""


# --------------------------------------------------------------------------------- helpers
def _read_csv(root: Path, rel: str) -> list[dict[str, str]]:
    with (root / rel).open(newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


def _fnum(text: str) -> float | None:
    return float(text) if text not in ("", "nan", "None") else None


def md_table(headers: Sequence[str], rows: Sequence[Sequence[str]]) -> str:
    """A GitHub-flavoured Markdown table."""
    lines = ["| " + " | ".join(headers) + " |", "|" + "|".join("---" for _ in headers) + "|"]
    lines += ["| " + " | ".join(r) + " |" for r in rows]
    return "\n".join(lines) + "\n"


def _pct(x: float) -> str:
    return f"{100 * x:.2f}"


def _signed(x: float, digits: int = 4) -> str:
    return f"{x:+.{digits}f}"


def _measured_text(row: dict[str, str], panel: str) -> str:
    mean, std = _fnum(row[f"{panel}_mean"]), _fnum(row[f"{panel}_std"])
    k, n = int(row[f"{panel}_k"] or 0), int(row[f"{panel}_n"] or 0)
    if mean is None or k == 0:
        return "n/a" if panel == "paper_reported" else "NOT RUN"
    text = _pct(mean) if std is None else f"{_pct(mean)}±{_pct(std)}"
    return text if k == n else f"{text} ({k}/{n})"


def _table_rows(root: Path, dataset: str) -> tuple[str, list[dict[str, str]]]:
    number = {key: no for key, no, _ in DATASETS}[dataset]
    rel = f"results/tables/table_{number}_{RESULTS_SLUG[dataset]}.csv"
    return rel, _read_csv(root, rel)


def _models_in_order(rows: list[dict[str, str]]) -> list[str]:
    seen: list[str] = []
    for r in rows:
        if r["model"] not in seen:
            seen.append(r["model"])
    return seen


def _split(params: dict[str, str], key: str, default: str) -> list[str]:
    return [p for p in params.get(key, default).split(",") if p]


# --------------------------------------------------------------------- (c) per-dataset tables
def gen_cmp(root: Path, params: dict[str, str]) -> Generated:
    """paper_reported vs paper_mode vs honest arms, accuracy and F1, one dataset."""
    dataset = params["dataset"]
    rel, rows = _table_rows(root, dataset)
    out: list[list[str]] = []
    for model in _models_in_order(rows):
        acc = next(r for r in rows if r["model"] == model and r["metric"] == "accuracy")
        f1 = next(r for r in rows if r["model"] == model and r["metric"] == "f1")
        paper_f1, mode_f1 = _fnum(f1["paper_reported_mean"]), _fnum(f1["paper_mode_mean"])
        delta = (
            "n/a" if paper_f1 is None or mode_f1 is None else _signed(100 * (mode_f1 - paper_f1), 2)
        )
        marks = f1["markers"] or acc["markers"]
        out.append(
            [
                model + (f" [{marks}]" if marks else ""),
                _measured_text(acc, "paper_reported"),
                _measured_text(acc, "paper_mode"),
                _measured_text(f1, "paper_reported"),
                _measured_text(f1, "paper_mode"),
                delta,
                _measured_text(f1, "honest_U"),
                _measured_text(f1, "honest_B"),
            ]
        )
    body = md_table(
        [
            "model",
            "acc paper",
            "acc paper_mode",
            "F1 paper",
            "F1 paper_mode",
            "F1 diff (pp)",
            "F1 honest U",
            "F1 honest B",
        ],
        out,
    )
    prov = _read_csv(root, "results/tables/provenance.csv")
    prev = {
        r["panel"]: r["text"]
        for r in prov
        if r["dataset"] == dataset and r["metric"] == "prevalence" and r["model"] in ("", "*")
    }
    if not prev:
        prev = {
            r["panel"]: r["text"]
            for r in prov
            if r["dataset"] == dataset and r["metric"] == "prevalence"
        }
    body += (
        "\nTest prevalence (attack share of the test rows): "
        + "; ".join(f"{p} {prev[p]}" for p in PANELS if p in prev)
        + ".\n"
    )
    return [rel, "results/tables/provenance.csv"], body


def gen_prevalence(root: Path, params: dict[str, str]) -> Generated:
    """Test prevalence per dataset and panel."""
    prov = _read_csv(root, "results/tables/provenance.csv")
    rows: list[list[str]] = []
    for key, _, label in DATASETS:
        cells: dict[str, str] = {}
        for r in prov:
            if r["dataset"] == key and r["metric"] == "prevalence":
                cells.setdefault(r["panel"], r["text"])
        rows.append([label] + [cells.get(p, "n/a") for p in PANELS])
    return ["results/tables/provenance.csv"], md_table(["dataset", *PANELS], rows)


def gen_incomplete(root: Path, params: dict[str, str]) -> Generated:
    """Every F1 cell computed from fewer runs than planned or from none (NOT RUN)."""
    rows: list[list[str]] = []
    sources: list[str] = []
    for key, _, label in DATASETS:
        rel, table = _table_rows(root, key)
        sources.append(rel)
        for r in table:
            if r["metric"] != "f1":
                continue
            for panel in PANELS[1:]:
                k, n = int(r[f"{panel}_k"] or 0), int(r[f"{panel}_n"] or 0)
                if k < n:
                    rows.append([label, r["model"], panel, f"{k} of {n}"])
    return sources, md_table(["dataset", "model", "panel", "runs with a value"], rows)


# ------------------------------------------------------------------------- (d) decomposition
def gen_decomposition(root: Path, params: dict[str, str]) -> Generated:
    """D_synth / D_leak / D_bal / D_prev, mean (units above zero / units)."""
    metric = params.get("metric", "f1")
    models = _split(params, "models", "random_forest,xgboost,hybrid_combo,hybrid_proba_avg")
    rel = "results/analysis/m6b_decomposition.csv"
    data = _read_csv(root, rel)
    quantities = ("D_synth", "D_leak", "D_bal", "D_prev")
    rows: list[list[str]] = []
    for key, _, label in DATASETS:
        for model in models:
            cells = []
            for q in quantities:
                hit = next(
                    r
                    for r in data
                    if r["dataset"] == key
                    and r["model"] == model
                    and r["quantity"] == q
                    and r["metric"] == metric
                )
                cells.append(
                    f"{_signed(float(hit['mean']))} ({hit['n_positive']}/{hit['n_units']})"
                )
            rows.append([label, model, *cells])
    return [rel], md_table(["dataset", "model", *quantities], rows)


def gen_ablation(root: Path, params: dict[str, str]) -> Generated:
    """With-port minus without-port, paired per unit."""
    models = _split(params, "models", "random_forest,xgboost")
    quantity = params.get("quantity", "with-without_H0/natural").replace("_", " ")
    metrics = _split(params, "metrics", "f1,roc_auc")
    rel = "results/analysis/m6b_ablation_with_minus_without.csv"
    data = _read_csv(root, rel)
    rows: list[list[str]] = []
    for key in ("cic_ids2017", "cse_cic_ids2018"):
        for model in models:
            cells = []
            for metric in metrics:
                hit = next(
                    r
                    for r in data
                    if r["dataset"] == key
                    and r["model"] == model
                    and r["quantity"] == quantity
                    and r["metric"] == metric
                )
                cells.append(
                    f"{_signed(float(hit['mean']))} ({hit['n_positive']}/{hit['n_units']})"
                )
            rows.append([DATASET_LABEL[key], model, *cells])
    return [rel], md_table(["dataset", "model", *[f"{m} diff" for m in metrics]], rows)


def gen_port_only(root: Path, params: dict[str, str]) -> Generated:
    """The single-feature check: a model trained on the port column alone (arm H0_port_only)."""
    rel = "results/analysis/m6b_levels.csv"
    data = _read_csv(root, rel)
    rows: list[list[str]] = []
    for key in ("cic_ids2017", "cse_cic_ids2018"):
        for model in ("decision_tree", "xgboost"):
            for view in ("natural", "P"):
                vals = {
                    r["metric"]: r["mean"]
                    for r in data
                    if r["dataset"] == key
                    and r["variant"] == "ablation"
                    and r["arm"] == "H0_port_only"
                    and r["model"] == model
                    and r["view"] == view
                }
                n_units = next(
                    r["n_units"]
                    for r in data
                    if r["dataset"] == key
                    and r["arm"] == "H0_port_only"
                    and r["model"] == model
                    and r["view"] == view
                )
                rows.append(
                    [
                        DATASET_LABEL[key],
                        model,
                        view,
                        n_units,
                        f"{float(vals['recall']):.4f}",
                        f"{float(vals['specificity']):.4f}",
                        f"{float(vals['f1']):.4f}",
                    ]
                )
    return [rel], md_table(
        ["dataset", "model (port column only)", "view", "units", "recall", "specificity", "F1"],
        rows,
    )


_PORT_NAMES = ("dst port", "destination port")


def gen_ports(root: Path, params: dict[str, str]) -> Generated:
    """Port rank by mean |SHAP| and by MI (M7b units) and by MI over the 15 H0 train folds (M6b)."""
    shap_rel = "results/tables/shap_summary.csv"
    mi_rel = "results/analysis/m6b_mi_top10_h0.csv"
    shap = _read_csv(root, shap_rel)
    rows: list[list[str]] = []
    for r in shap:
        if not r["port_rank"]:
            continue
        rows.append(
            [
                DATASET_LABEL[r["dataset"]],
                r["mode"],
                f"{r['model']} ({r['output_space']})",
                r["port_rank"],
                r["port_mean_abs_shap"],
                r["port_mi_rank"],
                r["spearman_shap_vs_mi"],
            ]
        )
    body = md_table(
        [
            "dataset",
            "mode",
            "model (output space)",
            "port rank by mean abs SHAP",
            "mean abs SHAP",
            "port MI rank in that unit's train split (Pearson-kept columns)",
            "Spearman SHAP vs MI",
        ],
        rows,
    )
    mi = _read_csv(root, mi_rel)
    mi_rows: list[list[str]] = []
    for key in ("cic_ids2017", "cse_cic_ids2018"):
        top = [r for r in mi if r["dataset"] == key and r["variant"] == "main"]
        hit = next((r for r in top if r["feature"].lower() in _PORT_NAMES), None)
        mi_rows.append(
            [
                DATASET_LABEL[key],
                top[0]["feature"],
                hit["rank"] if hit else "not in top 10",
                hit["mean_mi"] if hit else "n/a",
                hit["fits_present"] + "/" + hit["fits"] if hit else "n/a",
            ]
        )
    body += (
        "\nMean MI score over the (fold seed, fold) H0 fits of M6b (no balancing; the mean is over"
        " the fits where the column survived the Pearson filter), top 10 only:\n\n"
        + md_table(
            [
                "dataset",
                "MI rank 1",
                "port rank",
                "port mean MI",
                "fits where the port survived the Pearson filter",
            ],
            mi_rows,
        )
    )
    return [shap_rel, mi_rel], body


def gen_shap_agreement(root: Path, params: dict[str, str]) -> Generated:
    """paper_mode vs honest arm U, SHAP top-k overlap per dataset and model."""
    rel = "results/tables/shap_agreement.csv"
    rows = [
        [
            DATASET_LABEL[r["dataset"]],
            r["model"],
            f"{r['top5_overlap']}/5",
            f"{r['top10_overlap']}/10",
            f"{r['spearman_paper_vs_honest']} (n={r['spearman_n']})",
        ]
        for r in _read_csv(root, rel)
    ]
    return [rel], md_table(
        ["dataset", "model", "top-5 overlap", "top-10 overlap", "Spearman paper_mode vs honest U"],
        rows,
    )


def gen_shap_top5(root: Path, params: dict[str, str]) -> Generated:
    """Top-5 features by mean |SHAP| per unit and model."""
    rel = "results/tables/shap_summary.csv"
    rows = [
        [DATASET_LABEL[r["dataset"]], r["mode"], f"{r['model']} ({r['output_space']})", r["top5"]]
        for r in _read_csv(root, rel)
    ]
    return [rel], md_table(
        ["dataset", "mode", "model (output space)", "top 5 by mean abs SHAP"], rows
    )


def gen_hybrid(root: Path, params: dict[str, str]) -> Generated:
    """The paper's hybrid beside hybrid_combo (OR rule) and hybrid_proba_avg."""
    rel = "results/analysis/m6b_hybrid_comparison.csv"
    rows: list[list[str]] = []
    for r in _read_csv(root, rel):

        def rp(prefix: str, r: dict[str, str] = r) -> str:
            return "yes" if float(r[f"{prefix}_rec"]) > float(r[f"{prefix}_prec"]) else "no"

        rows.append(
            [
                DATASET_LABEL[r["dataset"]],
                f"{float(r['paper_f1']):.4f}",
                f"{float(r['combo_f1']):.4f}",
                f"{float(r['proba_f1']):.4f}",
                f"{float(r['combo_gap']):.4f}",
                f"{float(r['proba_gap']):.4f}",
                r["closer"],
                f"{rp('paper')} / {rp('combo')} / {rp('proba')}",
            ]
        )
    return [rel], md_table(
        [
            "dataset",
            "paper F1",
            "hybrid_combo F1",
            "hybrid_proba_avg F1",
            "abs gap combo",
            "abs gap proba_avg",
            "closer to the paper",
            "recall > precision (paper / combo / proba_avg)",
        ],
        rows,
    )


def gen_table11(root: Path, params: dict[str, str]) -> Generated:
    """The hybrid's accuracy: the paper's own row against both measured hybrid variants."""
    rel = "results/tables/table_11_hybrid_accuracy.csv"
    data = _read_csv(root, rel)
    rows: list[list[str]] = []
    for model in ("hybrid_combo", "hybrid_proba_avg"):
        for panel in PANELS:
            cells = []
            for key, _, _ in DATASETS:
                hit = next(
                    (
                        r
                        for r in data
                        if r["dataset"] == key and r["model"] == model and r["panel"] == panel
                    ),
                    None,
                )
                if hit is None or hit["status"] != "ok":
                    cells.append("n/a")
                    continue
                std = _fnum(hit["std"])
                cells.append(_pct(float(hit["mean"])) + ("" if std is None else f"±{_pct(std)}"))
            if any(c != "n/a" for c in cells):
                rows.append([model, panel, *cells])
    return [rel], md_table(["model", "panel", *[label for _, _, label in DATASETS]], rows)


def gen_prev_sanity(root: Path, params: dict[str, str]) -> Generated:
    """Largest absolute change of prevalence-insensitive metrics between a view and its P view."""
    rel = "results/analysis/m6b_prevalence_sanity.csv"
    data = _read_csv(root, rel)
    metrics = ("recall", "specificity", "balanced_accuracy", "roc_auc")
    rows: list[list[str]] = []
    for key, _, label in DATASETS:
        for pair in ("H0/natural vs P", "H1/natural vs P", "L/real vs real_P"):
            vals = {
                r["metric"]: float(r["max_abs_diff"])
                for r in data
                if r["dataset"] == key and r["pair"] == pair
            }
            rows.append([label, pair, *[f"{vals[m]:.4f}" for m in metrics]])
    return [rel], md_table(["dataset", "pair", *[f"max abs diff {m}" for m in metrics]], rows)


# ----------------------------------------------------------------------------- (a) paper audit
def _paper_rows(root: Path) -> dict[tuple[str, str], PaperRow]:
    return parse_paper_rows(root / "RESULTS.md")


def gen_eq4(root: Path, params: dict[str, str]) -> Generated:
    """Eq. 4 applied to every paper_reported Table 7-10 row (tolerance 0.0015)."""
    tol = 0.0015
    rows = _paper_rows(root)
    checked, bad = 0, []
    for (slug, name), row in sorted(rows.items()):
        v = row.values
        if not {"prec", "rec", "f1"} <= v.keys():
            continue
        checked += 1
        eq4 = 2 * v["prec"] * v["rec"] / (v["prec"] + v["rec"])
        if abs(eq4 - v["f1"]) > tol:
            bad.append(
                [slug, name, f"{v['prec']:.4f}", f"{v['rec']:.4f}", f"{v['f1']:.4f}", f"{eq4:.4f}"]
            )
    head = (
        f"{checked} paper_reported rows with precision, recall and F1; "
        f"{len(bad)} differ from Eq. 4 by more than {tol}:\n\n"
    )
    return ["RESULTS.md"], head + md_table(
        ["dataset", "model", "precision", "recall", "printed F1", "F1 from Eq. 4"], bad
    )


def _implied_prevalence(v: dict[str, float]) -> tuple[float, float]:
    """(prevalence implied by accuracy, by precision) from acc, prec, rec and tnr."""
    from_acc = (v["acc"] - v["tnr"]) / (v["rec"] - v["tnr"])
    fpr = 1 - v["tnr"]
    from_prec = v["prec"] * fpr / (v["rec"] * (1 - v["prec"]) + v["prec"] * fpr)
    return from_acc, from_prec


def gen_dl(root: Path, params: dict[str, str]) -> Generated:
    """CNN / ANN / MLP rows: identical across the tables; the prevalence each metric implies."""
    rows = _paper_rows(root)
    out: list[list[str]] = []
    for model in ("cnn", "ann", "mlp"):
        per_ds = [rows[(f"{RESULTS_SLUG[k]}", model)] for k, _, _ in DATASETS]
        identical = all(r.values == per_ds[0].values for r in per_ds)
        acc_p, prec_p = _implied_prevalence(per_ds[0].values)
        out.append(
            [
                model,
                "yes" if identical else "no",
                f"{per_ds[0].values['acc']:.4f}",
                f"{per_ds[0].values['prec']:.4f}",
                f"{acc_p:.3f}",
                f"{prec_p:.3f}",
            ]
        )
    return ["RESULTS.md"], md_table(
        [
            "model",
            "all 7 metrics equal in Tables 7-10",
            "accuracy",
            "precision",
            "prevalence implied by accuracy",
            "prevalence implied by precision",
        ],
        out,
    )


def gen_auc(root: Path, params: dict[str, str]) -> Generated:
    """The paper's six 'AUC' legends against (TPR + TNR) / 2, from the model's own table row."""
    from apt_ids.bench.tables import paper_auc_rows

    rows = _paper_rows(root)
    names = {"hybrid_combo": "hybrid-rf-xgb", "random_forest": "random-forest", "knn": "knn"}
    out: list[list[str]] = []
    for (dataset, model), (auc, _) in sorted(paper_auc_rows(rows).items()):
        v = rows[(RESULTS_SLUG[dataset], names[model])].values
        row_bal = (v["rec"] + v["tnr"]) / 2
        counts = "n/a (no counts printed)"
        if "tp" in v:
            tp, tn, fp, fn = (v[k] for k in ("tp", "tn", "fp", "fn"))
            counts = f"{(tp / (tp + fn) + tn / (tn + fp)) / 2:.6f}"
        out.append([DATASET_LABEL[dataset], model, f"{auc:.4f}", f"{row_bal:.5f}", counts])
    return ["RESULTS.md", "src/apt_ids/bench/tables.py"], md_table(
        [
            "dataset",
            "model",
            "printed AUC legend",
            "(recall + TNR) / 2, table row (4-decimal inputs)",
            "(recall + TNR) / 2, hybrid confusion counts",
        ],
        out,
    )


def gen_f4(root: Path, params: dict[str, str]) -> Generated:
    """Test size, prevalence and the n window implied by the paper's hybrid confusion counts."""
    rows = _paper_rows(root)
    out: list[list[str]] = []
    for key, _, label in DATASETS:
        v = rows[(RESULTS_SLUG[key], "hybrid-rf-xgb")].values
        tp, tn, fp, fn = (int(v[k]) for k in ("tp", "tn", "fp", "fn"))
        n_test = tp + tn + fp + fn
        prevalence = (tp + fn) / n_test
        z = (prevalence - 0.5) / math.sqrt(0.25 / n_test)
        window = [
            n
            for n in range(int(n_test / 0.3) - 5, int(n_test / 0.3) + 6)
            if (3 * n + 9) // 10 == n_test
        ]
        out.append(
            [
                label,
                str(n_test),
                f"{prevalence:.3f}",
                f"{z:.1f}",
                f"{window[0]:,}-{window[-1]:,}",
            ]
        )
    return ["RESULTS.md"], md_table(
        [
            "dataset",
            "test rows (tp+tn+fp+fn)",
            "test prevalence",
            "z against .5",
            "n with ceil(0.3 n) = test rows",
        ],
        out,
    )


def gen_sampling(root: Path, params: dict[str, str]) -> Generated:
    """Verdicts of the pre-registered sampling-rule checks, read from the evidence sidecars."""
    files = {
        "nsl": "results/logs/data_nsl_kdd_perfile_ed44a12351a2742b.json",
        "c17": "results/logs/data_cic_ids2017_b13971f0deee8c64.json",
        "cse": "results/logs/data_cse_cic_ids2018_7e468b110b270cf6.json",
        "unsw": "results/logs/data_unsw_nb15_87aca3c544ef6aad.json",
    }
    d = {k: json.loads((root / v).read_text("utf-8")) for k, v in files.items()}
    nsl, c17, cse, unsw = d["nsl"], d["c17"], d["cse"], d["unsw"]
    rows = [
        [
            "NSL-KDD (Table 5)",
            f"E1 {nsl['E1']['verdict']}: per-file round-half-up(0.4 n) summed over Train+, Test+",
            f"total {nsl['E1']['total']}, "
            f"all class diffs {sorted(set(nsl['E1']['diff'].values()))}",
            "post-hoc rule, replicated on CIC-IDS2017",
        ],
        [
            "CIC-IDS2017 (Table 4)",
            f"exact rules {', '.join(c17['D1']['exact_rules'])}; global scope exact: "
            f"{bool(c17['D2']['exact_matches_per_scope']['global'])}",
            f"Benign: Table 4 {c17['D1']['table4_benign']}, "
            f"per-file {c17['D1']['benign_per_file_half_up']}, "
            f"global {c17['D1']['benign_global_half_up']}",
            "the scopes differ by one Benign row",
        ],
        [
            "CSE-CIC-IDS2018 (Table 3)",
            f"exact rules {len(cse['D1']['exact_rules'])} of 4; "
            f"scopes discriminated: {cse['D1']['scopes_discriminated']}",
            f"Table 2 cells equal {cse['D0']['cells_equal']} of {cse['D0']['cells_total']}",
            "the data cannot tell the scopes or the roundings apart",
        ],
        [
            "UNSW-NB15 (Table 6)",
            f"D1 {unsw['D1']['verdict']}; D2 (no balancing) {unsw['D2']['verdict']}",
            f"recalled counts equal {unsw['D0']['cells_equal']} of {unsw['D0']['cells_total']}",
            "no source, rule or blank policy tried reproduces it",
        ],
    ]
    return list(files.values()), md_table(["dataset (table)", "verdict", "numbers", "note"], rows)


# --------------------------------------------------------------------------- gates and compute
def gen_gates(root: Path, params: dict[str, str]) -> Generated:
    """The sanity gates that tie re-run units to the committed run logs."""
    curve_rel = "results/analysis/m7a_curve_sanity_gate.csv"
    shap_rel = "results/tables/shap_summary.csv"
    curve = _read_csv(root, curve_rel)
    shap = _read_csv(root, shap_rel)
    pairs = {(r["dataset"], r["mode"]): r["gate"] for r in shap}
    rows = [
        [
            "curve runs vs the M5 run logs (M7a)",
            f"{sum(r['verdict'] == 'PASS' for r in curve)} of {len(curve)} PASS",
            f"{sum(r['rule'].startswith('exact') for r in curve)} compared exactly",
            f"{sum(int(r['n_nonzero']) for r in curve)} non-zero differences",
        ],
        [
            "SHAP re-trained models vs the run logs (M7b)",
            f"{sum(g == 'PASS' for g in pairs.values())} of {len(pairs)} (dataset, mode) PASS",
            "exact",
            f"additivity ok in {sum(r['additivity_ok'] == 'True' for r in shap)} "
            f"of {len(shap)} model units",
        ],
    ]
    return [curve_rel, shap_rel], md_table(["gate", "outcome", "rule", "detail"], rows)


def gen_compute(root: Path, params: dict[str, str]) -> Generated:
    """Wall time and platform per study, from the committed run logs (top level of results/logs)."""
    logs_dir = root / "results" / "logs"
    studies = (
        ("run_", "M5 / M5b-d runs (paper_mode x3 seeds, honest U and B x5 folds)"),
        ("m6b_", "M6b analysis units"),
        ("curves_", "M7a curve runs"),
        ("shap_", "M7b SHAP units"),
    )
    rows: list[list[str]] = []
    sources: list[str] = []
    for prefix, title in studies:
        for key, _, label in DATASETS:
            seconds, plat, py, n = 0.0, set(), set(), 0
            for p in sorted(logs_dir.glob(f"{prefix}{key}_*.json")):
                d = json.loads(p.read_text("utf-8"))
                if d.get("dataset") != key:
                    continue
                n += 1
                seconds += float(d["seconds_total"])
                plat.add(d["environment"]["platform"].split("-")[0])
                py.add(d["environment"]["python"])
                sources.append(f"results/logs/{p.name}")
            if n:
                rows.append(
                    [
                        title,
                        label,
                        str(n),
                        f"{seconds:.0f}",
                        "/".join(sorted(plat)),
                        "/".join(sorted(py)),
                    ]
                )
    return sources, md_table(
        ["study", "dataset", "logs", "summed seconds_total", "platform", "python"], rows
    )


def gen_environment(root: Path, params: dict[str, str]) -> Generated:
    """Library versions pinned in constraints.txt (Mac) beside those in the ada run logs."""
    pins: dict[str, str] = {}
    header: list[str] = []
    for line in (root / "constraints.txt").read_text("utf-8").splitlines():
        if line.startswith("#"):
            header.append(line.lstrip("# ").strip())
        elif "==" in line:
            name, ver = line.split("==", 1)
            pins[name.strip().lower()] = ver.strip()
    versions: dict[str, set[str]] = {}
    pythons: set[str] = set()
    platforms: set[str] = set()
    sources: list[str] = ["constraints.txt"]
    for p in sorted((root / "results" / "logs").glob("run_*.json")):
        env = json.loads(p.read_text("utf-8"))["environment"]
        sources.append(f"results/logs/{p.name}")
        pythons.add(env["python"])
        platforms.add(env["platform"].split("-")[0] + " " + env["machine"])
        for lib, ver in env["libraries"].items():
            versions.setdefault(lib, set()).add(ver)
    rows = [
        [lib, ", ".join(sorted(vers)), pins.get(lib.lower(), "not pinned")]
        for lib, vers in sorted(versions.items())
    ]
    plat = next(h for h in header if h.startswith("platform:"))
    py = next(h for h in header if h.startswith("python:"))
    body = md_table(
        ["library", "recorded in the run logs (ada)", "pinned in constraints.txt"], rows
    )
    body += (
        f"\nRun logs: python {', '.join(sorted(pythons))} on {', '.join(sorted(platforms))}. "
        f"constraints.txt header: {plat}; {py}.\n"
    )
    return sources, body


# ---------------------------------------------------------------------- inventory and size
def gen_figures(root: Path, params: dict[str, str]) -> Generated:
    """Figure files by family (number prefix), counted from results/figures."""
    figs = sorted((root / "results" / "figures").glob("*.png"))
    families: dict[str, int] = {}
    for p in figs:
        m = re.match(r"(fig\d+x?|m\d+_fig)\d*_", p.name)
        if m:
            families[m[1]] = families.get(m[1], 0) + 1
    rows = [[k, str(v)] for k, v in sorted(families.items())]
    rows.append(["total PNG figures", str(len(figs))])
    return ["results/figures/"], md_table(["figure family (file prefix)", "PNG files"], rows)


def _git(root: Path, *args: str) -> str:
    return subprocess.run(
        ["git", "--no-optional-locks", *args],
        cwd=root,
        check=True,
        capture_output=True,
        text=True,
    ).stdout


def gen_repo_sizes(root: Path, params: dict[str, str]) -> Generated:
    """Tracked-file sizes at a fixed commit (``commit=<hash>``): by group, and the five largest."""
    commit = params["commit"]
    entries: list[tuple[int, str]] = []
    for line in _git(root, "ls-tree", "-r", "-l", commit).splitlines():
        meta, path = line.split("\t", 1)
        entries.append((int(meta.split()[3]), path))
    groups: dict[str, list[int]] = {}
    for size, path in entries:
        top = path.split("/")[0] if "/" in path else "(top-level files)"
        if top == "results":
            sub = path.split("/")[1]
            ext = path.rsplit(".", 1)[-1] if "." in path.split("/")[-1] else "none"
            top = f"results/{sub}" + (f" (.{ext})" if sub == "figures" else "")
        groups.setdefault(top, []).append(size)
    rows = [
        [g, str(len(v)), f"{sum(v) / 1e6:.2f}"]
        for g, v in sorted(groups.items(), key=lambda kv: -sum(kv[1]))
    ]
    total = sum(s for s, _ in entries)
    rows.append(["all tracked files", str(len(entries)), f"{total / 1e6:.2f}"])
    body = f"Tracked files at commit `{commit}` (sizes are blob sizes in MB, 10^6 bytes):\n\n"
    body += md_table(["group", "files", "MB"], rows)
    largest = sorted(entries, reverse=True)[:5]
    body += "\nFive largest tracked files:\n\n" + md_table(
        ["file", "MB"], [[f"`{p}`", f"{s / 1e6:.2f}"] for s, p in largest]
    )
    return [f"git ls-tree -r -l {commit}"], body


# ---------------------------------------------------------------------- authorship sessions
_TITLE = re.compile(r"^# Session (?P<id>\S+) — (?P<title>.*)$")


def _session_id(path: Path) -> str:
    m = _TITLE.match(path.read_text("utf-8").splitlines()[0])
    if m is None:
        raise BlockError(f"{path.name}: first line is not a session title")
    return m["id"]


def gen_sessions(root: Path, params: dict[str, str]) -> Generated:
    """One row per session file (date, link, title) joined with docs/authorship_sessions.csv."""
    meta_rel = "docs/authorship_sessions.csv"
    meta = {r["session"]: r for r in _read_csv(root, meta_rel)}
    rows: list[list[str]] = []
    sources = [meta_rel]
    files = sorted(p for p in (root / "sessions").glob("2026-*.md") if not p.name.startswith("_"))
    for p in files:
        first = p.read_text("utf-8").splitlines()[0]
        m = _TITLE.match(first)
        if m is None:
            raise BlockError(f"{p.name}: first line is not a session title")
        sid = m["id"]
        if sid not in meta:
            raise BlockError(f"{meta_rel} has no row for session {sid}")
        r = meta[sid]
        sources.append(f"sessions/{p.name}")
        rows.append(
            [
                p.name[:10],
                f"[{sid.rsplit('-', 1)[1]}](../sessions/{p.name})",
                m["title"],
                r["produced"],
                r["decided_by"],
            ]
        )
    present = {sid for sid in (_session_id(p) for p in files)}
    unused = set(meta) - present
    if unused:
        raise BlockError(f"{meta_rel} has rows without a session file: {sorted(unused)}")
    return sources, md_table(
        [
            "date",
            "session",
            "task (from the session file title)",
            "what was produced",
            "decisions: who",
        ],
        rows,
    )


def gen_git_attribution(root: Path, params: dict[str, str]) -> Generated:
    """Commit count, author identities and co-author trailers up to ``commit=<hash>``."""
    commit = params["commit"]
    log = _git(root, "log", "--format=%x1e%an%x1f%B", commit)
    commits = [c for c in log.split("\x1e") if c.strip()]
    authors: dict[str, int] = {}
    trailers: dict[str, int] = {}
    for c in commits:
        author, _, message = c.partition("\x1f")
        authors[author.strip()] = authors.get(author.strip(), 0) + 1
        for line in message.splitlines():
            if line.lower().startswith("co-authored-by:"):
                name = line.split(":", 1)[1].split("<")[0].strip()
                trailers[name] = trailers.get(name, 0) + 1
    rows = [
        ["commits up to the commit named", str(len(commits))],
        ["distinct git author identities", str(len(authors))],
        *[
            [f"commits carrying a Co-Authored-By trailer naming {n}", str(c)]
            for n, c in trailers.items()
        ],
    ]
    return [f"git log {commit}"], md_table(["history up to `" + commit + "`", "count"], rows)


def gen_paper_arithmetic(root: Path, params: dict[str, str]) -> Generated:
    """The full output of the read-only evidence script docs/evidence/paper_arithmetic.py."""
    proc = subprocess.run(
        ["python3", "docs/evidence/paper_arithmetic.py"],
        cwd=root,
        capture_output=True,
        text=True,
        check=True,
    )
    return ["docs/evidence/paper_arithmetic.py"], "```text\n" + proc.stdout.rstrip("\n") + "\n```\n"


# ------------------------------------------------------------------------------ (h) M9 cross-day
M9_ARM_ORDER = ("A0", "A1", "R1", "R2", "R3", "D1")


def gen_m9_hypotheses(root: Path, params: dict[str, str]) -> Generated:
    """The DEV-38 hypothesis table (H-port, H-weight, H-threshold, H-or)."""
    rel = "results/analysis/m9_hypotheses.csv"
    rows = []
    for r in _read_csv(root, rel):
        mean = _fnum(r["mean_paired_difference"])
        rows.append(
            [
                r["hypothesis"],
                f"{r['comparison']}, {r['metric']}",
                "n/a" if mean is None else _signed(mean),
                f"{r['positive_units']} of {r['n_units']}",
                r["role"],
                r["verdict"],
            ]
        )
    head = [
        "hypothesis",
        "comparison, metric",
        "mean paired difference",
        "positive units",
        "role",
        "outcome",
    ]
    return [rel], md_table(head, rows)


def gen_m9_gap(root: Path, params: dict[str, str]) -> Generated:
    """A1 on X0 / X1 / X2 (H-gap, descriptive)."""
    rel = "results/analysis/m9_gap.csv"
    by: dict[str, dict[str, dict[str, str]]] = {}
    for r in _read_csv(root, rel):
        by.setdefault(r["metric"], {})[r["split"]] = r
    rows = []
    for metric, splits in by.items():
        cells = [splits[s]["mean_over_seeds"] for s in ("X0", "X1", "X2")]
        rows.append([metric, *[f"{float(c):.4f}" if c else "n/a" for c in cells]])
    return [rel], md_table(["A1 metric (mean of 3 seeds)", "X0", "X1", "X2"], rows)


def gen_m9_threshold(root: Path, params: dict[str, str]) -> Generated:
    """Realised test FPR and TPR of R2 and R3 in every unit."""
    rel = "results/analysis/m9_threshold_transfer.csv"
    rows = [
        [
            r["arm"],
            r["split"],
            r["seed"],
            f"{float(r['threshold']):.4g}",
            f"{100 * float(r['validation_fpr']):.2f}%",
            f"{100 * float(r['test_fpr']):.2f}%",
            f"{float(r['test_recall']):.4f}",
        ]
        for r in _read_csv(root, rel)
    ]
    head = ["arm", "split", "seed", "threshold", "validation FPR", "test FPR", "test recall"]
    return [rel], md_table(head, rows)


def gen_m9_families(root: Path, params: dict[str, str]) -> Generated:
    """A1 per-family recall on X1 and X2 (mean of seeds) with the test row counts."""
    rel = "results/analysis/m9_family_recall.csv"
    acc: dict[tuple[str, str], list[float]] = {}
    n: dict[tuple[str, str], int] = {}
    for r in _read_csv(root, rel):
        if r["arm"] == "A1" and r["split"] in ("X1", "X2"):
            acc.setdefault((r["family"], r["split"]), []).append(float(r["recall"]))
            n[(r["family"], r["split"])] = int(r["n_test"])
    fams = sorted({f for f, _ in acc})
    rows = []
    for f in fams:
        cells = []
        for s in ("X1", "X2"):
            v = acc.get((f, s))
            cells.append("-" if v is None else f"{sum(v) / len(v):.4f} (n={n[(f, s)]})")
        rows.append([f, *cells])
    return [rel], md_table(["family (unseen in both)", "X1 recall", "X2 recall"], rows)


GENERATORS: dict[str, Callable[[Path, dict[str, str]], Generated]] = {
    "cmp": gen_cmp,
    "m9_hypotheses": gen_m9_hypotheses,
    "m9_gap": gen_m9_gap,
    "m9_threshold": gen_m9_threshold,
    "m9_families": gen_m9_families,
    "prevalence": gen_prevalence,
    "incomplete": gen_incomplete,
    "decomposition": gen_decomposition,
    "ablation": gen_ablation,
    "port_only": gen_port_only,
    "ports": gen_ports,
    "shap_agreement": gen_shap_agreement,
    "shap_top5": gen_shap_top5,
    "hybrid": gen_hybrid,
    "table11": gen_table11,
    "prev_sanity": gen_prev_sanity,
    "eq4": gen_eq4,
    "dl": gen_dl,
    "auc": gen_auc,
    "f4": gen_f4,
    "sampling": gen_sampling,
    "gates": gen_gates,
    "compute": gen_compute,
    "figures": gen_figures,
    "environment": gen_environment,
    "repo_sizes": gen_repo_sizes,
    "sessions": gen_sessions,
    "git_attribution": gen_git_attribution,
    "paper_arithmetic": gen_paper_arithmetic,
}


# -------------------------------------------------------------------------- block machinery
@dataclass(frozen=True)
class Block:
    """One region found in a document."""

    name: str
    params: dict[str, str]
    body: str
    start: int
    end: int


def parse_params(text: str) -> dict[str, str]:
    """``key=value key2=value2`` after the block name."""
    return dict(re.findall(r"(\w+)=(\S+)", text))


def find_blocks(text: str) -> list[Block]:
    """Every generated region of ``text`` in order."""
    return [
        Block(m["name"], parse_params(m["params"]), m["body"], m.start(), m.end())
        for m in BLOCK_RE.finditer(text)
    ]


def render_block(root: Path, name: str, params: dict[str, str]) -> str:
    """The body a region must hold (starts with its source line, ends with a newline)."""
    if name not in GENERATORS:
        raise BlockError(f"unknown generated block {name!r}")
    try:
        sources, body = GENERATORS[name](root, params)
    except KeyError as exc:
        raise BlockError(f"block {name!r} {params}: missing parameter or key {exc}") from exc
    except FileNotFoundError as exc:
        raise BlockError(f"block {name!r}: source missing: {exc.filename}") from exc
    shown = ", ".join(f"`{s}`" for s in sources[:6]) + (
        f" and {len(sources) - 6} more" if len(sources) > 6 else ""
    )
    note = f"Generated by `scripts/build_docs.py` from {shown}. Do not edit by hand."
    return f"<sub>{note}</sub>\n\n{body}"


def replace_blocks(text: str, root: Path) -> str:
    """``text`` with every generated region re-rendered."""
    out: list[str] = []
    last = 0
    for b in find_blocks(text):
        marker = text[b.start : text.index("\n", b.start) + 1]
        out.append(text[last : b.start])
        out.append(marker + render_block(root, b.name, b.params) + f"<!-- /GEN:{b.name} -->")
        last = b.end
    out.append(text[last:])
    return "".join(out)


def stale_blocks(text: str, root: Path) -> list[str]:
    """Names (with parameters) of the regions whose body differs from a fresh render."""
    stale: list[str] = []
    for b in find_blocks(text):
        if b.body != render_block(root, b.name, b.params):
            stale.append(f"{b.name} {b.params}" if b.params else b.name)
    return stale
