"""SHAP figures from the committed ``shap_*`` logs (docs/DEVIATIONS.md DEV-36).

Our own layouts, the M7a palette and writer (PNG + SVG + JSON sidecar). Two figures per unit:
(i) mean |SHAP| bars, top 15, and (ii) a binned swarm summary, top 15. Per-row SHAP values are not
committed (CLAUDE.md §2), so the swarm is drawn from the per-feature histograms in the log: one dot
per non-empty SHAP bin, dot area = rows in the bin, colour = mean within-feature percentile of the
feature value over those rows. Every caption states dataset, mode, seed / fold, model, output space
and n explained. The paper's Figs 25-26 show CSE-CIC-IDS2018 and CIC-IDS2017; those datasets carry
the numbers 25 and 26, NSL-KDD and UNSW-NB15 are extensions (``25x``, ``26x``; DEV-04).
"""

from __future__ import annotations

from collections.abc import Mapping, Sequence
from pathlib import Path
from typing import Any

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
from matplotlib.cm import ScalarMappable  # noqa: E402
from matplotlib.colors import LinearSegmentedColormap, Normalize  # noqa: E402
from matplotlib.figure import Figure  # noqa: E402

from apt_ids.bench.figures import (  # noqa: E402
    BLUE,
    INK,
    MUTED,
    ORANGE,
    FigureRecord,
    _style,
    save_figure,
)
from apt_ids.bench.shap_tables import MODE_NAMES, load_shap_logs, ordered_units  # noqa: E402
from apt_ids.bench.tables import DATASETS, LoadedLog  # noqa: E402

FIG_NUMBER = {"cse_cic_ids2018": "25", "cic_ids2017": "26", "nsl_kdd": "25x", "unsw_nb15": "26x"}
MODEL_COLOR = {"random_forest": BLUE, "xgboost": ORANGE}
MODEL_TITLE = {"random_forest": "random forest", "xgboost": "XGBoost"}
SPACE_AXIS = {
    "probability": "mean |SHAP| (probability units)",
    "log_odds": "mean |SHAP| (log-odds units)",
}
TOP = 15
VALUE_RAMP = LinearSegmentedColormap.from_list("value_pct", ["#dbe9f9", "#2a78d6", "#0b2a52"])


def figure_name(dataset: str, kind: str, mode: str, model: str) -> str:
    return f"fig{FIG_NUMBER[dataset]}_shap_{kind}_{dataset}_{mode}_{model}"


def _heading(dataset: str, mode: str, model: str, lg: LoadedLog, m: Mapping[str, Any]) -> str:
    number = FIG_NUMBER[dataset]
    tag = (
        f"Fig. {number} equivalent"
        if not number.endswith("x")
        else f"Extension (DEV-04; the paper has no SHAP figure for {DATASETS[dataset][2]})"
    )
    fold = lg.data["fold"]
    where = f"seed {lg.data['seed']}" + ("" if fold is None else f", fold {fold}")
    return (
        f"{tag} · {DATASETS[dataset][2]} · {MODE_NAMES[mode]} · {MODEL_TITLE[model]}\n"
        f"SHAP output space: {m['output_space_label']} · n explained = {m['n_explained']} "
        f"test rows ({where})"
    )


def _record(
    dataset: str, mode: str, model: str, lg: LoadedLog, m: Mapping[str, Any], kind: str
) -> FigureRecord:
    gate = "gate PASS" if lg.data["gate"]["passed"] else "gate MISMATCH (see the log)"
    return FigureRecord(
        name=figure_name(dataset, kind, mode, model),
        paper_figure=f"Fig {FIG_NUMBER[dataset]}",
        title=_heading(dataset, mode, model, lg, m),
        modes=MODE_NAMES[mode],
        seeds=f"{gate} · descriptive",
        sources=[lg],
    )


def bar_figure(
    dataset: str, mode: str, model: str, lg: LoadedLog, m: Mapping[str, Any]
) -> tuple[Figure, FigureRecord]:
    """Horizontal bars of the ``TOP`` largest mean |SHAP|; a port column is hatched and named."""
    _style()
    names = m["ranking"][:TOP]
    vals = [m["mean_abs_shap"][n] for n in names]
    port = m["port"]["column"]
    fig, ax = plt.subplots(figsize=(7.0, 4.6))
    fig.subplots_adjust(left=0.30, right=0.97, top=0.86, bottom=0.12)
    ys = list(range(len(names)))[::-1]
    for y, n, v in zip(ys, names, vals, strict=True):
        is_port = n == port
        ax.barh(
            y,
            v,
            color=MODEL_COLOR[model],
            hatch="///" if is_port else "",
            edgecolor=INK if is_port else "white",
            linewidth=0.6 if is_port else 0,
            height=0.7,
        )
    ax.set_yticks(ys, labels=[f"{n} (port)" if n == port else n for n in names])
    ax.set_xlabel(SPACE_AXIS[m["output_space"]])
    ax.grid(axis="y", visible=False)
    for y, v in zip(ys, vals, strict=True):
        ax.text(v, y, f" {v:.4f}", va="center", fontsize=6.5, color=MUTED)
    ax.set_xlim(0, max(vals) * 1.18)
    rec = _record(dataset, mode, model, lg, m, "bar")
    rec.data = {
        "top": [{"feature": n, "mean_abs_shap": v} for n, v in zip(names, vals, strict=True)],
        "output_space": m["output_space"],
        "n_explained": m["n_explained"],
        "port": m["port"],
    }
    return fig, rec


def swarm_figure(
    dataset: str, mode: str, model: str, lg: LoadedLog, m: Mapping[str, Any]
) -> tuple[Figure, FigureRecord]:
    """Binned swarm summary of the ``TOP`` features (see the module doc for what a dot means)."""
    _style()
    names = m["ranking"][:TOP]
    fig, ax = plt.subplots(figsize=(7.0, 4.9))
    fig.subplots_adjust(left=0.30, right=0.88, top=0.86, bottom=0.14)
    biggest = max(max(m["swarm"][n]["counts"]) for n in names)
    drawn: dict[str, Any] = {}
    for row, n in enumerate(names):
        y = len(names) - 1 - row
        b = m["swarm"][n]
        edges = b["edges"]
        xs: list[float] = []
        sizes: list[float] = []
        colors: list[float] = []
        for i, (c, p) in enumerate(zip(b["counts"], b["mean_pct"], strict=True)):
            if c:
                xs.append((edges[i] + edges[i + 1]) / 2)
                sizes.append(5 + 70 * (c / biggest) ** 0.5)
                colors.append(p)
        ax.scatter(
            xs, [y] * len(xs), s=sizes, c=colors, cmap=VALUE_RAMP, vmin=0, vmax=1,
            edgecolors="none", alpha=0.95,
        )  # fmt: skip
        drawn[n] = {"x": xs, "rows": [c for c in b["counts"] if c], "mean_pct": colors}
    ax.axvline(0, color=MUTED, linewidth=0.8)
    ax.set_yticks(range(len(names)), labels=names[::-1])
    ax.set_xlabel("SHAP value of the attack class, " + m["output_space_label"].split(" of ")[0])
    ax.grid(axis="x", visible=False)
    cb = fig.colorbar(ScalarMappable(Normalize(0, 1), VALUE_RAMP), ax=ax, pad=0.02, fraction=0.04)
    cb.set_label("mean feature-value percentile in the bin (low to high)", fontsize=6.5)
    cb.outline.set_visible(False)
    fig.text(
        0.30, 0.055, "dot = one SHAP bin; area = rows in the bin; binned from the log, not per-row",
        fontsize=6.5, color=MUTED,
    )  # fmt: skip
    rec = _record(dataset, mode, model, lg, m, "swarm")
    rec.data = {"bins": drawn, "output_space": m["output_space"], "n_explained": m["n_explained"]}
    return fig, rec


def build_shap_figures(
    logs_dir: Path, out_dir: Path, only: Sequence[str] | None = None
) -> list[Path]:
    """Write the bar and swarm figure of every unit found in ``logs_dir``."""
    written: list[Path] = []
    for dataset, mode, model, lg, m in ordered_units(load_shap_logs(logs_dir)):
        for build in (bar_figure, swarm_figure):
            fig, rec = build(dataset, mode, model, lg, m)
            if only is not None and rec.name not in only:
                plt.close(fig)
                continue
            written += save_figure(fig, rec, out_dir)
    return written


__all__ = ["FIG_NUMBER", "build_shap_figures", "figure_name"]
