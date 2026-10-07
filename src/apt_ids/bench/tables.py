"""Tables 7-11 equivalents, built from committed logs only (docs/DEVIATIONS.md DEV-34 items 1-4).

Every number is a :class:`TableCell` that carries its sources (run-log id + SHA-256, or the
``RESULTS.md`` line + the SHA-256 of that line). ``verify_provenance`` re-reads every source from
disk and re-derives the cell by an independent path; it raises :class:`TraceabilityError` on any
mismatch, and the writer calls it before a file is produced. Pure formatting otherwise: no metric
is computed here (means and standard deviations are ``eval.metrics.summarize_values``).
Implements paper Tables 7-11 layouts (rows in the paper's order, columns in the paper's order).
"""

from __future__ import annotations

import csv
import hashlib
import json
import re
from collections.abc import Iterable, Mapping, Sequence
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from apt_ids.bench.report import GROUPS, group_of
from apt_ids.eval.metrics import summarize_values

PANELS: tuple[str, ...] = ("paper_reported", "paper_mode", "honest_U", "honest_B")
PANEL_TITLE = {
    "paper_reported": "(a) paper_reported",
    "paper_mode": "(b) measured, paper_mode, mean ± std over seeds 0-2",
    "honest_U": "(c) measured, honest_mode arm U (no balancing), mean ± std over 5 folds",
    "honest_B": "(d) measured, honest_mode arm B (SMOTETomek on train folds), mean ± std, 5 folds",
}
_GROUP_OF_PANEL = {"paper_mode": "paper", "honest_U": "honest-U", "honest_B": "honest-B"}
assert set(_GROUP_OF_PANEL.values()) == set(GROUPS)

# dataset key (logs) -> (table number, RESULTS.md slug, title)
DATASETS: dict[str, tuple[str, str, str]] = {
    "cse_cic_ids2018": ("7", "cse-cic-ids2018", "CSE-CIC-IDS2018"),
    "cic_ids2017": ("8", "cic-ids2017", "CIC-IDS2017"),
    "nsl_kdd": ("9", "nsl-kdd", "NSL-KDD"),
    "unsw_nb15": ("10", "unsw-nb15", "UNSW-NB15"),
}
# (our registry name, RESULTS.md name, the paper's row label), in the paper's row order
MODEL_ROWS: tuple[tuple[str, str, str], ...] = (
    ("knn", "knn", "K-Nearest Neighbor"),
    ("decision_tree", "decision-tree", "Decision Tree"),
    ("svm", "svm", "SVM"),
    ("random_forest", "random-forest", "Random Forest"),
    ("xgboost", "xgboost", "XGBoost"),
    ("gradient_boosting", "gradient-boosting", "Gradient Boosting"),
    ("kernel_svm", "kernel-svm", "Kernel SVM"),
    ("adaboost", "adaboost", "AdaBoost"),
    ("naive_bayes", "naive-bayes", "Naive Bayes"),
    ("logistic_regression", "logistic-regression", "Logistic Regression"),
    ("hybrid_combo", "hybrid-rf-xgb", "Hybrid (RF+XGB)"),
    ("cnn", "cnn", "CNN"),
    ("ann", "ann", "ANN"),
    ("mlp", "mlp", "MLP"),
)
EXTRA_ROW = ("hybrid_proba_avg", "", "Hybrid, soft vote (measured only, DEV-27)")
ALL_ROWS = (*MODEL_ROWS, EXTRA_ROW)
# (our metric key, RESULTS.md key, the paper's column label), in the paper's column order
METRIC_COLS: tuple[tuple[str, str, str], ...] = (
    ("accuracy", "acc", "Accuracy"),
    ("precision", "prec", "Precision"),
    ("recall", "rec", "Recall"),
    ("f1", "f1", "F1-score"),
    ("specificity", "tnr", "TNR"),
    ("fpr", "fpr", "FPR"),
    ("fnr", "fnr", "FNR"),
)
AUC_COLS: tuple[str, ...] = ("paper_auc", "roc_auc", "pr_auc")
PAPER_AUC_LABEL = "paper_auc (hard-label, F1)"
DL_ROWS = frozenset({"cnn", "ann", "mlp"})
# Figure number of a paper ROC legend -> (dataset, model): the AUC notes in RESULTS.md are mapped
# by figure number, not by the row they sit on (the kernel-svm line carries KNN's Fig. 14 note).
AUC_FIGURES: dict[int, tuple[str, str]] = {
    12: ("cse_cic_ids2018", "random_forest"),
    14: ("cse_cic_ids2018", "knn"),
}
DEV07_CELLS = frozenset({("unsw_nb15", "logistic_regression", "f1"), ("unsw_nb15", "knn", "f1")})
FOOTNOTES = {
    "F1": 'F1: the paper\'s "AUC" is hard-label (TPR+TNR)/2, shown as paper_auc, '
    "never as AUC (DEV-15).",
    "F2": "F2: the CNN / ANN / MLP rows of the paper are byte-identical in Tables 7-10 and "
    "internally impossible (DEV-06); our rows are our own measurement (DEV-26).",
    "DEV-07": "DEV-07: printed F1 violates Eq. 4 (UNSW-NB15 Logistic Regression: printed 99.66, "
    "Eq. 4 gives about 96.66; KNN: printed 95.53, Eq. 4 gives 95.93).",
    "DEV-24/F5": "DEV-24/F5: test prevalence differs between the paper and our modes (see the "
    "prevalence line); metrics that depend on prevalence are not comparable across panels.",
    "DEV-28": "DEV-28: hybrid_combo's roc_auc / pr_auc come from combo's predict_proba, which "
    "disagrees with its hard-label predict by construction.",
}
NOT_RUN = "NOT RUN"
NA = "n/a"


class TraceabilityError(Exception):
    """A table cell that cannot be traced to, or re-derived from, a committed source."""


@dataclass(frozen=True)
class Source:
    """Where a cell's number comes from: a run log (file SHA-256) or a RESULTS.md line."""

    kind: str  # "log" | "results_md"
    ref: str  # run id (file stem) | "RESULTS.md"
    sha256: str  # of the log file | of the line text
    detail: str = ""  # "line N" for results_md

    def encode(self) -> str:
        return ":".join((self.kind, self.ref, self.sha256, self.detail))

    @staticmethod
    def decode(text: str) -> Source:
        kind, ref, sha, detail = text.split(":", 3)
        return Source(kind, ref, sha, detail)


@dataclass(frozen=True)
class TableCell:
    """One printed number. ``value`` / ``std`` are fractions (percent only in the rendering)."""

    table: str
    dataset: str
    panel: str
    model: str
    metric: str
    text: str  # "98.12±0.20", "98.40", "NOT RUN", "n/a" (no markers, no (k/n))
    value: float | None
    std: float | None
    k: int  # runs with a value
    n: int  # runs attempted
    markers: tuple[str, ...] = ()
    sources: tuple[Source, ...] = ()

    @property
    def shown(self) -> str:
        """The text with its ``(k/n)`` when some runs had no value."""
        if self.value is not None and self.k < self.n:
            return f"{self.text} ({self.k}/{self.n})"
        return self.text


@dataclass(frozen=True)
class LoadedLog:
    """A run log with the SHA-256 of its file."""

    data: dict[str, Any]
    sha256: str

    @property
    def run_id(self) -> str:
        return str(self.data["run_id"])


@dataclass
class DatasetTables:
    """Every cell of one dataset's Table 7-10 equivalent."""

    dataset: str
    cells: list[TableCell] = field(default_factory=list)

    def get(self, panel: str, model: str, metric: str) -> TableCell:
        for c in self.cells:
            if (c.panel, c.model, c.metric) == (panel, model, metric):
                return c
        raise KeyError((panel, model, metric))


def sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


# --------------------------------------------------------------------------------- formatting
def pct(x: float) -> str:
    """A fraction as a percent with two decimals (the paper's precision)."""
    return f"{x * 100:.2f}"


def value_text(mean: float | None, std: float | None, *, digits: int = 2) -> str:
    """``98.12±0.20`` (percent), ``98.12`` when no std, ``n/a`` when undefined."""
    if mean is None:
        return NA
    if std is None:
        return f"{mean * 100:.{digits}f}"
    return f"{mean * 100:.{digits}f}±{std * 100:.{digits}f}"


def prevalence_text(mean: float | None, std: float | None) -> str:
    """Prevalence as a fraction with three decimals (``.463`` style kept as ``0.463``)."""
    if mean is None:
        return NA
    return f"{mean:.3f}" if std is None else f"{mean:.3f}±{std:.3f}"


# ------------------------------------------------------------------------------------ loading
def load_log_files(directory: Path, dataset: str) -> list[LoadedLog]:
    """Every ``run_<dataset>_*.json`` in ``directory`` (not the ``curves_*`` ones), by run id."""
    out: list[LoadedLog] = []
    for p in sorted(directory.glob(f"run_{dataset}_*.json")):
        raw = p.read_bytes()
        data = json.loads(raw)
        if data["dataset"] == dataset:
            out.append(LoadedLog(data, sha256_bytes(raw)))
    return out


_ROW = re.compile(
    r"^\S+ \| detection/(?P<ds>\S+) \| (?P<model>\S+)\s+\| (?P<body>.*?) \| paper_reported \| — \| "
    r"(?P<note>.*)$"
)
_AUC_NOTE = re.compile(r"AUC (?P<v>\d\.\d+) \(Fig\. (?P<fig>\d+)\)")


@dataclass(frozen=True)
class PaperRow:
    """One ``paper_reported`` line of RESULTS.md: its line number, text and parsed numbers."""

    line_no: int
    line: str
    values: dict[str, float]
    note: str

    def source(self) -> Source:
        return Source(
            "results_md", "RESULTS.md", sha256_bytes(self.line.encode()), f"line {self.line_no}"
        )


def parse_paper_rows(results_md: Path) -> dict[tuple[str, str], PaperRow]:
    """(dataset slug, RESULTS name) -> the Table 7-10 row (prose rows excluded)."""
    out: dict[tuple[str, str], PaperRow] = {}
    for no, line in enumerate(results_md.read_text("utf-8").splitlines(), start=1):
        m = _ROW.match(line)
        if m is None or "prose" in m["model"] or "acc" not in m["body"] or "f1=" not in m["body"]:
            continue
        values = {k: float(v) for k, v in re.findall(r"(\w+)=([0-9.]+)", m["body"])}
        out[(m["ds"], m["model"])] = PaperRow(no, line, values, m["note"])
    return out


def paper_auc_rows(
    rows: dict[tuple[str, str], PaperRow],
) -> dict[tuple[str, str], tuple[float, PaperRow]]:
    """(dataset key, our model) -> (paper "AUC" fraction, the line it is on).

    ``auc=`` of the hybrid rows, and the ``AUC x (Fig. N)`` notes mapped by figure number.
    """
    out: dict[tuple[str, str], tuple[float, PaperRow]] = {}
    slug_to_key = {slug: key for key, (_, slug, _) in DATASETS.items()}
    for (slug, name), row in rows.items():
        if name == "hybrid-rf-xgb" and "auc" in row.values:
            out[(slug_to_key[slug], "hybrid_combo")] = (row.values["auc"], row)
        for m in _AUC_NOTE.finditer(row.note):
            target = AUC_FIGURES.get(int(m["fig"]))
            if target is not None and slug_to_key[slug] == target[0]:
                out[target] = (float(m["v"]), row)
    return out


# ------------------------------------------------------------------------------------- cells
def _model_values(log: LoadedLog, model: str, metric: str) -> list[float | None] | None:
    """The metric of ``model`` in every fold of ``log`` (``None`` entries: undefined); a NOT RUN
    fold is skipped; ``None`` (not a list) when the model never appears."""
    seen = False
    out: list[float | None] = []
    for fold in log.data["folds"]:
        for m in fold["models"]:
            if m["model"] != model:
                continue
            seen = True
            if m["metrics"] is not None:
                out.append(m["metrics"][metric])
    return out if seen else None


def _attempts(log: LoadedLog, model: str) -> int:
    return sum(1 for f in log.data["folds"] for m in f["models"] if m["model"] == model)


def _log_sources(logs: Sequence[LoadedLog]) -> tuple[Source, ...]:
    return tuple(Source("log", lg.run_id, lg.sha256) for lg in logs)


def measured_cell(
    table: str, dataset: str, panel: str, model: str, metric: str, logs: Sequence[LoadedLog]
) -> TableCell:
    """The mean ± sample std (ddof 1) of ``metric`` over every fold of every log in ``logs``."""
    values: list[float | None] = []
    n = 0
    for lg in logs:
        got = _model_values(lg, model, metric)
        if got is not None:
            values.extend(got)
        n += _attempts(lg, model)
    markers = _markers(dataset, panel, model, metric)
    if n == 0:
        return TableCell(table, dataset, panel, model, metric, NA, None, None, 0, 0, markers, ())
    if not any(v is not None for v in values) and len(values) == 0:
        return TableCell(
            table,
            dataset,
            panel,
            model,
            metric,
            NOT_RUN,
            None,
            None,
            0,
            n,
            markers,
            _log_sources(logs),
        )
    s = summarize_values(values)
    return TableCell(
        table,
        dataset,
        panel,
        model,
        metric,
        value_text(s.mean, s.std),
        s.mean,
        s.std,
        s.n,
        n,
        markers,
        _log_sources(logs),
    )


def prevalence_cell(
    table: str, dataset: str, panel: str, logs: Sequence[LoadedLog], paper: PaperRow | None
) -> TableCell:
    """Test prevalence (attack rows / test rows): the paper's from its hybrid confusion counts,
    ours from the logged test label counts of every run in the panel."""
    mk = ("DEV-24/F5",)
    if panel == "paper_reported":
        if paper is None or not all(k in paper.values for k in ("tp", "tn", "fp", "fn")):
            return TableCell(table, dataset, panel, "*", "prevalence", NA, None, None, 0, 0, mk, ())
        v = paper.values
        prev = (v["tp"] + v["fn"]) / (v["tp"] + v["tn"] + v["fp"] + v["fn"])
        return TableCell(
            table,
            dataset,
            panel,
            "*",
            "prevalence",
            prevalence_text(prev, None),
            prev,
            None,
            1,
            1,
            mk,
            (paper.source(),),
        )
    vals: list[float | None] = []
    for lg in logs:
        for fold in lg.data["folds"]:
            c = fold["test_label_counts"]
            vals.append(c.get("1", 0) / sum(c.values()))
    s = summarize_values(vals)
    return TableCell(
        table,
        dataset,
        panel,
        "*",
        "prevalence",
        prevalence_text(s.mean, s.std),
        s.mean,
        s.std,
        s.n,
        len(vals),
        mk,
        _log_sources(logs),
    )


def paper_cell(
    table: str, dataset: str, model: str, metric: str, key: str, row: PaperRow | None
) -> TableCell:
    markers = _markers(dataset, "paper_reported", model, metric)
    if row is None or key not in row.values:
        return TableCell(
            table, dataset, "paper_reported", model, metric, NA, None, None, 0, 0, markers, ()
        )
    v = row.values[key]
    return TableCell(
        table,
        dataset,
        "paper_reported",
        model,
        metric,
        pct(v),
        v,
        None,
        1,
        1,
        markers,
        (row.source(),),
    )


def _markers(dataset: str, panel: str, model: str, metric: str) -> tuple[str, ...]:
    out: list[str] = []
    if model in DL_ROWS:
        out.append("F2")
    if panel == "paper_reported" and (dataset, model, metric) in DEV07_CELLS:
        out.append("DEV-07")
    if metric == "paper_auc" and panel == "paper_reported":
        out.append("F1")
    if model == "hybrid_combo" and metric in ("roc_auc", "pr_auc"):
        out.append("DEV-28")
    return tuple(out)


def build_dataset_tables(logs_dir: Path, results_md: Path, dataset: str) -> DatasetTables:
    """Every cell of the Table 7-10 equivalent of ``dataset`` (main, AUC block, prevalence)."""
    number, slug, _ = DATASETS[dataset]
    rows = parse_paper_rows(results_md)
    aucs = paper_auc_rows(rows)
    all_logs = load_log_files(logs_dir, dataset)
    by_panel: dict[str, list[LoadedLog]] = {p: [] for p in PANELS[1:]}
    for lg in all_logs:
        grp = group_of(lg.data)
        for panel, g in _GROUP_OF_PANEL.items():
            if g == grp:
                by_panel[panel].append(lg)
    tables = DatasetTables(dataset)
    for ours, theirs, _label in ALL_ROWS:
        row = rows.get((slug, theirs)) if theirs else None
        for metric, key, _ in METRIC_COLS:
            tables.cells.append(paper_cell(number, dataset, ours, metric, key, row))
            for panel in PANELS[1:]:
                tables.cells.append(
                    measured_cell(number, dataset, panel, ours, metric, by_panel[panel])
                )
        for metric in AUC_COLS:
            if metric == "paper_auc" and (dataset, ours) in aucs:
                v, arow = aucs[(dataset, ours)]
                markers = _markers(dataset, "paper_reported", ours, metric)
                tables.cells.append(
                    TableCell(
                        number,
                        dataset,
                        "paper_reported",
                        ours,
                        metric,
                        pct(v),
                        v,
                        None,
                        1,
                        1,
                        markers,
                        (arow.source(),),
                    )
                )
            else:
                tables.cells.append(
                    TableCell(
                        number,
                        dataset,
                        "paper_reported",
                        ours,
                        metric,
                        NA,
                        None,
                        None,
                        0,
                        0,
                        tuple(
                            m
                            for m in _markers(dataset, "paper_reported", ours, metric)
                            if m != "F1"
                        ),
                        (),
                    )
                )
            for panel in PANELS[1:]:
                tables.cells.append(
                    measured_cell(number, dataset, panel, ours, metric, by_panel[panel])
                )
    hybrid = rows.get((slug, "hybrid-rf-xgb"))
    for panel in PANELS:
        tables.cells.append(
            prevalence_cell(number, dataset, panel, by_panel.get(panel, []), hybrid)
        )
    return tables


def build_table_11(logs_dir: Path, results_md: Path) -> list[TableCell]:
    """Accuracy of our hybrids per dataset next to the paper's own Table 11 row (= its hybrid
    accuracy of Tables 7-10); third-party rows are not reproduced and have no cell."""
    cells: list[TableCell] = []
    for dataset in DATASETS:
        sub = build_dataset_tables(logs_dir, results_md, dataset)
        for model in ("hybrid_combo", "hybrid_proba_avg"):
            for panel in PANELS:
                c = sub.get(panel, model, "accuracy")
                cells.append(
                    TableCell(
                        "11",
                        dataset,
                        panel,
                        model,
                        "accuracy",
                        c.text,
                        c.value,
                        c.std,
                        c.k,
                        c.n,
                        c.markers,
                        c.sources,
                    )
                )
    return cells


def all_cells(logs_dir: Path, results_md: Path) -> list[TableCell]:
    """Every cell of Tables 7-10 and 11 (the unit of provenance)."""
    cells: list[TableCell] = []
    for dataset in DATASETS:
        cells.extend(build_dataset_tables(logs_dir, results_md, dataset).cells)
    cells.extend(build_table_11(logs_dir, results_md))
    return cells


# ------------------------------------------------------------------------------ provenance
PROVENANCE_FIELDS = (
    "table",
    "dataset",
    "panel",
    "model",
    "metric",
    "text",
    "value",
    "std",
    "k",
    "n",
    "markers",
    "sources",
)


def write_provenance(cells: Iterable[TableCell], path: Path) -> None:
    with path.open("w", newline="", encoding="utf-8") as fh:
        w = csv.writer(fh, lineterminator="\n")
        w.writerow(PROVENANCE_FIELDS)
        for c in cells:
            w.writerow(
                [
                    c.table,
                    c.dataset,
                    c.panel,
                    c.model,
                    c.metric,
                    c.text,
                    "" if c.value is None else repr(c.value),
                    "" if c.std is None else repr(c.std),
                    c.k,
                    c.n,
                    ";".join(c.markers),
                    "|".join(s.encode() for s in c.sources),
                ]
            )


def read_provenance(path: Path) -> list[TableCell]:
    out: list[TableCell] = []
    with path.open(newline="", encoding="utf-8") as fh:
        for r in csv.DictReader(fh):
            out.append(
                TableCell(
                    r["table"],
                    r["dataset"],
                    r["panel"],
                    r["model"],
                    r["metric"],
                    r["text"],
                    float(r["value"]) if r["value"] else None,
                    float(r["std"]) if r["std"] else None,
                    int(r["k"]),
                    int(r["n"]),
                    tuple(m for m in r["markers"].split(";") if m),
                    tuple(Source.decode(s) for s in r["sources"].split("|") if s),
                )
            )
    return out


def _fail(cell: TableCell, why: str) -> TraceabilityError:
    return TraceabilityError(
        f"table {cell.table} {cell.dataset} {cell.panel} {cell.model} {cell.metric}: {why}"
    )


def _recompute_measured(
    cell: TableCell, logs_dir: Path
) -> tuple[float | None, float | None, int, int]:
    """Re-derive (mean, std, k, n) of a measured cell from the files its sources name."""
    values: list[float | None] = []
    n = 0
    for src in cell.sources:
        raw = (logs_dir / f"{src.ref}.json").read_bytes()
        data = json.loads(raw)
        for fold in data["folds"]:
            if cell.metric == "prevalence":
                c = fold["test_label_counts"]
                values.append(c.get("1", 0) / sum(c.values()))
                n += 1
                continue
            for m in fold["models"]:
                if m["model"] == cell.model:
                    n += 1
                    if m["metrics"] is not None:
                        values.append(m["metrics"][cell.metric])
    s = summarize_values(values)
    return s.mean, s.std, s.n if cell.metric != "prevalence" else len(values), n


def _printed_text(metric: str, mean: float | None, std: float | None) -> str:
    """The digits a measured cell prints for ``mean`` / ``std`` (percent; prevalence a fraction)."""
    return prevalence_text(mean, std) if metric == "prevalence" else value_text(mean, std)


def verify_provenance(cells: Iterable[TableCell], logs_dir: Path, results_md: Path) -> int:
    """Check every cell against disk; return the number of numeric cells verified.

    A numeric cell needs sources; each source's SHA-256 must equal the file's (log) or the line's
    (RESULTS.md); the counts must be re-derived exactly and the value and std at the precision the
    cell prints (DEV-36 item 1) from those sources.
    ``NOT RUN`` / ``n/a`` cells may have no source but never carry a value.
    """
    lines = results_md.read_text("utf-8").splitlines()
    checked = 0
    for c in cells:
        if c.text in (NA, NOT_RUN):
            if c.value is not None:
                raise _fail(c, f"{c.text!r} cell carries a value")
            continue
        if c.value is None or not c.sources:
            raise _fail(c, "numeric cell without a value or sources")
        for s in c.sources:
            if s.kind == "log":
                path = logs_dir / f"{s.ref}.json"
                if not path.is_file():
                    raise _fail(c, f"cited log {s.ref} not found in {logs_dir}")
                if sha256_bytes(path.read_bytes()) != s.sha256:
                    raise _fail(c, f"SHA-256 of {s.ref} differs from the cited one")
            elif s.kind == "results_md":
                m = re.fullmatch(r"line (\d+)", s.detail)
                if m is None or not 1 <= int(m[1]) <= len(lines):
                    raise _fail(c, f"bad RESULTS.md reference {s.detail!r}")
                if sha256_bytes(lines[int(m[1]) - 1].encode()) != s.sha256:
                    raise _fail(c, f"RESULTS.md {s.detail} differs from the cited line")
            else:
                raise _fail(c, f"unknown source kind {s.kind!r}")
        if c.panel == "paper_reported":
            line = lines[int(c.sources[0].detail.split()[1]) - 1]
            if not _paper_value_on_line(line, c):
                raise _fail(c, "value not found on the cited RESULTS.md line")
        else:
            mean, std, k, n = _recompute_measured(c, logs_dir)
            # DEV-36 item 1: a value is compared at the precision the table prints (the last
            # digits of a mean differ across numpy builds), the re-derived one and the stored one
            # each rounded to the printed digits; counts stay exact.
            text = _printed_text(c.metric, mean, std)
            stored = _printed_text(c.metric, c.value, c.std)
            if (k, n) != (c.k, c.n) or text != c.text or stored != c.text:
                raise _fail(
                    c, f"re-derived {(mean, std, k, n)} {text!r} (stored {stored!r}) != cell"
                )
        checked += 1
    return checked


def _paper_value_on_line(line: str, c: TableCell) -> bool:
    """Re-derive a paper_reported cell from the one RESULTS.md line it cites."""
    body = {k: float(v) for k, v in re.findall(r"(\w+)=([0-9.]+)", line)}
    if c.metric == "prevalence":
        if not all(k in body for k in ("tp", "tn", "fp", "fn")):
            return False
        prev = (body["tp"] + body["fn"]) / (body["tp"] + body["tn"] + body["fp"] + body["fn"])
        return prev == c.value and prevalence_text(prev, None) == c.text
    if c.metric == "paper_auc":
        if "auc" in body and body["auc"] == c.value:
            return pct(c.value) == c.text if c.value is not None else False
        return any(
            float(m["v"]) == c.value
            and int(m["fig"]) in AUC_FIGURES
            and pct(float(m["v"])) == c.text
            for m in _AUC_NOTE.finditer(line)
        )
    keys = {m: k for m, k, _ in METRIC_COLS}
    key = keys.get(c.metric)
    return key in body and body[key] == c.value and c.value is not None and pct(c.value) == c.text


# ------------------------------------------------------------------------------- rendering
def _cell_lookup(cells: Iterable[TableCell]) -> dict[tuple[str, str, str], TableCell]:
    return {(c.panel, c.model, c.metric): c for c in cells}


def _shown_markers(c: TableCell) -> tuple[str, ...]:
    """Markers printed on a cell: F2 sits on the row label, not on every cell of the row."""
    return tuple(m for m in c.markers if m != "F2")


def _md_cell(c: TableCell) -> str:
    tags = "".join(f" [{m}]" for m in _shown_markers(c))
    return f"{c.shown}{tags}"


def _tex_escape(text: str) -> str:
    return (
        text.replace("\\", r"\textbackslash{}")
        .replace("&", r"\&")
        .replace("%", r"\%")
        .replace("_", r"\_")
        .replace("±", r"$\pm$")
    )


def _tex_cell(c: TableCell) -> str:
    tags = "".join(rf"\textsuperscript{{{_tex_escape(m)}}}" for m in _shown_markers(c))
    return f"{_tex_escape(c.shown)}{tags}"


def _row_label(model: str) -> str:
    return next(label for ours, _, label in ALL_ROWS if ours == model)


def _used_footnotes(cells: Iterable[TableCell]) -> list[str]:
    used = {m for c in cells for m in c.markers}
    return [FOOTNOTES[k] for k in FOOTNOTES if k in used]


def render_markdown(tables: DatasetTables) -> str:
    """Markdown of one dataset's table: four panels in the paper's layout, AUC block, prevalence."""
    number, slug, title = DATASETS[tables.dataset]
    look = _cell_lookup(tables.cells)
    out = [
        f"# Table {number} equivalent: {title} (measured, this reproduction)",
        "",
        "Rows in the paper's order, columns in the paper's order; values are percent. Measured "
        "panels are mean ± sample std (ddof 1) over the runs named in each panel title; `(k/n)` "
        "marks a cell computed from k of n runs; `NOT RUN` = no run produced a value (`svm` "
        "iteration cap, DEV-30 "
        "Am. 1); `n/a` = the paper gives no number. Every cell is listed with its source logs in "
        "`provenance.csv`.",
        "",
    ]
    for panel in PANELS:
        out += [f"## {PANEL_TITLE[panel]}", ""]
        out.append("| Model | " + " | ".join(label for _, _, label in METRIC_COLS) + " |")
        out.append("|---|" + "---|" * len(METRIC_COLS))
        for ours, _theirs, label in ALL_ROWS:
            if panel == "paper_reported" and ours == EXTRA_ROW[0]:
                continue
            tags = " [F2]" if ours in DL_ROWS else ""
            row = [_md_cell(look[(panel, ours, m)]) for m, _, _ in METRIC_COLS]
            out.append(f"| {label}{tags} | " + " | ".join(row) + " |")
        prev = look[(panel, "*", "prevalence")]
        out += [
            "",
            f"Test prevalence (attack share of the test rows) [DEV-24/F5]: {prev.shown}",
            "",
        ]
    out += [f"## AUC block: `{PAPER_AUC_LABEL}` next to score-based AUCs", ""]
    head = ["Model", f"paper_reported `{PAPER_AUC_LABEL}`"]
    for panel in PANELS[1:]:
        head += [f"{panel} paper_auc", f"{panel} roc_auc", f"{panel} pr_auc"]
    out.append("| " + " | ".join(head) + " |")
    out.append("|---|" + "---|" * (len(head) - 1))
    for ours, _t, label in ALL_ROWS:
        row = [_md_cell(look[("paper_reported", ours, "paper_auc")])]
        for panel in PANELS[1:]:
            row += [_md_cell(look[(panel, ours, m)]) for m in AUC_COLS]
        out.append(f"| {label} | " + " | ".join(row) + " |")
    out += ["", "## Notes", ""]
    out += [f"- {n}" for n in _used_footnotes(tables.cells)]
    out += [
        "- paper_auc, roc_auc and pr_auc are percent; pr_auc is average precision under each "
        "panel's own test prevalence.",
        "- The paper's hybrid row is compared with `hybrid_combo` (DEV-27); the soft vote is a "
        "measured-only extra row.",
        "",
    ]
    return "\n".join(out)


def render_latex(tables: DatasetTables) -> str:
    """LaTeX (``booktabs``) of the same four panels, AUC block and prevalence line."""
    number, slug, title = DATASETS[tables.dataset]
    look = _cell_lookup(tables.cells)
    cols = "l" + "r" * len(METRIC_COLS)
    out = [
        f"% Table {number} equivalent: {title}; generated by apt_ids.bench.tables, do not edit",
        r"% requires \usepackage{booktabs}",
    ]
    for panel in PANELS:
        out += [
            r"\begin{table}[ht]\centering\small",
            rf"\caption{{Table {number} equivalent, {_tex_escape(title)}: "
            rf"{_tex_escape(PANEL_TITLE[panel])}. Percent; measured (this reproduction); test "
            rf"prevalence {_tex_escape(look[(panel, '*', 'prevalence')].shown)}.}}",
            rf"\label{{tab:{number}-{slug}-{panel}}}",
            rf"\begin{{tabular}}{{{cols}}}\toprule",
            "Model & "
            + " & ".join(_tex_escape(label) for _, _, label in METRIC_COLS)
            + r" \\ \midrule",
        ]
        for ours, _t, label in ALL_ROWS:
            if panel == "paper_reported" and ours == EXTRA_ROW[0]:
                continue
            tag = r"\textsuperscript{F2}" if ours in DL_ROWS else ""
            cells = " & ".join(_tex_cell(look[(panel, ours, m)]) for m, _, _ in METRIC_COLS)
            out.append(rf"{_tex_escape(label)}{tag} & {cells} \\")
        out += [r"\bottomrule\end{tabular}", r"\end{table}", ""]
    return "\n".join(out)


CSV_FIELDS = (
    "dataset",
    "table",
    "model",
    "metric",
    *(f"{p}_{x}" for p in PANELS for x in ("mean", "std", "k", "n", "status")),
    "markers",
)


def _status(c: TableCell) -> str:
    return c.text if c.value is None else "ok"


def csv_rows(tables: DatasetTables) -> list[dict[str, object]]:
    """The side-by-side CSV: one row per (model, metric), fractions, one column group per panel."""
    look = _cell_lookup(tables.cells)
    number = DATASETS[tables.dataset][0]
    rows: list[dict[str, object]] = []
    metrics = [m for m, _, _ in METRIC_COLS] + list(AUC_COLS)
    for ours, _t, _label in ALL_ROWS:
        for metric in metrics:
            row: dict[str, object] = {
                "dataset": tables.dataset,
                "table": number,
                "model": ours,
                "metric": metric,
            }
            marks: set[str] = set()
            for p in PANELS:
                c = look[(p, ours, metric)]
                row[f"{p}_mean"] = "" if c.value is None else repr(c.value)
                row[f"{p}_std"] = "" if c.std is None else repr(c.std)
                row[f"{p}_k"] = c.k
                row[f"{p}_n"] = c.n
                row[f"{p}_status"] = _status(c)
                marks.update(c.markers)
            row["markers"] = ";".join(sorted(marks))
            rows.append(row)
    return rows


def render_table_11(cells: Sequence[TableCell]) -> tuple[str, str, list[dict[str, object]]]:
    """Markdown, LaTeX and CSV rows of Table 11 (own accuracy only; third-party rows not copied)."""
    look = {(c.dataset, c.panel, c.model): c for c in cells}
    order = list(DATASETS)
    heads = [DATASETS[d][2] for d in order]
    lines: list[tuple[str, str, str]] = [
        (
            "Our proposed method, paper_reported (Table 11; = Hybrid accuracy of Tables 7-10)",
            "paper_reported",
            "hybrid_combo",
        ),
        ("hybrid_combo, measured paper_mode", "paper_mode", "hybrid_combo"),
        ("hybrid_combo, measured honest_mode arm U", "honest_U", "hybrid_combo"),
        ("hybrid_combo, measured honest_mode arm B", "honest_B", "hybrid_combo"),
        ("hybrid_proba_avg, measured paper_mode", "paper_mode", "hybrid_proba_avg"),
        ("hybrid_proba_avg, measured honest_mode arm U", "honest_U", "hybrid_proba_avg"),
        ("hybrid_proba_avg, measured honest_mode arm B", "honest_B", "hybrid_proba_avg"),
    ]
    md = [
        "# Table 11 equivalent: accuracy of the proposed hybrid (measured, this reproduction)",
        "",
        "Percent. Only the paper's own row is reproduced; the nine third-party rows of "
        "Table 11 are "
        "not "
        "copied and not re-measured (different dataset subsets, binary vs multiclass: "
        "`docs/PAPER_NOTES.md` section 5.2). Measured rows are mean ± sample std over seeds 0-2 "
        "(paper_mode) or the 5 folds of seed 0 (honest_mode); test prevalence differs by panel "
        "[DEV-24/F5], see Tables 7-10.",
        "",
        "| Row | " + " | ".join(heads) + " |",
        "|---|" + "---|" * len(heads),
    ]
    tex = [
        r"% Table 11 equivalent; generated by apt_ids.bench.tables, do not edit",
        r"\begin{table}[ht]\centering\small",
        r"\caption{Table 11 equivalent: accuracy of the proposed hybrid, percent; own rows only "
        r"(measured, this reproduction); the nine third-party rows are not reproduced.}",
        r"\label{tab:11}",
        r"\begin{tabular}{l" + "r" * len(heads) + r"}\toprule",
        "Row & " + " & ".join(_tex_escape(h) for h in heads) + r" \\ \midrule",
    ]
    rows: list[dict[str, object]] = []
    for label, panel, model in lines:
        picked = [look[(d, panel, model)] for d in order]
        md.append(f"| {label} | " + " | ".join(_md_cell(c) for c in picked) + " |")
        tex.append(f"{_tex_escape(label)} & " + " & ".join(_tex_cell(c) for c in picked) + r" \\")
        for d, c in zip(order, picked, strict=True):
            rows.append(
                {
                    "dataset": d,
                    "panel": panel,
                    "model": model,
                    "metric": "accuracy",
                    "mean": "" if c.value is None else repr(c.value),
                    "std": "" if c.std is None else repr(c.std),
                    "k": c.k,
                    "n": c.n,
                    "status": _status(c),
                }
            )
    tex += [r"\bottomrule\end{tabular}", r"\end{table}", ""]
    md.append("")
    return "\n".join(md), "\n".join(tex), rows


def write_csv(path: Path, fields: Sequence[str], rows: Iterable[Mapping[str, object]]) -> None:
    with path.open("w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=list(fields), lineterminator="\n")
        w.writeheader()
        w.writerows(rows)


def write_tables(logs_dir: Path, results_md: Path, out_dir: Path) -> list[Path]:
    """Build every table, verify provenance FIRST (``TraceabilityError`` stops the build), write
    Markdown, LaTeX, CSV and ``provenance.csv`` under ``out_dir``; return the paths written."""
    cells = all_cells(logs_dir, results_md)
    verify_provenance(cells, logs_dir, results_md)
    out_dir.mkdir(parents=True, exist_ok=True)
    written: list[Path] = []
    for dataset, (number, slug, _t) in DATASETS.items():
        tables = DatasetTables(
            dataset, [c for c in cells if c.dataset == dataset and c.table == number]
        )
        stem = out_dir / f"table_{number}_{slug}"
        (stem.with_suffix(".md")).write_text(render_markdown(tables), "utf-8")
        (stem.with_suffix(".tex")).write_text(render_latex(tables), "utf-8")
        write_csv(stem.with_suffix(".csv"), CSV_FIELDS, csv_rows(tables))
        written += [stem.with_suffix(s) for s in (".md", ".tex", ".csv")]
    t11 = [c for c in cells if c.table == "11"]
    md, tex, rows = render_table_11(t11)
    stem = out_dir / "table_11_hybrid_accuracy"
    stem.with_suffix(".md").write_text(md, "utf-8")
    stem.with_suffix(".tex").write_text(tex, "utf-8")
    write_csv(
        stem.with_suffix(".csv"),
        ("dataset", "panel", "model", "metric", "mean", "std", "k", "n", "status"),
        rows,
    )
    written += [stem.with_suffix(s) for s in (".md", ".tex", ".csv")]
    prov = out_dir / "provenance.csv"
    write_provenance(cells, prov)
    written.append(prov)
    return written
