"""Figures 3-9, 11-14, 16-24 and 27 equivalents from committed logs (docs/DEVIATIONS.md DEV-34).

One function per figure, deterministic (no random element; every sort order is stated), our own
layouts. Every figure is labelled "measured (this reproduction)" with its mode(s) and seeds, and
is written as PNG, SVG and a JSON sidecar that lists the run logs (id + SHA-256) and the values
it drew. Numbers are read from the logs (class (a): ``run_*``; class (b): ``curves_*``), paper
numbers from ``RESULTS.md`` through ``bench/tables.py``; nothing is recomputed from raw data.
SHAP figures (25, 26) are class (c) and are not built here.
"""

from __future__ import annotations

import json
from collections.abc import Callable, Mapping, Sequence
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
from matplotlib.artist import Artist  # noqa: E402
from matplotlib.axes import Axes  # noqa: E402
from matplotlib.figure import Figure  # noqa: E402
from matplotlib.lines import Line2D  # noqa: E402
from matplotlib.patches import Rectangle  # noqa: E402

from apt_ids.bench.tables import (  # noqa: E402
    DATASETS,
    MODEL_ROWS,
    LoadedLog,
    PaperRow,
    load_log_files,
    measured_cell,
    paper_cell,
    parse_paper_rows,
    sha256_bytes,
)

LABEL = "measured (this reproduction)"
# Validated reference palette, slots 1-3 (all-pairs CVD dE >= 9.2, normal dE >= 24); the aqua slot
# is below 3:1 on white, so mode is also encoded by marker, line style and hatch (DEV-34 item 5).
BLUE, ORANGE, AQUA = "#2a78d6", "#eb6834", "#1baf7a"
INK, MUTED, GRID = "#0b0b0b", "#52514e", "#d9d8d2"
MODES: dict[str, dict[str, Any]] = {
    "paper_mode": {"color": BLUE, "marker": "o", "ls": "-", "hatch": "", "name": "paper_mode"},
    "honest_U": {
        "color": ORANGE,
        "marker": "s",
        "ls": "--",
        "hatch": "///",
        "name": "honest_mode arm U",
    },
    "honest_B": {
        "color": AQUA,
        "marker": "^",
        "ls": ":",
        "hatch": "xxx",
        "name": "honest_mode arm B",
    },
}
SINGLE, DOUBLE = 3.4, 7.0
DPI = 150
FIG_ROWS = {r[0]: r[2] for r in MODEL_ROWS}
FIG_ROWS["hybrid_proba_avg"] = "Hybrid, soft vote"


def _style() -> None:
    plt.rcParams.update(
        {
            "font.size": 7.5,
            "axes.titlesize": 8,
            "axes.labelsize": 7.5,
            "xtick.labelsize": 7,
            "ytick.labelsize": 7,
            "legend.fontsize": 7,
            "axes.edgecolor": MUTED,
            "axes.labelcolor": INK,
            "text.color": INK,
            "xtick.color": MUTED,
            "ytick.color": MUTED,
            "axes.grid": True,
            "grid.color": GRID,
            "grid.linewidth": 0.5,
            "axes.axisbelow": True,
            "axes.spines.top": False,
            "axes.spines.right": False,
            "svg.fonttype": "none",
            "svg.hashsalt": "apt-ids-m7a",
            "figure.facecolor": "white",
            "axes.facecolor": "white",
        }
    )


@dataclass
class FigureRecord:
    """What a figure drew: its name, paper figure number, caption data, sources and values."""

    name: str
    paper_figure: str
    title: str
    modes: str
    seeds: str
    sources: list[LoadedLog] = field(default_factory=list)
    data: dict[str, Any] = field(default_factory=dict)

    def sidecar(self) -> dict[str, Any]:
        return {
            "name": self.name,
            "paper_figure": self.paper_figure,
            "title": self.title,
            "label": LABEL,
            "modes": self.modes,
            "seeds": self.seeds,
            "sources": [{"run_id": s.run_id, "sha256": s.sha256} for s in self.sources],
            "data": self.data,
        }


def _caption(fig: Figure, rec: FigureRecord) -> None:
    fig.suptitle(rec.title, fontsize=8.5, x=0.01, ha="left", y=0.995)
    fig.text(
        0.01, 0.005, f"{LABEL} · {rec.modes} · {rec.seeds}", fontsize=6.5, color=MUTED, va="bottom"
    )


def save_figure(fig: Figure, rec: FigureRecord, out_dir: Path) -> list[Path]:
    """Write ``<name>.png``, ``.svg`` and ``.json``; return the paths."""
    out_dir.mkdir(parents=True, exist_ok=True)
    _caption(fig, rec)
    png, svg, js = (out_dir / f"{rec.name}.{ext}" for ext in ("png", "svg", "json"))
    fig.savefig(png, dpi=DPI, metadata={"Software": None}, pil_kwargs={"optimize": True})
    fig.savefig(svg, metadata={"Date": None, "Creator": None})
    js.write_text(
        json.dumps(rec.sidecar(), indent=1, sort_keys=True, allow_nan=False) + "\n", "utf-8"
    )
    plt.close(fig)
    return [png, svg, js]


# ------------------------------------------------------------------------------------- store
class LogStore:
    """The committed logs of a ``results/logs`` directory, looked up by dataset, mode and seed."""

    def __init__(self, logs_dir: Path) -> None:
        self.dir = logs_dir
        self._runs: dict[str, list[LoadedLog]] = {}
        self._curves: dict[str, list[LoadedLog]] = {}

    def runs(self, dataset: str) -> list[LoadedLog]:
        if dataset not in self._runs:
            self._runs[dataset] = load_log_files(self.dir, dataset)
        return self._runs[dataset]

    def run(self, dataset: str, mode: str, arm: str, seed: int) -> LoadedLog:
        for lg in self.runs(dataset):
            d = lg.data
            if (d["mode"], d["arm"], d["seed"]) == (mode, arm, seed):
                return lg
        raise KeyError(f"no run log for {dataset} {mode}/{arm} seed {seed} in {self.dir}")

    def paper(self, dataset: str, seed: int = 0) -> LoadedLog:
        return self.run(dataset, "paper", "paper", seed)

    def honest(self, dataset: str, arm: str = "U") -> LoadedLog:
        return self.run(dataset, "honest", arm, 0)

    def curves(self, dataset: str, mode: str) -> LoadedLog:
        """The curve log of ``paper`` (seed 0) or ``honest`` (arm U, fold 0) for ``dataset``."""
        if dataset not in self._curves:
            out: list[LoadedLog] = []
            for p in sorted(self.dir.glob(f"curves_{dataset}_*.json")):
                raw = p.read_bytes()
                out.append(LoadedLog(json.loads(raw), sha256_bytes(raw)))
            self._curves[dataset] = out
        for lg in self._curves[dataset]:
            if lg.data["mode"] == mode and lg.data["seed"] == 0:
                return lg
        raise KeyError(f"no curve log for {dataset} {mode} in {self.dir}")


def _stage(log: LoadedLog, name: str) -> dict[str, Any]:
    for s in log.data["stages"]:
        if s["stage"] == name:
            out: dict[str, Any] = s
            return out
    raise KeyError(name)


def _model(log: LoadedLog, model: str, fold: int | None = None) -> dict[str, Any]:
    for f in log.data["folds"]:
        if fold is None or f["fold"] == fold:
            for m in f["models"]:
                if m["model"] == model:
                    out: dict[str, Any] = m
                    return out
    raise KeyError(f"{model} (fold {fold}) not in {log.run_id}")


def _title(dataset: str) -> str:
    return DATASETS[dataset][2]


# ------------------------------------------------------------------- (a) counts (Figs 3-7)
def fig_category_counts(store: LogStore, dataset: str, number: int) -> tuple[Figure, FigureRecord]:
    """Figs 3-6: rows per attack category after sampling (S1) and after cleaning (S2)."""
    log = store.paper(dataset)
    s1, s2 = _stage(log, "S1")["category_counts"], _stage(log, "S2")["category_counts"]
    cats = sorted(s1, key=lambda c: (-s1[c], c))  # S1 count descending, name ascending
    rec = FigureRecord(
        f"fig{number:02d}_class_counts_{dataset}",
        f"Fig. {number}",
        f"{_title(dataset)}: rows per category after sampling (S1) and after cleaning (S2)",
        "paper_mode sampling and cleaning (stages S1, S2)",
        "seed 0",
        [log],
        {"S1": {c: s1[c] for c in cats}, "S2": {c: s2.get(c, 0) for c in cats}},
    )
    fig, ax = plt.subplots(figsize=(SINGLE * 1.5, 0.9 + 0.22 * len(cats)))
    ys = list(range(len(cats)))
    h = 0.38
    ax.barh(
        [y - h / 2 for y in ys], [s1[c] for c in cats], h, color=BLUE, label="S1 after sampling"
    )
    ax.barh(
        [y + h / 2 for y in ys],
        [s2.get(c, 0) for c in cats],
        h,
        color=ORANGE,
        hatch="///",
        edgecolor="white",
        label="S2 after cleaning",
    )
    ax.set_xscale("log")
    ax.set_yticks(ys, cats)
    ax.invert_yaxis()
    ax.set_xlabel("rows (log scale)")
    ax.legend(loc="lower right", frameon=False)
    fig.tight_layout(rect=(0, 0.03, 1, 0.95))
    return fig, rec


def fig_balance(store: LogStore) -> tuple[Figure, FigureRecord]:
    """Fig. 7 (extended to all four datasets): class counts before (S2) and after (S3) balancing."""
    logs = [store.paper(d) for d in DATASETS]
    data: dict[str, Any] = {}
    fig, axes = plt.subplots(2, 2, figsize=(DOUBLE, 4.2))
    for ax, dataset, log in zip(axes.ravel(), DATASETS, logs, strict=True):
        s2, s3 = _stage(log, "S2")["label_counts"], _stage(log, "S3")["label_counts"]
        data[dataset] = {"S2": s2, "S3": s3}
        xs = [0, 1]
        w = 0.36
        ax.bar(
            [x - w / 2 for x in xs],
            [s2.get("0", 0), s2.get("1", 0)],
            w,
            color=BLUE,
            label="S2 before",
        )
        ax.bar(
            [x + w / 2 for x in xs],
            [s3.get("0", 0), s3.get("1", 0)],
            w,
            color=ORANGE,
            hatch="///",
            edgecolor="white",
            label="S3 after SMOTETomek",
        )
        ax.set_xticks(xs, ["benign (0)", "attack (1)"])
        ax.set_title(_title(dataset), loc="left")
        ax.set_ylabel("rows")
        ax.ticklabel_format(axis="y", style="plain")
    h, lab = axes[0, 0].get_legend_handles_labels()
    fig.legend(h, lab, frameon=False, loc="lower center", ncol=2, bbox_to_anchor=(0.5, 0.025))
    rec = FigureRecord(
        "fig07_balance_before_after",
        "Fig. 7",
        "Class balance before (S2) and after (S3) SMOTETomek on the full sampled data",
        "paper_mode (balance-before-split, DEV-01)",
        "seed 0",
        logs,
        data,
    )
    fig.tight_layout(rect=(0, 0.09, 1, 0.96))
    return fig, rec


def fig_mi(
    store: LogStore, dataset: str, number: int, extension: bool
) -> tuple[Figure, FigureRecord]:
    """Figs 8, 9 (+ NSL-KDD, UNSW-NB15, DEV-04): top-15 MI scores, mean over the seeds."""
    logs: list[LoadedLog] = []
    seeds: list[int] = []
    for seed in (0, 1, 2):
        lg = store.paper(dataset, seed)
        if not lg.data["folds"][0]["features"].get("mi_ranking"):
            # the M5 logs of NSL-KDD and UNSW-NB15 predate the MI ranking (DEV-31): the seed-0
            # curve log has it (same config hash and fold, DEV-34)
            if seed != 0:
                continue
            lg = store.curves(dataset, "paper")
        logs.append(lg)
        seeds.append(seed)
    scores: dict[str, list[float]] = {}
    for lg in logs:
        for name, score in lg.data["folds"][0]["features"]["mi_ranking"]:
            scores.setdefault(name, []).append(score)
    mean = {k: sum(v) / len(v) for k, v in scores.items()}
    top = sorted(mean, key=lambda k: (-mean[k], k))[:15]  # mean MI descending, name ascending
    ports = [
        k
        for k in top
        if "port" in k.lower() and "dport" not in k.lower() and "src_" not in k.lower()
    ]
    rec = FigureRecord(
        f"fig{number:02d}{'x' if extension else ''}_mi_{dataset}",
        f"Fig. {number}" + (" (extension, DEV-04)" if extension else ""),
        f"{_title(dataset)}: mutual information with the label, top 15 features",
        "paper_mode (MI fitted on the train split)",
        f"seeds {','.join(map(str, seeds))} (bar: mean, line: min-max)",
        logs,
        {"top15_mean_mi": {k: mean[k] for k in top}, "n_seeds": {k: len(scores[k]) for k in top}},
    )
    fig, ax = plt.subplots(figsize=(SINGLE * 1.5, 0.8 + 0.2 * len(top)))
    ys = list(range(len(top)))
    ax.barh(
        ys, [mean[k] for k in top], color=[ORANGE if k in ports else BLUE for k in top], height=0.62
    )
    ax.hlines(ys, [min(scores[k]) for k in top], [max(scores[k]) for k in top], color=INK, lw=0.8)
    ax.set_yticks(ys, top)
    ax.invert_yaxis()
    ax.set_xlabel("mutual information (nats)")
    if ports:
        ax.text(
            0.98,
            0.04,
            "orange: port-number feature (DEV-08)",
            transform=ax.transAxes,
            ha="right",
            color=MUTED,
        )
    fig.tight_layout(rect=(0, 0.03, 1, 0.95))
    return fig, rec


# --------------------------------------------------------------- (a) confusion (Figs 11, 13, ...)
def _confusion_panel(ax: Axes, conf: Mapping[str, int], title: str) -> None:
    tn, fp, fn, tp = conf["tn"], conf["fp"], conf["fn"], conf["tp"]
    rows = [[tn, fp], [fn, tp]]
    totals = [tn + fp, fn + tp]
    ax.grid(False)
    for i in range(2):
        for j in range(2):
            frac = rows[i][j] / totals[i] if totals[i] else 0.0
            ax.add_patch(
                Rectangle(
                    (j, 1 - i),
                    1,
                    1,
                    facecolor=plt.cm.Blues(0.08 + 0.75 * frac),
                    edgecolor="white",
                    lw=2,
                )
            )
            ax.text(
                j + 0.5,
                1.5 - i,
                f"{rows[i][j]:,}\n{100 * frac:.2f}%",
                ha="center",
                va="center",
                color="white" if frac > 0.5 else INK,
                fontsize=8,
            )
    ax.set_xlim(0, 2)
    ax.set_ylim(0, 2)
    ax.set_xticks([0.5, 1.5], ["benign", "attack"])
    ax.set_yticks([1.5, 0.5], ["benign", "attack"])
    ax.set_xlabel("predicted")
    ax.set_ylabel("actual")
    ax.set_title(title, loc="left")
    for sp in ax.spines.values():
        sp.set_visible(False)
    ax.tick_params(length=0)


def fig_confusion(
    store: LogStore, dataset: str, model: str, number: int
) -> tuple[Figure, FigureRecord]:
    """Figs 11, 13, 16, 19, 21, 23: confusion counts of ``model`` in paper_mode and honest arm U."""
    p, h = store.paper(dataset), store.honest(dataset, "U")
    cp, ch = (
        _model(p, model)["metrics"]["confusion"],
        _model(h, model, fold=0)["metrics"]["confusion"],
    )
    rec = FigureRecord(
        f"fig{number:02d}_confusion_{dataset}_{model}",
        f"Fig. {number}",
        f"{_title(dataset)}: confusion matrix, {FIG_ROWS[model]} (count, share of actual class)",
        "paper_mode | honest_mode arm U fold 0",
        "seed 0",
        [p, h],
        {"paper_mode": cp, "honest_U_fold0": ch, "model": model},
    )
    fig, axes = plt.subplots(1, 2, figsize=(DOUBLE * 0.8, 3.0))
    _confusion_panel(axes[0], cp, "paper_mode, seed 0")
    _confusion_panel(axes[1], ch, "honest_mode arm U, fold 0")
    fig.tight_layout(rect=(0, 0.04, 1, 0.93))
    return fig, rec


# -------------------------------------------------------------------- (b) ROC / PR (Figs 12, ...)
def fig_roc_pr(
    store: LogStore, dataset: str, model: str, number: int
) -> tuple[Figure, FigureRecord]:
    """Figs 12, 14, 18, 20, 22, 24: score-based ROC and PR curves from the curve logs, plus the
    paper-style 3-point hard-label ROC from the confusion counts."""
    arms = (
        ("paper_mode", store.curves(dataset, "paper"), None),
        ("honest_U", store.curves(dataset, "honest"), 0),
    )
    fig, (ax_r, ax_p) = plt.subplots(1, 2, figsize=(DOUBLE, 3.3))
    ax_r.plot([0, 1], [0, 1], color=GRID, lw=1, label="chance")
    data: dict[str, Any] = {"model": model}
    for key, lg, fold in arms:
        m = _model(lg, model, fold)
        st = MODES[key]
        c = m["curves"]
        n = c["n_points"]
        grid = [i / (n - 1) for i in range(n)]
        conf = m["metrics"]["confusion"]
        fpr = conf["fp"] / (conf["fp"] + conf["tn"])
        tpr = conf["tp"] / (conf["tp"] + conf["fn"])
        prevalence = (conf["tp"] + conf["fn"]) / sum(conf.values())
        ax_r.step(
            grid,
            c["roc_tpr"],
            where="post",
            color=st["color"],
            ls=st["ls"],
            lw=1.4,
            label=f"{st['name']}: roc_auc {c['roc_auc']:.4f}",
        )
        ax_r.plot(
            [0, fpr, 1],
            [0, tpr, 1],
            color=st["color"],
            lw=0.7,
            ls=(0, (1, 2)),
            marker=st["marker"],
            ms=0,
        )
        ax_r.plot(
            [fpr],
            [tpr],
            color=st["color"],
            marker=st["marker"],
            ms=5,
            ls="none",
            mec="white",
            label=f"hard-label point: paper_auc {m['metrics']['paper_auc']:.4f}",
        )
        ax_p.plot(
            grid,
            c["pr_precision"],
            color=st["color"],
            ls=st["ls"],
            lw=1.4,
            label=f"{st['name']}: pr_auc {c['pr_auc']:.4f}",
        )
        ax_p.axhline(prevalence, color=st["color"], lw=0.6, ls=(0, (1, 3)))
        data[key] = {
            "roc_auc": c["roc_auc"],
            "pr_auc": c["pr_auc"],
            "paper_auc": m["metrics"]["paper_auc"],
            "hard_label_fpr_tpr": [fpr, tpr],
            "prevalence": prevalence,
            "roc_tpr": c["roc_tpr"],
            "pr_precision": c["pr_precision"],
            "n_points": n,
        }
    ax_r.set_xlabel("false positive rate")
    ax_r.set_ylabel("true positive rate")
    ax_r.set_title("ROC (score) and hard-label point", loc="left")
    ax_r.legend(loc="lower right", frameon=False, fontsize=6)
    ax_p.set_xlabel("recall")
    ax_p.set_ylabel("precision (interpolated)")
    ax_p.set_title("precision-recall (dotted: prevalence)", loc="left")
    ax_p.set_ylim(0, 1.02)
    ax_p.legend(loc="lower left", frameon=False, fontsize=6)
    for ax in (ax_r, ax_p):
        ax.set_xlim(0, 1)
    ax_r.set_ylim(0, 1.02)
    note = " (combo predict_proba, F1/DEV-28)" if model == "hybrid_combo" else ""
    rec = FigureRecord(
        f"fig{number:02d}_roc_pr_{dataset}_{model}",
        f"Fig. {number}",
        f"{_title(dataset)}: ROC and precision-recall, {FIG_ROWS[model]}{note}",
        "paper_mode | honest_mode arm U fold 0",
        "seed 0",
        [lg for _, lg, _ in arms],
        data,
    )
    fig.tight_layout(rect=(0, 0.04, 1, 0.93))
    return fig, rec


# --------------------------------------------------------------- (a) performance charts (17, 27)
METRIC_KEYS = (("accuracy", "acc"), ("precision", "prec"), ("recall", "rec"), ("f1", "f1"))
CellFn = Callable[[str, str, str], Any]  # (mode, metric, item) -> TableCell


def _by_mode(runs: Sequence[LoadedLog]) -> dict[str, list[LoadedLog]]:
    return {
        "paper_mode": [lg for lg in runs if lg.data["mode"] == "paper"],
        "honest_U": [lg for lg in runs if lg.data["mode"] == "honest" and lg.data["arm"] == "U"],
        "honest_B": [lg for lg in runs if lg.data["mode"] == "honest" and lg.data["arm"] == "B"],
    }


def _dot_panels(
    fig: Figure,
    axes: Sequence[Axes],
    items: Sequence[str],
    cell: CellFn,
    paper: CellFn,
) -> dict[str, Any]:
    """Four metric panels of points (mean ± std per mode, paper value as a diamond) over ``items``.

    A dot plot, not bars, so the value axis can start where the data do (the axis floor is stated
    on every panel). A mode with no number for an item (NOT RUN) gets an x at the axis floor.
    """
    xs = list(range(len(items)))
    off = {"paper_mode": -0.24, "honest_U": 0.0, "honest_B": 0.24}
    data: dict[str, Any] = {}
    for ax, (metric, _key) in zip(axes, METRIC_KEYS, strict=True):
        per_mode = {m: [cell(m, metric, i) for i in items] for m in MODES}
        ref = [paper("paper_reported", metric, i) for i in items]
        low = [
            c.value - (c.std or 0.0) for cs in per_mode.values() for c in cs if c.value is not None
        ]
        low += [c.value for c in ref if c.value is not None]
        floor = max(0.0, (int(min(low) * 20) - 1) / 20)
        data[metric] = {
            "axis_floor": floor,
            "paper_reported": {i: c.value for i, c in zip(items, ref, strict=True)},
        }
        for mode, cells in per_mode.items():
            st = MODES[mode]
            data[metric][mode] = {
                i: {"mean": c.value, "std": c.std, "k": c.k, "n": c.n}
                for i, c in zip(items, cells, strict=True)
            }
            ok = [(x + off[mode], c) for x, c in zip(xs, cells, strict=True) if c.value is not None]
            ax.errorbar(
                [x for x, _ in ok],
                [c.value for _, c in ok],
                yerr=[c.std or 0.0 for _, c in ok],
                ls="none",
                marker=st["marker"],
                ms=3.6,
                color=st["color"],
                ecolor=INK,
                elinewidth=0.7,
                capsize=1.2,
                mec="white",
                mew=0.4,
                zorder=3,
            )
            bad = [x + off[mode] for x, c in zip(xs, cells, strict=True) if c.value is None]
            ax.plot(
                bad,
                [floor + 0.012] * len(bad),
                ls="none",
                marker="x",
                ms=4,
                color=st["color"],
                zorder=3,
            )
        ax.plot(
            xs,
            [c.value for c in ref],
            ls="none",
            marker="D",
            ms=4.5,
            color=INK,
            mfc="white",
            zorder=5,
        )
        ax.set_ylim(floor, 1.005)
        ax.set_title(f"{metric} (axis starts at {floor:.2f})", loc="left")
    handles: list[Artist] = [
        Line2D([], [], ls="none", marker=MODES[m]["marker"], color=MODES[m]["color"], ms=4)
        for m in MODES
    ]
    handles.append(Line2D([], [], ls="none", marker="D", mfc="white", color=INK, ms=4.5))
    handles.append(Line2D([], [], ls="none", marker="x", color=MUTED, ms=4))
    fig.legend(
        handles,
        [MODES[m]["name"] for m in MODES] + ["paper_reported", "NOT RUN"],
        frameon=False,
        loc="lower center",
        ncol=5,
        bbox_to_anchor=(0.5, 0.02),
        fontsize=6.5,
    )
    return data


def fig_model_summary(
    store: LogStore, results_md: Path, dataset: str, number: int
) -> tuple[Figure, FigureRecord]:
    """Fig. 17: accuracy, precision, recall, F1 of every model in three modes (+ paper values)."""
    rows = parse_paper_rows(results_md)
    slug = DATASETS[dataset][1]
    theirs = {m: th for m, th, _ in MODEL_ROWS}
    models = [m for m, _, _ in MODEL_ROWS]
    logs = store.runs(dataset)
    by_mode = _by_mode(logs)
    keys = dict(METRIC_KEYS)

    def cell(mode: str, metric: str, item: str) -> Any:
        return measured_cell("17", dataset, mode, item, metric, by_mode[mode])

    def paper(_panel: str, metric: str, item: str) -> Any:
        return paper_cell("17", dataset, item, metric, keys[metric], rows.get((slug, theirs[item])))

    fig, axes = plt.subplots(2, 2, figsize=(DOUBLE, 5.8), sharex=True)
    data = _dot_panels(fig, list(axes.ravel()), models, cell, paper)
    for ax in axes[1]:
        ax.set_xticks(range(len(models)), [FIG_ROWS[m] for m in models], rotation=60, ha="right")
    rec = FigureRecord(
        f"fig{number:02d}_model_summary_{dataset}",
        f"Fig. {number}",
        f"{_title(dataset)}: accuracy, precision, recall and F1 of every model (mean ± std)",
        "paper_mode | honest_mode arm U | honest_mode arm B",
        "paper_mode seeds 0-2; honest_mode seed 0 folds 0-4",
        logs,
        data,
    )
    fig.tight_layout(rect=(0, 0.07, 1, 0.96))
    return fig, rec


def fig_hybrid_across_datasets(store: LogStore, results_md: Path) -> tuple[Figure, FigureRecord]:
    """Fig. 27: hybrid_combo accuracy, precision, recall, F1 on the four datasets, three modes."""
    rows = parse_paper_rows(results_md)
    keys = dict(METRIC_KEYS)
    datasets = list(DATASETS)
    logs: list[LoadedLog] = []
    by: dict[str, dict[str, list[LoadedLog]]] = {}
    for d in datasets:
        runs = store.runs(d)
        logs.extend(runs)
        by[d] = _by_mode(runs)

    def cell(mode: str, metric: str, item: str) -> Any:
        return measured_cell("27", item, mode, "hybrid_combo", metric, by[item][mode])

    def paper(_panel: str, metric: str, item: str) -> Any:
        row = rows.get((DATASETS[item][1], "hybrid-rf-xgb"))
        return paper_cell("27", item, "hybrid_combo", metric, keys[metric], row)

    fig, axes = plt.subplots(2, 2, figsize=(DOUBLE, 4.8), sharex=True)
    data = _dot_panels(fig, list(axes.ravel()), datasets, cell, paper)
    for ax in axes[1]:
        ax.set_xticks(range(len(datasets)), [_title(d) for d in datasets])
    rec = FigureRecord(
        "fig27_hybrid_across_datasets",
        "Fig. 27",
        "Hybrid (RF+XGBoost, hybrid_combo): accuracy, precision, recall, F1 on the four datasets",
        "paper_mode | honest_mode arm U | honest_mode arm B",
        "paper_mode seeds 0-2; honest_mode seed 0 folds 0-4",
        logs,
        data,
    )
    fig.tight_layout(rect=(0, 0.07, 1, 0.96))
    return fig, rec


# --------------------------------------------------------------------------------- catalogue
@dataclass(frozen=True)
class FigureSpec:
    """One buildable figure: its paper number(s), class ((a) logs, (b) curves) and builder."""

    paper_figure: str
    klass: str
    build: Callable[[LogStore, Path], tuple[Figure, FigureRecord]]


Builder = Callable[[LogStore, Path], tuple[Figure, FigureRecord]]


def _counts(dataset: str, number: int) -> Builder:
    return lambda s, r: fig_category_counts(s, dataset, number)


def _mi(dataset: str, number: int, extension: bool) -> Builder:
    return lambda s, r: fig_mi(s, dataset, number, extension)


def _conf(dataset: str, model: str, number: int) -> Builder:
    return lambda s, r: fig_confusion(s, dataset, model, number)


def _roc(dataset: str, model: str, number: int) -> Builder:
    return lambda s, r: fig_roc_pr(s, dataset, model, number)


def _summary(dataset: str, number: int) -> Builder:
    return lambda s, r: fig_model_summary(s, r, dataset, number)


def catalogue() -> list[FigureSpec]:
    """Every figure M7a builds, in paper order (SHAP Figs 25-26 are class (c): not built)."""
    cse, cic, nsl, unsw = "cse_cic_ids2018", "cic_ids2017", "nsl_kdd", "unsw_nb15"
    hy = "hybrid_combo"
    specs = [
        FigureSpec(f"Fig. {n}", "a", _counts(d, n))
        for n, d in zip((3, 4, 5, 6), DATASETS, strict=True)
    ]
    specs.append(FigureSpec("Fig. 7", "a", lambda s, r: fig_balance(s)))
    specs += [
        FigureSpec("Fig. 8", "a", _mi(cse, 8, False)),
        FigureSpec("Fig. 9", "a", _mi(cic, 9, False)),
        FigureSpec("Fig. 8x", "a", _mi(nsl, 8, True)),
        FigureSpec("Fig. 9x", "a", _mi(unsw, 9, True)),
        FigureSpec("Fig. 11", "a", _conf(cse, "random_forest", 11)),
        FigureSpec("Fig. 12", "b", _roc(cse, "random_forest", 12)),
        FigureSpec("Fig. 13", "a", _conf(cse, "knn", 13)),
        FigureSpec("Fig. 14", "b", _roc(cse, "knn", 14)),
        FigureSpec("Fig. 16", "a", _conf(cse, hy, 16)),
        FigureSpec("Fig. 17", "a", _summary(cse, 17)),
        FigureSpec("Fig. 18", "b", _roc(cse, hy, 18)),
        FigureSpec("Fig. 19", "a", _conf(cic, hy, 19)),
        FigureSpec("Fig. 20", "b", _roc(cic, hy, 20)),
        FigureSpec("Fig. 21", "a", _conf(nsl, hy, 21)),
        FigureSpec("Fig. 22", "b", _roc(nsl, hy, 22)),
        FigureSpec("Fig. 23", "a", _conf(unsw, hy, 23)),
        FigureSpec("Fig. 24", "b", _roc(unsw, hy, 24)),
        FigureSpec("Fig. 27", "a", lambda s, r: fig_hybrid_across_datasets(s, r)),
    ]
    return specs


def build_figures(
    logs_dir: Path, results_md: Path, out_dir: Path, only: Sequence[str] | None = None
) -> list[Path]:
    """Build every figure of :func:`catalogue` (or the named ``paper_figure`` labels)."""
    _style()
    store = LogStore(logs_dir)
    written: list[Path] = []
    for spec in catalogue():
        if only is not None and spec.paper_figure not in only:
            continue
        fig, rec = spec.build(store, results_md)
        written += save_figure(fig, rec, out_dir)
    return written


def verify_sidecars(out_dir: Path, logs_dir: Path) -> int:
    """Every sidecar names logs that exist with the cited SHA-256; returns the sidecars checked."""
    n = 0
    for js in sorted(out_dir.glob("*.json")):
        meta = json.loads(js.read_text("utf-8"))
        if meta.get("label") != LABEL or not meta.get("sources"):
            raise ValueError(f"{js.name}: missing label or sources")
        for s in meta["sources"]:
            path = logs_dir / f"{s['run_id']}.json"
            if not path.is_file() or sha256_bytes(path.read_bytes()) != s["sha256"]:
                raise ValueError(f"{js.name}: source {s['run_id']} missing or changed")
        n += 1
    return n


__all__ = [
    "FigureSpec",
    "LogStore",
    "PaperRow",
    "build_figures",
    "catalogue",
    "verify_sidecars",
]
