"""M6b report: CSVs under results/analysis/, markdown tables, and RESULTS.md lines (DEV-33).

Reads the ``m6b_*.json`` unit logs and the M5 run logs; refuses unit logs that were not made from
a clean git tree. Nothing is recomputed from predictions. Without ``--append-results`` it only
writes the CSVs and the markdown file.

  python scripts/report_m6b.py --logs-dir DIR --markdown-out tables.md [--append-results]
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path
from typing import Any

from apt_ids.bench import analysis, m6b_report
from apt_ids.bench.ablation import REPORTED_METRICS
from apt_ids.bench.analysis import Index
from apt_ids.bench.report import (
    DirtyLogError,
    group_logs,
    load_logs,
    paper_reported,
    require_clean_logs,
)

ROOT = Path(__file__).resolve().parent.parent
DATASET_ORDER = ("nsl_kdd", "unsw_nb15", "cic_ids2017", "cse_cic_ids2018")
SLUG = {
    "nsl_kdd": "nsl-kdd",
    "unsw_nb15": "unsw-nb15",
    "cic_ids2017": "cic-ids2017",
    "cse_cic_ids2018": "cse-cic-ids2018",
}


def _write_csvs(
    out: Path, logs: list[dict[str, Any]], index: Index, datasets: list[str]
) -> dict[str, Any]:
    """Write every CSV; returns the objects the markdown and RESULTS parts reuse."""
    levels_rows: list[list[object]] = []
    for sel, cells in sorted(index.items()):
        for metric in REPORTED_METRICS:
            s = analysis.summarize_values_of(cells, metric)
            levels_rows.append(
                [sel.dataset, sel.variant, sel.model, sel.arm, sel.view, metric, s.n, s.mean, s.std]
            )
    analysis.write_csv(
        out / "m6b_levels.csv",
        ["dataset", "variant", "model", "arm", "view", "metric", "n_units", "mean", "std"],
        levels_rows,
    )
    diff_head = ["dataset", "model", "quantity", "metric", "n_units", "mean", "std", "n_positive"]

    def diff_rows(rows: list[analysis.DiffSummary]) -> list[list[object]]:
        return [
            [
                r.dataset,
                r.model,
                r.quantity,
                r.metric,
                r.n,
                r.summary.mean,
                r.summary.std,
                r.n_positive,
            ]
            for r in rows
        ]

    decomp = [r for ds in datasets for r in analysis.decomposition(index, ds)]
    analysis.write_csv(out / "m6b_decomposition.csv", diff_head, diff_rows(decomp))
    ablation = [r for ds in datasets for r in analysis.ablation_diffs(index, ds)]
    analysis.write_csv(out / "m6b_ablation_with_minus_without.csv", diff_head, diff_rows(ablation))
    sanity = [r for ds in datasets for r in analysis.prevalence_sanity(index, ds)]
    analysis.write_csv(
        out / "m6b_prevalence_sanity.csv",
        ["dataset", "pair", "metric", "max_abs_diff", "where", "n_pairs"],
        [[r.dataset, r.pair, r.metric, r.max_abs_diff, r.where, r.n_pairs] for r in sanity],
    )
    mi_rows: list[list[object]] = []
    for ds in datasets:
        for variant in ("main", "ablation"):
            for rank, (feat, score, k, n) in enumerate(
                analysis.mi_means(logs, ds, variant, "H0"), start=1
            ):
                mi_rows.append([ds, variant, rank, feat, score, k, n])
    single_rows: list[list[object]] = []
    for ds in datasets:
        for variant in ("main", "ablation"):
            for rank, (feat, score) in enumerate(
                analysis.mi_top_single(logs, ds, variant, "H0"), start=1
            ):
                single_rows.append([ds, variant, rank, feat, score])
    analysis.write_csv(
        out / "m6b_mi_top10_h0_seed0_fold0.csv",
        ["dataset", "variant", "rank", "feature", "mi"],
        single_rows,
    )
    analysis.write_csv(
        out / "m6b_mi_top10_h0.csv",
        ["dataset", "variant", "rank", "feature", "mean_mi", "fits_present", "fits"],
        mi_rows,
    )
    wall_rows = [
        [log["dataset"], log["variant"], log["seed"], log["seconds_total"],
         log["environment"].get("platform", "")]
        for log in logs
    ]  # fmt: skip
    analysis.write_csv(
        out / "m6b_wall_seconds.csv",
        ["dataset", "variant", "fold_seed", "seconds", "platform"],
        wall_rows,
    )
    not_run = [[log["run_id"], k, v] for log in logs for k, v in log["not_run"].items()]
    analysis.write_csv(out / "m6b_not_run.csv", ["run_id", "cell", "reason"], not_run)
    return {"not_run": not_run}


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--logs-dir", type=Path, default=ROOT / "results" / "logs")
    ap.add_argument("--m5-logs", type=Path, default=ROOT / "results" / "logs")
    ap.add_argument("--out-dir", type=Path, default=ROOT / "results" / "analysis")
    ap.add_argument("--markdown-out", type=Path, default=None)
    ap.add_argument("--results-md", type=Path, default=ROOT / "RESULTS.md")
    ap.add_argument("--date", default="2026-10-06")
    ap.add_argument("--append-results", action="store_true")
    ap.add_argument(
        "--append-part",
        choices=("all", "ablation_diffs"),
        default="all",
        help="with --append-results: all lines, or only the with-minus-without ablation lines",
    )
    ap.add_argument("--allow-dirty-logs", action="store_true", help="plumbing only; no RESULTS")
    args = ap.parse_args(argv)

    logs = analysis.load_unit_logs(args.logs_dir)
    if not logs:
        sys.stderr.write(f"no m6b_*.json logs in {args.logs_dir}\n")
        return 1
    try:
        require_clean_logs(logs)
    except DirtyLogError as exc:
        if not args.allow_dirty_logs or args.append_results:
            sys.stderr.write(f"{exc}\n")
            return 2
    index = analysis.build_index(logs)
    datasets = [d for d in DATASET_ORDER if any(log["dataset"] == d for log in logs)]
    _write_csvs(args.out_dir, logs, index, datasets)

    cross: list[analysis.CrossRow] = []
    paper_logs: dict[str, list[dict[str, Any]]] = {}
    reported: dict[str, dict[str, dict[str, float]]] = {}
    m5_ids: dict[str, str] = {}
    resample_rows: list[list[object]] = []
    for ds in datasets:
        m5 = load_logs(args.m5_logs, ds)
        cross += analysis.crosscheck(logs, m5, ds)
        paper = group_logs(m5)["paper"]
        paper_logs[ds] = paper
        m5_ids[ds] = "+".join(p["run_id"] for p in paper)
        reported[ds] = paper_reported(args.results_md, SLUG[ds])
        for log in (lg for lg in logs if lg["dataset"] == ds and lg["variant"] == "main"):
            ref = next((p for p in paper if p["seed"] == log["seed"]), None)
            r = log["resample"]
            if ref is None:
                continue
            s3 = next(s for s in ref["stages"] if s["stage"] == "S3")
            bal = ref["folds"][0]["balance"]
            resample_rows.append(
                [ds, log["seed"], r["n_final"], s3["n"], r["synthetic_created"], bal["synthetic"],
                 r["tomek_links"], bal["tomek_links_removed"], r["synthetic_kept"],
                 r["synthetic_removed"], r["real_kept"], r["real_removed"],
                 r["n_final"] == s3["n"] and r["synthetic_created"] == bal["synthetic"]
                 and r["tomek_links"] == bal["tomek_links_removed"]]
            )  # fmt: skip
    analysis.write_csv(
        args.out_dir / "m6b_resample_vs_m5_paper_mode.csv",
        ["dataset", "seed", "n_final", "m5_S3", "synthetic_created", "m5_synthetic", "tomek_links",
         "m5_links", "synthetic_kept", "synthetic_removed", "real_kept", "real_removed", "match"],
        resample_rows,
    )  # fmt: skip
    analysis.write_csv(
        args.out_dir / "m6b_crosscheck_vs_m5.csv",
        ["dataset", "pair", "model", "max_abs_diff", "metric", "fold", "n_diffs", "count_mismatch"],
        [[c.dataset, c.pair, c.model, c.max_abs_diff, c.metric, c.fold, c.n_diffs, c.count_mismatch]
         for c in cross],
    )  # fmt: skip
    hybrids = analysis.hybrid_comparison(paper_logs, reported)
    analysis.write_csv(
        args.out_dir / "m6b_hybrid_comparison.csv",
        ["dataset", "paper_f1", "paper_prec", "paper_rec", "combo_f1", "combo_prec", "combo_rec",
         "proba_f1", "proba_prec", "proba_rec", "combo_gap", "proba_gap", "closer"],
        [[h.dataset, h.paper_f1, h.paper_precision, h.paper_recall, h.combo_f1, h.combo_precision,
          h.combo_recall, h.proba_f1, h.proba_precision, h.proba_recall, h.combo_gap, h.proba_gap,
          h.closer or "tie"] for h in hybrids],
    )  # fmt: skip

    md: list[str] = ["# M6b tables (generated by scripts/report_m6b.py)\n"]
    for ds in datasets:
        md += [f"## {ds}: levels and decomposition (units = fold seed x fold)\n",
               m6b_report.findings_table(index, ds), ""]  # fmt: skip
        md += [f"### {ds}: compact decomposition\n", m6b_report.compact_table(index, ds), ""]
        if any(s.dataset == ds and s.variant == "ablation" for s in index):
            md += [f"### {ds}: Dst Port ablation (with minus without)\n"]
            md += [*m6b_report.ablation_headline(index, ds), ""]
            md += [m6b_report.ablation_table(index, ds), ""]
            md += [f"### {ds}: port alone (H0)\n", m6b_report.single_feature_table(index, ds), ""]
    md += [
        "## prevalence sanity (max |natural - P|)\n",
        m6b_report.sanity_table(index, datasets),
        "",
    ]
    md += ["## hybrid comparison (paper_mode, M5 logs)\n", m6b_report.hybrid_table(hybrids)]
    md += ["", f"counts: {analysis.hybrid_counts(hybrids)}"]
    text = "\n".join(md) + "\n"
    if args.markdown_out is not None:
        args.markdown_out.write_text(text, "utf-8")
    else:
        sys.stdout.write(text)

    if args.append_results:
        lines: list[str] = []
        if args.append_part == "all":
            for ds in datasets:
                lines += m6b_report.results_lines(logs, index, ds, args.date)
            lines += m6b_report.misc_lines(args.date, index, datasets, logs, cross, hybrids, m5_ids)
        else:
            for ds in datasets:
                lines += m6b_report.ablation_lines(logs, index, ds, args.date)
        with open(args.results_md, "a", encoding="utf-8") as fh:
            fh.write(
                "\n## M6b honest-mode analyses (DEV-33)\n\n```\n" + "\n".join(lines) + "\n```\n"
            )
        sys.stdout.write(f"appended {len(lines)} lines to {args.results_md}\n")
    return 0


if __name__ == "__main__":
    sys.exit(main())
