"""M6b tables, CSVs and ``RESULTS.md`` lines from the unit logs (docs/DEVIATIONS.md DEV-33).

Pure formatting over ``bench/analysis.py``: no metric is recomputed here and nothing is read from
raw predictions. Means and standard deviations are the ones ``analysis`` summarized (units =
fold seed x fold, sample std). ``balanced_accuracy`` is always spelled out; ``paper_auc`` never
appears.
"""

from __future__ import annotations

from collections.abc import Sequence
from typing import Any

from apt_ids.bench import analysis
from apt_ids.bench.ablation import REPORTED_METRICS
from apt_ids.bench.analysis import (
    ABLATION_CELLS,
    DECOMP_METRICS,
    QUANTITIES,
    DiffSummary,
    Index,
    LevelRow,
)
from apt_ids.bench.report import fmt
from apt_ids.eval.metrics import MetricSummary

SHORT = {
    "f1": "f1",
    "precision": "prec",
    "recall": "rec",
    "specificity": "tnr",
    "balanced_accuracy": "bacc",
    "roc_auc": "roc_auc",
    "pr_auc": "pr_auc",
}
CELL_TITLE = {
    ("L", "all"): "L*(V_all)",
    ("L", "real"): "L*(V_real)",
    ("L", "real_P"): "L*(V_real,P)",
    ("H1", "natural"): "H1",
    ("H1", "P"): "H1(P)",
    ("H0", "natural"): "H0",
    ("H0", "P"): "H0(P)",
}
TABLE_CELLS = (("L", "all"), ("L", "real"), ("H1", "natural"), ("H0", "natural"), ("H0", "P"))
DL_NOTE = "F2: our own DL measurement, not the paper's identical rows"


def signed(s: MetricSummary, digits: int = 4) -> str:
    """``+0.0123±0.0040`` (``n/a`` when undefined)."""
    if s.mean is None:
        return "n/a"
    std = "n/a" if s.std is None else f"{s.std:.{digits}f}"
    return f"{s.mean:+.{digits}f}±{std}"


def diff_cell(d: DiffSummary | None) -> str:
    """``+0.0123±0.0040 (13/15)``: mean, std and units strictly above zero out of defined."""
    if d is None or d.summary.mean is None:
        return "n/a"
    return f"{signed(d.summary)} ({d.n_positive}/{d.n})"


def _level_map(rows: Sequence[LevelRow]) -> dict[tuple[str, str, str, str], MetricSummary]:
    return {(r.model, r.arm, r.view, r.metric): r.summary for r in rows}


def _diff_map(rows: Sequence[DiffSummary]) -> dict[tuple[str, str, str], DiffSummary]:
    return {(r.model, r.quantity, r.metric): r for r in rows}


def findings_table(index: Index, dataset: str) -> str:
    """One table per dataset: levels of F1 and roc_auc, then D_synth/D_leak/D_bal/D_prev of both."""
    lv = _level_map(analysis.levels(index, dataset))
    dm = _diff_map(analysis.decomposition(index, dataset))
    heads = ["model"]
    for metric in ("f1", "roc_auc"):
        heads += [f"{SHORT[metric]} {CELL_TITLE[c]}" for c in TABLE_CELLS]
    for metric in ("f1", "roc_auc"):
        heads += [f"{q} {SHORT[metric]}" for q in QUANTITIES]
    out = ["| " + " | ".join(heads) + " |", "|" + "---|" * len(heads)]
    for model in analysis.models_in(index, dataset):
        cells = [model]
        for metric in ("f1", "roc_auc"):
            for arm, view in TABLE_CELLS:
                cells.append(fmt(lv[(model, arm, view, metric)]))
        for metric in ("f1", "roc_auc"):
            for q in QUANTITIES:
                cells.append(diff_cell(dm.get((model, q, metric))))
        out.append("| " + " | ".join(cells) + " |")
    return "\n".join(out)


def compact_table(index: Index, dataset: str) -> str:
    """The REPORT table: the four differences of F1 and roc_auc, mean (units above zero / units)."""
    dm = _diff_map(analysis.decomposition(index, dataset))
    heads = ["model"] + [f"{q} {SHORT[m]}" for m in ("f1", "roc_auc") for q in QUANTITIES]
    out = ["| " + " | ".join(heads) + " |", "|" + "---|" * len(heads)]
    for model in analysis.models_in(index, dataset):
        cells = [model]
        for metric in ("f1", "roc_auc"):
            for q in QUANTITIES:
                d = dm.get((model, q, metric))
                cells.append(
                    "n/a"
                    if d is None or d.summary.mean is None
                    else f"{d.summary.mean:+.4f} ({d.n_positive}/{d.n})"
                )
        out.append("| " + " | ".join(cells) + " |")
    return "\n".join(out)


def ablation_table(index: Index, dataset: str, metrics: Sequence[str] = ("f1", "roc_auc")) -> str:
    """With-minus-without differences per model, arm/view cell and metric (means; units above 0)."""
    dm = _diff_map(analysis.ablation_diffs(index, dataset))
    heads = ["model"] + [f"{a}/{v} {SHORT[m]}" for a, v in ABLATION_CELLS for m in metrics]
    out = ["| " + " | ".join(heads) + " |", "|" + "---|" * len(heads)]
    for model in analysis.models_in(index, dataset, "ablation"):
        cells = [model]
        for arm, view in ABLATION_CELLS:
            for metric in metrics:
                cells.append(diff_cell(dm.get((model, f"with-without {arm}/{view}", metric))))
        out.append("| " + " | ".join(cells) + " |")
    return "\n".join(out)


def ablation_headline(index: Index, dataset: str) -> list[str]:
    """Mean over models of the with-minus-without F1 and roc_auc difference, per arm/view cell."""
    rows = analysis.ablation_diffs(index, dataset)
    out: list[str] = []
    for arm, view in ABLATION_CELLS:
        parts = []
        for metric in ("f1", "roc_auc"):
            means = [
                r.summary.mean
                for r in rows
                if r.quantity == f"with-without {arm}/{view}"
                and r.metric == metric
                and r.summary.mean is not None
            ]
            parts.append(
                f"{SHORT[metric]} {sum(means) / len(means):+.4f}"
                if means
                else f"{SHORT[metric]} n/a"
            )
        out.append(f"{arm}/{view}: mean over {len(means)} models, " + ", ".join(parts))
    return out


def single_feature_table(index: Index, dataset: str) -> str:
    """The port-alone check: decision_tree and xgboost under H0, every metric, natural and P."""
    heads = ["model", "view", *[SHORT[m] for m in REPORTED_METRICS]]
    out = ["| " + " | ".join(heads) + " |", "|" + "---|" * len(heads)]
    for sel, cells in sorted(index.items()):
        if sel.dataset != dataset or sel.arm != "H0_port_only":
            continue
        row = [sel.model, sel.view]
        for metric in REPORTED_METRICS:
            row.append(fmt(analysis.summarize_values_of(cells, metric)))
        out.append("| " + " | ".join(row) + " |")
    return "\n".join(out)


def sanity_table(index: Index, datasets: Sequence[str]) -> str:
    heads = ["dataset", "pair", "metric", "max abs diff", "where", "n"]
    out = ["| " + " | ".join(heads) + " |", "|" + "---|" * len(heads)]
    for ds in datasets:
        for r in analysis.prevalence_sanity(index, ds):
            m = "n/a" if r.max_abs_diff is None else f"{r.max_abs_diff:.4f}"
            out.append(f"| {ds} | {r.pair} | {r.metric} | {m} | {r.where} | {r.n_pairs} |")
    return "\n".join(out)


def hybrid_table(rows: Sequence[analysis.HybridRow]) -> str:
    heads = [
        "dataset",
        "paper F1",
        "combo F1",
        "combo gap",
        "proba_avg F1",
        "proba_avg gap",
        "closer",
        "paper rec>prec",
        "combo rec>prec",
        "proba_avg rec>prec",
    ]
    out = ["| " + " | ".join(heads) + " |", "|" + "---|" * len(heads)]

    def f(v: float | None) -> str:
        return "n/a" if v is None else f"{v:.4f}"

    for r in rows:
        flags = analysis.hybrid_recall_above_precision(r)
        yn = {True: "yes", False: "no", None: "n/a"}
        out.append(
            f"| {r.dataset} | {f(r.paper_f1)} | {f(r.combo_f1)} | {f(r.combo_gap)} "
            f"| {f(r.proba_f1)} | {f(r.proba_gap)} | {r.closer or 'tie'} | {yn[flags['paper']]} "
            f"| {yn[flags['hybrid_combo']]} | {yn[flags['hybrid_proba_avg']]} |"
        )
    return "\n".join(out)


# ------------------------------------------------------------------------------- RESULTS.md
def _ids(logs: Sequence[dict[str, Any]], dataset: str, variant: str) -> str:
    return "+".join(
        log["run_id"] for log in logs if log["dataset"] == dataset and log["variant"] == variant
    )


def results_lines(
    logs: Sequence[dict[str, Any]], index: Index, dataset: str, date: str
) -> list[str]:
    """``measured`` lines of one dataset: one per (variant, arm, model), then one per model's
    decomposition and, for the ablation, its with-minus-without differences."""
    lines: list[str] = []
    comp = f"detection/{dataset}"
    for variant in ("main", "ablation"):
        models = analysis.models_in(index, dataset, variant)
        ids = _ids(logs, dataset, variant)
        arms = sorted({s.arm for s in index if s.dataset == dataset and s.variant == variant})
        for arm in arms:
            for model in models:
                parts = []
                n_units = 0
                for view in sorted(
                    {
                        s.view
                        for s in index
                        if s.dataset == dataset and s.variant == variant and s.arm == arm
                    }
                ):
                    cells = index.get(analysis.Selector(dataset, variant, model, arm, view))
                    if not cells:
                        continue
                    n_units = len(cells)
                    body = " ".join(
                        f"{SHORT[m]}={fmt(analysis.summarize_values_of(cells, m))}"
                        for m in REPORTED_METRICS
                    )
                    parts.append(f"{view}[{body}]")
                if not parts:
                    continue
                cfg = f"M6b {variant} {arm} {model} (units n={n_units})"
                note = "DEV-33; Dst Port removed" if variant == "ablation" else "DEV-33"
                if model == "hybrid_combo":
                    note += "; roc/pr from combo predict_proba (F1/DEV-28)"
                if model == "mlp":
                    note += f"; {DL_NOTE}"
                lines.append(
                    f"{date} | {comp} | {cfg} | {' '.join(parts)} | measured | {ids} | {note}"
                )
    ids = _ids(logs, dataset, "main")
    dm = _diff_map(analysis.decomposition(index, dataset))
    for model in analysis.models_in(index, dataset):
        parts = []
        n = 0
        for q in QUANTITIES:
            body = " ".join(
                f"{SHORT[m]}={signed(dm[(model, q, m)].summary)}"
                f"({dm[(model, q, m)].n_positive}/{dm[(model, q, m)].n})"
                for m in DECOMP_METRICS
                if (model, q, m) in dm
            )
            n = max([n, *(dm[(model, q, m)].n for m in DECOMP_METRICS if (model, q, m) in dm)])
            parts.append(f"{q}[{body}]")
        lines.append(
            f"{date} | {comp} | M6b decomposition {model} (units n={n}) | {' '.join(parts)} "
            f"| measured | {ids} | DEV-33; (units above zero/units)"
        )
    return lines


def misc_lines(
    date: str,
    index: Index,
    datasets: Sequence[str],
    logs: Sequence[dict[str, Any]],
    crosscheck: Sequence[analysis.CrossRow],
    hybrids: Sequence[analysis.HybridRow],
    m5_ids: dict[str, str],
) -> list[str]:
    """``measured`` lines: prevalence sanity, H0/H1 cross-check, wall times, hybrid comparison."""
    lines: list[str] = []
    for ds in datasets:
        ids = _ids(logs, ds, "main")
        for r in analysis.prevalence_sanity(index, ds):
            if r.max_abs_diff is None:
                continue
            lines.append(
                f"{date} | detection/{ds} | M6b prevalence sanity {r.pair} {SHORT[r.metric]} "
                f"| max_abs_diff={r.max_abs_diff:.4f} n={r.n_pairs} | measured | {ids} "
                f"| DEV-33 item 6; at {r.where}"
            )
        wall = sum(log["seconds_total"] for log in logs if log["dataset"] == ds)
        lines.append(
            f"{date} | detection/{ds} | M6b wall time (sum over units) | seconds={wall:.0f} "
            f"| measured | {_ids(logs, ds, 'main')}"
            f"{'+' + _ids(logs, ds, 'ablation') if _ids(logs, ds, 'ablation') else ''} "
            f"| platform per log"
        )
    for c in crosscheck:
        lines.append(
            f"{date} | detection/{c.dataset} | M6b cross-check {c.pair} {c.model} "
            f"| max_abs_diff={c.max_abs_diff:.6f} metric={SHORT.get(c.metric, c.metric)} "
            f"fold={c.fold} n={c.n_diffs} | measured | {_ids(logs, c.dataset, 'main')} "
            f"| DEV-33 item 10; counts_mismatch={c.count_mismatch}"
        )
    for h in hybrids:
        flags = analysis.hybrid_recall_above_precision(h)
        lines.append(
            f"{date} | detection/{h.dataset} | M6b hybrid comparison paper_mode "
            f"| paper_f1={h.paper_f1:.4f} combo_gap={_f(h.combo_gap)} proba_gap={_f(h.proba_gap)} "
            f"closer={h.closer or 'tie'} rec_above_prec(paper/combo/proba)="
            f"{flags['paper']}/{flags['hybrid_combo']}/{flags['hybrid_proba_avg']} "
            f"| measured | {m5_ids.get(h.dataset, '')} | DEV-33 item 9; existing M5 logs only"
        )
    return lines


def _f(v: float | None) -> str:
    return "n/a" if v is None else f"{v:.4f}"


def ablation_lines(
    logs: Sequence[dict[str, Any]], index: Index, dataset: str, date: str
) -> list[str]:
    """``measured`` lines of the with-minus-without differences: one per model, one headline.

    Each cell is ``arm/view[f1 bacc roc_auc pr_auc]`` as ``mean±std(units above 0/units)``; the
    headline line is the mean over the models of the per-model mean difference (F1 and roc_auc).
    """
    rows = analysis.ablation_diffs(index, dataset)
    if not rows:
        return []
    ids = _ids(logs, dataset, "main") + "+" + _ids(logs, dataset, "ablation")
    dm = _diff_map(rows)
    lines: list[str] = []
    for model in analysis.models_in(index, dataset, "ablation"):
        parts = []
        n = 0
        for arm, view in ABLATION_CELLS:
            body = []
            for m in DECOMP_METRICS:
                d = dm.get((model, f"with-without {arm}/{view}", m))
                if d is None:
                    continue
                n = max(n, d.n)
                body.append(f"{SHORT[m]}={signed(d.summary)}({d.n_positive}/{d.n})")
            parts.append(f"{arm}/{view}[{' '.join(body)}]")
        lines.append(
            f"{date} | detection/{dataset} | M6b port ablation with-minus-without {model} "
            f"(units n={n}) | {' '.join(parts)} | measured | {ids} "
            f"| DEV-33 item 8; (units above zero/units)"
        )
    for line in ablation_headline(index, dataset):
        cell, _, rest = line.partition(": ")
        lines.append(
            f"{date} | detection/{dataset} | M6b port ablation headline {cell} "
            f"| {rest.replace(', ', ' ')} | measured | {ids} | DEV-33 item 8; mean over models of "
            f"with-minus-without"
        )
    return lines
