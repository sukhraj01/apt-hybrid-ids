"""M9 report: CSVs, the hypothesis table and four figures from the unit logs (DEV-38 items 7-8).

Reads ``results/logs/m9_*.json`` only; nothing is recomputed from data. Before anything is built,
:func:`load_units` checks that all nine units of the frozen design are present, that each log's
config hash equals the hash the frozen YAML defines, and that ``git.dirty`` is false (a log from a
dirty tree is refused). The hypothesis rules are the ones frozen in DEV-38 item 8; an undefined
value counts as "not positive".
"""

from __future__ import annotations

import csv
import hashlib
import json
from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
from matplotlib.colors import LinearSegmentedColormap  # noqa: E402
from matplotlib.ticker import PercentFormatter  # noqa: E402

from apt_ids.bench.crossday import CrossDaySpec, expected_unit_hash, unit_id  # noqa: E402
from apt_ids.bench.figures import (  # noqa: E402
    AQUA,
    BLUE,
    DPI,
    GRID,
    INK,
    MUTED,
    ORANGE,
    _style,
)
from apt_ids.util.config import ConfigError  # noqa: E402

LABEL = "measured (M9, CIC-IDS2017 only)"
SPLIT_COLORS = {"X0": BLUE, "X1": ORANGE, "X2": AQUA}
SPLIT_MARKERS = {"X0": "o", "X1": "s", "X2": "^"}
MIN_MEAN_DIFF = 0.02  # DEV-38 item 8
MIN_POSITIVE_UNITS = 5
FPR_BAND = (0.005, 0.02)
TPR1 = "0.01"  # key of tpr_at_fpr for FPR = 1%
TPR01 = "0.001"
HYPOTHESIS_SPLITS = ("X1", "X2")


@dataclass(frozen=True)
class LoadedUnit:
    """One unit log with its file hash."""

    split: str
    seed: int
    path: Path
    sha256: str
    log: dict[str, Any]

    def arm(self, name: str) -> dict[str, Any] | None:
        for a in self.log["arms"]:
            if a["arm"] == name:
                return a  # type: ignore[no-any-return]
        return None


def load_units(log_dir: Path, spec: CrossDaySpec) -> dict[tuple[str, int], LoadedUnit]:
    """The nine unit logs, verified against the frozen spec. Raises ``ConfigError`` otherwise."""
    units: dict[tuple[str, int], LoadedUnit] = {}
    for split in spec.splits:
        for seed in spec.seeds:
            digest = expected_unit_hash(spec, split, seed)
            path = log_dir / f"{unit_id(split, seed, digest)}.json"
            if not path.is_file():
                raise ConfigError(f"missing unit log {path.name}")
            raw = path.read_bytes()
            log = json.loads(raw)
            if log["config_hash"] != digest:
                raise ConfigError(f"{path.name}: config hash differs from the frozen spec")
            if log["git"]["dirty"] is not False:
                raise ConfigError(f"{path.name}: git.dirty is {log['git']['dirty']!r}, not false")
            units[(split, seed)] = LoadedUnit(
                split, seed, path, hashlib.sha256(raw).hexdigest(), log
            )
    return units


# ------------------------------------------------------------------------------------------- CSVs
def _value(arm: Mapping[str, Any] | None, name: str) -> float | None:
    """A metric of one arm record: ``tpr_<fpr>`` keys come from ``tpr_at_fpr``."""
    if arm is None or arm["metrics"] is None:
        return None
    if name.startswith("tpr_"):
        v = arm["tpr_at_fpr"].get(name.removeprefix("tpr_"))
    else:
        v = arm["metrics"].get(name)
    return None if v is None else float(v)


def unit_metric_rows(units: Mapping[tuple[str, int], LoadedUnit]) -> list[dict[str, Any]]:
    rows: list[dict[str, Any]] = []
    for (split, seed), u in sorted(units.items()):
        prev = u.log["counts"]["test"]["prevalence"]
        for a in u.log["arms"]:
            m = a["metrics"] or {}
            c = m.get("confusion") or {}
            rows.append(
                {
                    "arm": a["arm"],
                    "model": a["model"],
                    "feature_set": a["feature_set"],
                    "split": split,
                    "seed": seed,
                    "status": a["status"],
                    "n_test": u.log["counts"]["test"]["n"],
                    "test_prevalence": prev,
                    "roc_auc": m.get("roc_auc"),
                    "pr_auc": m.get("pr_auc"),
                    "tpr_at_fpr_1pct": a["tpr_at_fpr"].get(TPR1),
                    "tpr_at_fpr_0.1pct": a["tpr_at_fpr"].get(TPR01),
                    "operating_threshold": a["operating_threshold"],
                    "f1": m.get("f1"),
                    "precision": m.get("precision"),
                    "recall": m.get("recall"),
                    "fpr": m.get("fpr"),
                    "tp": c.get("tp"),
                    "fp": c.get("fp"),
                    "tn": c.get("tn"),
                    "fn": c.get("fn"),
                    "note": "; ".join(a["notes"]),
                    "error": a["error"],
                }
            )
    return rows


def family_rows(units: Mapping[tuple[str, int], LoadedUnit]) -> list[dict[str, Any]]:
    rows: list[dict[str, Any]] = []
    for (split, seed), u in sorted(units.items()):
        for a in u.log["arms"]:
            for f in a["families"]:
                rows.append(
                    {
                        "arm": a["arm"],
                        "split": split,
                        "seed": seed,
                        "family": f["family"],
                        "n_test": f["n"],
                        "detected": f["detected"],
                        "recall": f["recall"],
                        "n_fit": f["n_fit"],
                        "seen_in_training": f["seen"],
                    }
                )
    return rows


def count_rows(units: Mapping[tuple[str, int], LoadedUnit]) -> list[dict[str, Any]]:
    rows: list[dict[str, Any]] = []
    for (split, seed), u in sorted(units.items()):
        for part in ("fit", "validation", "test"):
            c = u.log["counts"][part]
            rows.append(
                {
                    "split": split,
                    "seed": seed,
                    "set": part,
                    "n": c["n"],
                    "n_positive": c["n_positive"],
                    "prevalence": c["prevalence"],
                    "n_families": len([f for f in c["families"] if f != "Benign"]),
                }
            )
    return rows


def frame_count_rows(counts: Mapping[str, Any]) -> list[dict[str, Any]]:
    """Rows per day and family of the cleaned frame (from the counts-only check)."""
    frame = counts["frame"]
    rows = [
        {"kind": "per_day", "day": d, "family": "", "rows": n} for d, n in frame["per_day"].items()
    ]
    rows += [
        {"kind": "per_family", "day": "", "family": f, "rows": n}
        for f, n in frame["per_family"].items()
    ]
    for key, n in frame["per_day_family"].items():
        day, family = key.split("|", 1)
        rows.append({"kind": "per_day_family", "day": day, "family": family, "rows": n})
    return rows


@dataclass(frozen=True)
class Paired:
    """Paired differences ``arm - A1`` over the units of a comparison."""

    diffs: tuple[float | None, ...]
    labels: tuple[str, ...]

    @property
    def defined(self) -> list[float]:
        return [d for d in self.diffs if d is not None]

    @property
    def mean(self) -> float | None:
        return float(np.mean(self.defined)) if len(self.defined) == len(self.diffs) else None

    @property
    def n_positive(self) -> int:
        return sum(1 for d in self.diffs if d is not None and d > 0)

    def rule_met(self) -> bool:
        """DEV-38 item 8: mean >= +0.02 and strictly positive in >= 5 of 6 units."""
        return (
            self.mean is not None
            and self.mean >= MIN_MEAN_DIFF - 1e-12
            and self.n_positive >= MIN_POSITIVE_UNITS
        )


def paired(
    units: Mapping[tuple[str, int], LoadedUnit],
    arm: str,
    baseline: str,
    metric: str,
    splits: Sequence[str] = HYPOTHESIS_SPLITS,
) -> Paired:
    diffs: list[float | None] = []
    labels: list[str] = []
    for split in splits:
        for seed in sorted({s for (sp, s) in units if sp == split}):
            u = units[(split, seed)]
            a, b = _value(u.arm(arm), metric), _value(u.arm(baseline), metric)
            diffs.append(None if a is None or b is None else a - b)
            labels.append(f"{split}/s{seed}")
    return Paired(tuple(diffs), tuple(labels))


def _fmt(x: float | None) -> str:
    return "" if x is None else f"{x:.6f}"


def hypothesis_rows(units: Mapping[tuple[str, int], LoadedUnit]) -> list[dict[str, Any]]:
    """The hypothesis table: one row per (hypothesis, comparison, metric); DEV-38 item 8."""
    rows: list[dict[str, Any]] = []

    def add(
        hyp: str,
        comparison: str,
        metric: str,
        role: str,
        p: Paired,
        verdict: str,
        rule: str,
    ) -> None:
        rows.append(
            {
                "hypothesis": hyp,
                "comparison": comparison,
                "metric": metric,
                "role": role,
                "n_units": len(p.diffs),
                "mean_paired_difference": _fmt(p.mean),
                "positive_units": p.n_positive,
                "rule": rule,
                "verdict": verdict,
                "unit_differences": "; ".join(
                    f"{lab}={_fmt(d) or 'undefined'}"
                    for lab, d in zip(p.labels, p.diffs, strict=True)
                ),
            }
        )

    rule = f"mean diff >= +{MIN_MEAN_DIFF:.2f} and positive in >= {MIN_POSITIVE_UNITS} of 6 units"
    port_tpr = paired(units, "D1", "A1", f"tpr_{TPR1}")
    add(
        "H-port",
        "D1 - A1",
        "tpr_at_fpr_1pct",
        "verdict",
        port_tpr,
        "SUPPORTED" if port_tpr.rule_met() else "NOT SUPPORTED",
        rule,
    )
    port_pr = paired(units, "D1", "A1", "pr_auc")
    add(
        "H-port",
        "D1 - A1",
        "pr_auc",
        "alongside",
        port_pr,
        "rule met" if port_pr.rule_met() else "rule not met",
        rule,
    )
    w_tpr = paired(units, "R1", "A1", f"tpr_{TPR1}")
    w_pr = paired(units, "R1", "A1", "pr_auc")
    both = w_tpr.rule_met() and w_pr.rule_met()
    add(
        "H-weight",
        "R1 - A1",
        "tpr_at_fpr_1pct",
        "component",
        w_tpr,
        "rule met" if w_tpr.rule_met() else "rule not met",
        rule,
    )
    add(
        "H-weight",
        "R1 - A1",
        "pr_auc",
        "component",
        w_pr,
        "rule met" if w_pr.rule_met() else "rule not met",
        rule,
    )
    rows.append(
        {
            "hypothesis": "H-weight",
            "comparison": "R1 - A1",
            "metric": "both",
            "role": "verdict",
            "n_units": 6,
            "mean_paired_difference": "",
            "positive_units": "",
            "rule": "both components meet the rule",
            "verdict": "SUPPORTED" if both else "NOT SUPPORTED",
            "unit_differences": "",
        }
    )

    fprs: list[float | None] = []
    labels: list[str] = []
    for split in HYPOTHESIS_SPLITS:
        for seed in sorted({s for (sp, s) in units if sp == split}):
            fprs.append(_value(units[(split, seed)].arm("R2"), "fpr"))
            labels.append(f"{split}/s{seed}")
    inside = sum(1 for v in fprs if v is not None and FPR_BAND[0] <= v <= FPR_BAND[1])
    rows.append(
        {
            "hypothesis": "H-threshold",
            "comparison": "R2 realised test FPR",
            "metric": "fpr",
            "role": "verdict",
            "n_units": len(fprs),
            "mean_paired_difference": _fmt(
                float(np.mean([v for v in fprs if v is not None]))
                if all(v is not None for v in fprs)
                else None
            ),
            "positive_units": inside,
            "rule": f"realised FPR in [{FPR_BAND[0]:.3f}, {FPR_BAND[1]:.3f}] in >= "
            f"{MIN_POSITIVE_UNITS} of 6 units (positive_units = units inside; mean = mean FPR)",
            "verdict": "SUPPORTED" if inside >= MIN_POSITIVE_UNITS else "NOT SUPPORTED",
            "unit_differences": "; ".join(
                f"{lab}={_fmt(v) or 'undefined'}" for lab, v in zip(labels, fprs, strict=True)
            ),
        }
    )
    or_f1 = paired(units, "A0", "A1", "f1")
    add("H-or", "A0 - A1", "f1", "report only", or_f1, "no verdict (report only)", "none")
    return rows


def gap_rows(units: Mapping[tuple[str, int], LoadedUnit]) -> list[dict[str, Any]]:
    """H-gap (descriptive): A1 on X0 / X1 / X2, threshold-free metrics, with the gap to X0."""
    rows: list[dict[str, Any]] = []
    metrics = (f"tpr_{TPR1}", f"tpr_{TPR01}", "roc_auc", "pr_auc")
    for metric in metrics:
        means: dict[str, float | None] = {}
        for split in ("X0", "X1", "X2"):
            vals = [
                _value(units[(sp, s)].arm("A1"), metric) for (sp, s) in sorted(units) if sp == split
            ]
            means[split] = (
                float(np.mean([v for v in vals if v is not None]))
                if vals and all(v is not None for v in vals)
                else None
            )
            here, ref = means[split], means["X0"]
            gap = "" if split == "X0" or here is None or ref is None else _fmt(here - ref)
            rows.append(
                {
                    "arm": "A1",
                    "metric": metric,
                    "split": split,
                    "mean_over_seeds": _fmt(here),
                    "per_seed": "; ".join(_fmt(v) or "undefined" for v in vals),
                    "gap_to_X0": gap,
                }
            )
    return rows


def threshold_rows(units: Mapping[tuple[str, int], LoadedUnit]) -> list[dict[str, Any]]:
    rows: list[dict[str, Any]] = []
    for (split, seed), u in sorted(units.items()):
        for name in ("R2", "R3"):
            a = u.arm(name)
            if a is None or a["metrics"] is None or a["threshold_selection"] is None:
                continue
            t = a["threshold_selection"]
            rows.append(
                {
                    "arm": name,
                    "split": split,
                    "seed": seed,
                    "threshold": t["threshold"],
                    "validation_fpr": t["validation_fpr"],
                    "validation_recall": t["validation_recall"],
                    "test_fpr": a["metrics"]["fpr"],
                    "test_recall": a["metrics"]["recall"],
                    "test_precision": a["metrics"]["precision"],
                    "test_f1": a["metrics"]["f1"],
                    "in_band_0.5_to_2pct": a["metrics"]["fpr"] is not None
                    and FPR_BAND[0] <= a["metrics"]["fpr"] <= FPR_BAND[1],
                }
            )
    return rows


def write_csv(path: Path, rows: Sequence[Mapping[str, Any]]) -> None:
    if not rows:
        raise ValueError(f"{path.name}: no rows")
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "w", newline="", encoding="utf-8") as fh:
        writer = csv.DictWriter(fh, fieldnames=list(rows[0]), lineterminator="\n")
        writer.writeheader()
        for r in rows:
            writer.writerow({k: ("" if v is None else v) for k, v in r.items()})


# ------------------------------------------------------------------------------------------ figures
def _sidecar(
    path: Path,
    name: str,
    title: str,
    units: Mapping[tuple[str, int], LoadedUnit],
    data: dict[str, Any],
) -> None:
    payload = {
        "name": name,
        "title": title,
        "label": LABEL,
        "sources": [
            {"run_id": u.log["run_id"], "sha256": u.sha256} for _, u in sorted(units.items())
        ],
        "data": data,
    }
    path.write_text(json.dumps(payload, indent=1, sort_keys=True, allow_nan=False) + "\n", "utf-8")


def _save(
    fig: Any,
    out_dir: Path,
    name: str,
    title: str,
    units: Mapping[tuple[str, int], LoadedUnit],
    data: dict[str, Any],
) -> list[Path]:
    out_dir.mkdir(parents=True, exist_ok=True)
    fig.suptitle(title, fontsize=8.5, x=0.01, ha="left", y=0.995)
    fig.text(0.01, 0.005, LABEL, fontsize=6.5, color=MUTED, va="bottom")
    png, js = out_dir / f"{name}.png", out_dir / f"{name}.json"
    fig.savefig(png, dpi=DPI, metadata={"Software": None}, pil_kwargs={"optimize": True})
    _sidecar(js, name, title, units, data)
    plt.close(fig)
    return [png, js]


def figure_tpr_by_arm(units: Mapping[tuple[str, int], LoadedUnit], out_dir: Path) -> list[Path]:
    _style()
    arms = [a["arm"] for a in next(iter(units.values())).log["arms"]]
    fig, ax = plt.subplots(figsize=(7.0, 3.8))
    width = 0.26
    data: dict[str, Any] = {}
    for j, split in enumerate(("X0", "X1", "X2")):
        for i, arm in enumerate(arms):
            vals = [
                _value(units[(split, s)].arm(arm), f"tpr_{TPR1}")
                for s in sorted(s for (sp, s) in units if sp == split)
            ]
            ok = [v for v in vals if v is not None]
            x = i + (j - 1) * width
            data[f"{arm}/{split}"] = vals
            if ok:
                ax.bar(
                    x,
                    float(np.mean(ok)),
                    width * 0.92,
                    color=SPLIT_COLORS[split],
                    alpha=0.35,
                    label=split if i == 0 else None,
                )
                ax.scatter(
                    [x] * len(ok),
                    ok,
                    s=9,
                    color=SPLIT_COLORS[split],
                    marker=SPLIT_MARKERS[split],
                    zorder=3,
                )
    ax.set_xticks(range(len(arms)), arms, rotation=25, ha="right")
    ax.set_ylim(0, 1.02)
    ax.set_ylabel("TPR at FPR = 1% (test)")
    ax.legend(
        title="split (bar = mean of 3 seeds, dots = seeds)",
        frameon=False,
        ncol=3,
        loc="upper center",
        bbox_to_anchor=(0.5, -0.1),
    )
    fig.tight_layout(rect=(0, 0.04, 1, 0.96))
    return _save(
        fig,
        out_dir,
        "m9_fig1_tpr_at_1pct_fpr_by_arm",
        "TPR at 1% FPR by arm and split",
        units,
        data,
    )


def figure_family_recall(units: Mapping[tuple[str, int], LoadedUnit], out_dir: Path) -> list[Path]:
    _style()
    table: dict[str, dict[str, float]] = {}
    seen: dict[str, dict[str, bool]] = {}
    for split in ("X1", "X2"):
        acc: dict[str, list[float]] = {}
        for s in sorted(s for (sp, s) in units if sp == split):
            a = units[(split, s)].arm("A1")
            if a is None:
                continue
            for f in a["families"]:
                acc.setdefault(f["family"], []).append(float(f["recall"]))
                seen.setdefault(f["family"], {})[split] = bool(f["seen"])
        for fam, v in acc.items():
            table.setdefault(fam, {})[split] = float(np.mean(v))
    fams = sorted(table)
    cmap = LinearSegmentedColormap.from_list("m9", ["#ffffff", BLUE])
    fig, ax = plt.subplots(figsize=(4.4, 0.32 * max(len(fams), 3) + 1.5))
    mat = np.full((len(fams), 2), np.nan)
    for i, fam in enumerate(fams):
        for j, split in enumerate(("X1", "X2")):
            if split in table[fam]:
                mat[i, j] = table[fam][split]
    ax.imshow(mat, cmap=cmap, vmin=0.0, vmax=1.0, aspect="auto")
    ax.set_xticks([0, 1], ["X1 (Thu+Fri)", "X2 (Fri)"])
    ax.set_yticks(range(len(fams)), fams)
    ax.grid(False)
    for i, fam in enumerate(fams):
        for j, split in enumerate(("X1", "X2")):
            if split in table[fam]:
                tag = "" if seen[fam][split] else " *"
                ax.text(
                    j,
                    i,
                    f"{table[fam][split]:.2f}{tag}",
                    ha="center",
                    va="center",
                    fontsize=7,
                    color=INK if table[fam][split] < 0.6 else "white",
                )
    fig.text(
        0.01,
        0.07,
        "* family absent from the fit rows (unseen); mean of 3 seeds",
        fontsize=6.5,
        color=MUTED,
    )
    fig.tight_layout(rect=(0, 0.16, 1, 0.95))
    return _save(
        fig,
        out_dir,
        "m9_fig2_family_recall_a1",
        "A1 per-family recall at its operating point",
        units,
        {"recall": table, "seen": seen},
    )


def figure_threshold_transfer(
    units: Mapping[tuple[str, int], LoadedUnit], out_dir: Path
) -> list[Path]:
    _style()
    fig, ax = plt.subplots(figsize=(5.0, 3.2))
    ax.axhspan(
        FPR_BAND[0],
        FPR_BAND[1],
        color=GRID,
        alpha=0.6,
        zorder=0,
        label="H-threshold band 0.5% to 2%",
    )
    ax.axhline(0.01, color=MUTED, lw=0.8, ls="--", label="validation target 1%")
    data: dict[str, Any] = {}
    for name, off, mk in (("R2", -0.12, "o"), ("R3", 0.12, "D")):
        for j, split in enumerate(("X0", "X1", "X2")):
            vals = [
                _value(units[(split, s)].arm(name), "fpr")
                for s in sorted(s for (sp, s) in units if sp == split)
            ]
            ok = [v for v in vals if v is not None]
            data[f"{name}/{split}"] = vals
            ax.scatter(
                [j + off] * len(ok),
                ok,
                s=14,
                marker=mk,
                color=SPLIT_COLORS[split],
                facecolor=SPLIT_COLORS[split] if name == "R2" else "white",
                zorder=3,
            )
    ax.set_yscale("log")
    ax.yaxis.set_major_formatter(PercentFormatter(1.0, decimals=1))
    ax.set_xticks(range(3), ["X0", "X1", "X2"])
    ax.set_ylabel("realised test FPR (log scale)")
    ax.scatter([], [], marker="o", color=MUTED, s=14, label="R2 (filled)")
    ax.scatter([], [], marker="D", facecolor="white", edgecolor=MUTED, s=14, label="R3 (open)")
    ax.legend(frameon=False, fontsize=6.5, loc="best")
    fig.tight_layout(rect=(0, 0.03, 1, 0.96))
    return _save(
        fig,
        out_dir,
        "m9_fig3_r2_realised_fpr",
        "Realised test FPR of the validation-selected threshold",
        units,
        data,
    )


def figure_roc_a1(units: Mapping[tuple[str, int], LoadedUnit], out_dir: Path) -> list[Path]:
    _style()
    fig, axes = plt.subplots(1, 2, figsize=(7.0, 3.1))
    data: dict[str, Any] = {}
    for split in ("X0", "X1", "X2"):
        for s in sorted(s for (sp, s) in units if sp == split):
            a = units[(split, s)].arm("A1")
            if a is None or a["curves"] is None or a["curves"]["roc_tpr"] is None:
                continue
            tpr = a["curves"]["roc_tpr"]
            grid = np.linspace(0, 1, a["curves"]["n_points"])
            data[f"{split}/s{s}"] = tpr
            for ax in axes:
                ax.plot(
                    grid,
                    tpr,
                    color=SPLIT_COLORS[split],
                    lw=1.0,
                    alpha=0.8,
                    label=split if s == 0 else None,
                )
    axes[0].set_xlabel("FPR")
    axes[1].set_xlabel("FPR (zoom)")
    axes[1].set_xlim(0, 0.05)
    axes[1].axvline(0.01, color=MUTED, lw=0.8, ls="--")
    for ax in axes:
        ax.set_ylim(0, 1.02)
    axes[0].set_ylabel("TPR")
    axes[0].legend(frameon=False, loc="lower right", title="3 seeds each")
    axes[1].text(0.0105, 0.04, "FPR = 1%", fontsize=6.5, color=MUTED)
    fig.tight_layout(rect=(0, 0.03, 1, 0.96))
    return _save(
        fig, out_dir, "m9_fig4_roc_a1", "ROC curves of A1 (fixed 200-point FPR grid)", units, data
    )


def build_all(
    units: Mapping[tuple[str, int], LoadedUnit],
    analysis_dir: Path,
    figure_dir: Path,
    frame_counts: Mapping[str, Any] | None = None,
) -> dict[str, Path]:
    """Write every M9 CSV and figure; returns name -> path."""
    out: dict[str, Path] = {}
    tables = {
        "m9_unit_metrics.csv": unit_metric_rows(units),
        "m9_family_recall.csv": family_rows(units),
        "m9_split_counts.csv": count_rows(units),
        "m9_hypotheses.csv": hypothesis_rows(units),
        "m9_gap.csv": gap_rows(units),
        "m9_threshold_transfer.csv": threshold_rows(units),
    }
    if frame_counts is not None:
        tables["m9_frame_counts.csv"] = frame_count_rows(frame_counts)
    for name, rows in tables.items():
        write_csv(analysis_dir / name, rows)
        out[name] = analysis_dir / name
    for fn in (figure_tpr_by_arm, figure_family_recall, figure_threshold_transfer, figure_roc_a1):
        for p in fn(units, figure_dir):
            out[p.name] = p
    return out


# ------------------------------------------------------------------------------------ RESULTS.md
def _mean_sd(vals: Sequence[float | None]) -> str:
    ok = [v for v in vals if v is not None]
    if len(ok) != len(vals) or not ok:
        return "undefined"
    sd = float(np.std(ok, ddof=1)) if len(ok) > 1 else float("nan")
    return f"{float(np.mean(ok)):.4f}±{sd:.4f}"


def results_lines(units: Mapping[tuple[str, int], LoadedUnit], date: str) -> list[str]:
    """One ``RESULTS.md`` line per (arm, split) over the three seeds, then one per hypothesis."""
    lines: list[str] = []
    arms = [a["arm"] for a in next(iter(units.values())).log["arms"]]
    for split in ("X0", "X1", "X2"):
        keys = sorted(k for k in units if k[0] == split)
        ids = "+".join(units[k].log["run_id"] for k in keys)
        for arm in arms:
            arm_logs = [units[k].arm(arm) for k in keys]

            def col(name: str, arm_logs: list[dict[str, Any] | None] = arm_logs) -> str:
                return _mean_sd([_value(a, name) for a in arm_logs])

            note = "scores = combo predict_proba (F1/DEV-28)" if arm == "A0" else ""
            lines.append(
                f"{date} | detection/cic_ids2017 | M9 {split} {arm} (3 seeds) | "
                f"tpr@1%fpr={col('tpr_0.01')} tpr@0.1%fpr={col('tpr_0.001')} "
                f"roc_auc={col('roc_auc')} pr_auc={col('pr_auc')} f1={col('f1')} "
                f"prec={col('precision')} rec={col('recall')} fpr={col('fpr')} | measured | "
                f"{ids} | DEV-38{'; ' + note if note else ''}"
            )
    ids_all = "+".join(u.log["run_id"] for _, u in sorted(units.items()))
    for r in hypothesis_rows(units):
        if r["role"] not in ("verdict", "report only"):
            continue
        lines.append(
            f"{date} | detection/cic_ids2017 | M9 {r['hypothesis']} {r['comparison']} "
            f"{r['metric']} (6 units) | "
            f"mean_paired_difference={r['mean_paired_difference'] or 'n/a'} "
            f"positive_units={r['positive_units']} verdict={r['verdict']} | measured | "
            f"{ids_all} | "
            f"DEV-38 item 8; rule: {r['rule']}"
        )
    return lines
