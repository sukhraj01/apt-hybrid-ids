#!/usr/bin/env python3
"""Check the acquired UNSW-NB15 files against their provenance record (stdlib only).

Reads docs/evidence/provenance/unsw_nb15.json. For every accepted file that is present on this
host it checks existence, size and SHA-256 against the record. For every CSV it checks structure:

* raw CSVs (UNSW-NB15_1..4.csv): no header line, exactly 49 comma-separated fields on every line,
  no double-quote character (so a plain comma split is exact);
* partition files (UNSW_NB15_training-set.csv / _testing-set.csv): a header line whose first field
  is "id", exactly 45 fields on every line;
* support CSVs (features, ground truth, list of events): parsed with the csv module, every record
  has the header's field count.

It records line counts, a UTF-8 BOM flag, CRLF line counts and (raw CSVs only) whether the last
line of file k equals the first line of file k+1. Class and attack_cat distributions are NOT
computed here -- that belongs to the pre-registered checks of the next session.

It then compares ROW TOTALS only (never distributions) of each candidate file set with the paper's
Table 6 total (80,960). This is a total-count comparison and nothing more.

Hosts: the four raw CSVs (about 586 MB) live only on ada (the Mac has 6 GB free). Run
``--host mac`` (default; checks the files kept under data/raw/unsw_nb15/) and ``--host ada
--base <dir>`` (checks all 11 files). Read-only by default: a plain run only checks, prints the
verdict and sets the exit code; it writes nothing. With --write-sidecar it also writes
results/logs/unsw_nb15_integrity_<host>_<first 16 hex of the manifest sha256>.json. Tag:
[VERIFIED-DATA].

Exit codes: 0 = all gates pass; 1 = a hash/structure gate failed (bad copy or bug); 2 = hashes and
structure pass but a gating RECALLED/page count differs (a FINDING: see recalled_mismatch). The
official page's own total (2,540,044) is not gating: it is the data owner's statement about the
files, compared and reported under official_page_claims (a measured difference is a finding about
the page, not about our recall).
Run: python docs/evidence/unsw_nb15_integrity.py [--host mac|ada] [--base DIR] [--write-sidecar]
"""

from __future__ import annotations

import argparse
import csv
import hashlib
import io
import json
import sys
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[2]
PROVENANCE = ROOT / "docs" / "evidence" / "provenance" / "unsw_nb15.json"
LOGS = ROOT / "results" / "logs"

RAW_FIELDS = 49
PARTITION_FIELDS = 45
BOM = b"\xef\xbb\xbf"

# [PDF-CHECKED] Table 6 as printed (no total row is printed; the total is the sum of the rows).
TABLE6 = {
    "Generic": 39_496,
    "Normal": 19_488,
    "Exploits": 16_187,
    "DoS": 1_791,
    "Fuzzers": 1_731,
    "Reconnaissance": 1_703,
    "Analysis": 564,
}
TABLE6_TOTAL = 80_960
# [RECALLED] in the session prompt, and stated on the official page: gating (exit 2 if they differ).
RECALLED_GATING = {"UNSW_NB15_training-set.csv": 175_341, "UNSW_NB15_testing-set.csv": 82_332}
# Official page (fetched 2026-10-01): total records in the four CSV files. Reported, not gating.
PAGE_RAW_TOTAL = 2_540_044

failures: list[str] = []


def check(label: str, ok: bool, detail: str = "") -> bool:
    print(f"  [{'ok' if ok else 'FAIL'}] {label}" + (f"  {detail}" if detail else ""))
    if not ok:
        failures.append(f"{label} {detail}".strip())
    return ok


def sha256_of(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as fh:
        for block in iter(lambda: fh.read(1 << 20), b""):
            h.update(block)
    return h.hexdigest()


def line_scan(path: Path, expected_fields: int, expect_header: bool) -> dict[str, Any]:
    """Byte-level scan of one comma-separated file with no quoted fields."""
    n = bad = crlf = quotes = 0
    first = last = b""
    bom = False
    header_first_field = ""
    with path.open("rb") as fh:
        for raw in fh:
            if n == 0:
                bom = raw.startswith(BOM)
                if bom:
                    raw = raw[len(BOM) :]
                first = raw.rstrip(b"\r\n")
                header_first_field = first.split(b",")[0].decode("ascii", "replace")
            body = raw.rstrip(b"\r\n")
            if raw.endswith(b"\r\n"):
                crlf += 1
            if b'"' in body:
                quotes += 1
            if body.count(b",") + 1 != expected_fields:
                bad += 1
            n += 1
            last = body
    return {
        "lines": n,
        "bom": bom,
        "crlf_lines": crlf,
        "lines_with_quote": quotes,
        "lines_wrong_field_count": bad,
        "first_line": first,
        "last_line": last,
        "first_field_of_first_line": header_first_field,
        "expect_header": expect_header,
    }


def csv_scan(path: Path) -> dict[str, Any]:
    raw = path.read_bytes()
    try:
        raw.decode("utf-8")
        valid_utf8 = True
    except UnicodeDecodeError:
        valid_utf8 = False  # e.g. a cp1252 byte; latin-1 maps every byte, so counting stays exact
    if raw.startswith(BOM):
        raw = raw[len(BOM) :]
    rows = list(csv.reader(io.StringIO(raw.decode("latin-1"), newline="")))
    widths = {len(r) for r in rows}
    return {
        "records_incl_header": len(rows),
        "header_fields": len(rows[0]),
        "distinct_field_counts": sorted(widths),
        "header": rows[0],
        "valid_utf8": valid_utf8,
    }


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--host", choices=["mac", "ada"], default="mac")
    ap.add_argument("--base", default=None, help="directory holding the files on this host")
    ap.add_argument(
        "--write-sidecar",
        action="store_true",
        help="also write the sidecar under results/logs/ (default: read-only)",
    )
    args = ap.parse_args()

    prov = json.loads(PROVENANCE.read_text())
    accepted: list[dict[str, Any]] = prov["accepted_set"]["files"]
    base = Path(args.base).expanduser() if args.base else ROOT / prov["accepted_set"]["directory"]
    print(f"UNSW-NB15 integrity [{args.host}] -- {len(accepted)} accepted files, base {base}")

    report: dict[str, Any] = {}
    manifest: list[str] = []
    line_counts: dict[str, int] = {}
    raw_edges: dict[str, tuple[bytes, bytes]] = {}
    for rec in sorted(accepted, key=lambda r: r["name"]):
        name = rec["name"]
        path = base / name
        print(name)
        entry: dict[str, Any] = {"recorded_sha256": rec["sha256"], "recorded_size": rec["size"]}
        report[name] = entry
        if args.host == "mac" and rec["location"] == "ada_only":
            print("  (ada-only file; not checked on this host)")
            entry["checked"] = False
            continue
        if not check("exists", path.is_file()):
            continue
        entry["checked"] = True
        size = path.stat().st_size
        digest = sha256_of(path)
        entry.update(size=size, sha256=digest)
        manifest.append(f"{name}:{digest}")
        check("size matches record", size == rec["size"], f"{size}")
        check("sha256 matches record", digest == rec["sha256"], digest)
        kind = rec["kind"]
        if kind == "raw_csv":
            st = line_scan(path, RAW_FIELDS, False)
            check(
                "no header line (first field is not a column name)",
                st["first_field_of_first_line"].replace(".", "").isdigit(),
                st["first_field_of_first_line"],
            )
            check(
                f"every line has exactly {RAW_FIELDS} fields",
                st["lines_wrong_field_count"] == 0,
                f"bad={st['lines_wrong_field_count']}",
            )
            check("no double-quote character on any line", st["lines_with_quote"] == 0)
            raw_edges[name] = (st.pop("first_line"), st.pop("last_line"))
            entry["structure"] = st
            line_counts[name] = st["lines"]
            check("line count matches record", st["lines"] == rec["lines"], f"{st['lines']}")
            print(f"       lines={st['lines']}  bom={st['bom']}  crlf_lines={st['crlf_lines']}")
        elif kind == "partition_csv":
            st = line_scan(path, PARTITION_FIELDS, True)
            check(
                "header line present (first field is 'id')",
                st["first_field_of_first_line"] == "id",
                st["first_field_of_first_line"],
            )
            check(
                f"every line has exactly {PARTITION_FIELDS} fields",
                st["lines_wrong_field_count"] == 0,
                f"bad={st['lines_wrong_field_count']}",
            )
            check("no double-quote character on any line", st["lines_with_quote"] == 0)
            st["data_rows"] = st["lines"] - 1
            st.pop("first_line"), st.pop("last_line")
            entry["structure"] = st
            line_counts[name] = st["lines"]
            check("line count matches record", st["lines"] == rec["lines"], f"{st['lines']}")
            print(
                f"       lines={st['lines']} (data rows {st['data_rows']})  bom={st['bom']}"
                f"  crlf_lines={st['crlf_lines']}"
            )
        elif kind == "support_csv":
            st = csv_scan(path)
            entry["structure"] = {k: v for k, v in st.items() if k != "header"}
            entry["structure"]["header"] = st["header"]
            check(
                "every record has the header's field count",
                st["distinct_field_counts"] == [st["header_fields"]],
                f"counts={st['distinct_field_counts']}",
            )
            print(f"       records incl. header={st['records_incl_header']}")
        else:
            print("       (document; hash and size only)")

    # boundary overlap between consecutive raw files (line equality only, no field decoding)
    overlaps: dict[str, bool] = {}
    names = [f"UNSW-NB15_{i}.csv" for i in range(1, 5)]
    if all(n in raw_edges for n in names):
        print("raw-file boundaries")
        for a, b in zip(names, names[1:], strict=False):
            same = raw_edges[a][1] == raw_edges[b][0]
            overlaps[f"{a} last line == {b} first line"] = same
            print(f"  [info] {a} last line == {b} first line: {same}")

    manifest.sort()
    manifest_sha = hashlib.sha256("\n".join(manifest).encode()).hexdigest()

    # --- recalled / page counts ---------------------------------------------------------
    mismatch: dict[str, dict[str, int]] = {}
    print("line counts vs RECALLED/page partition counts (data rows = lines - 1)")
    for name, recalled in RECALLED_GATING.items():
        st = report.get(name, {}).get("structure")
        if st is None:
            print(f"  [skip] {name} not checked on this host")
            continue
        same = st["data_rows"] == recalled
        print(
            f"  [{'ok' if same else 'DIFF'}] {name}: measured {st['data_rows']}"
            f" vs recalled {recalled}"
        )
        if not same:
            mismatch[name] = {"measured": st["data_rows"], "recalled": recalled}

    # --- TOTAL-COUNT comparison with the paper (Table 6) -- totals only ------------------
    assert sum(TABLE6.values()) == TABLE6_TOTAL
    sets: dict[str, int | None] = {}
    if all(n in line_counts for n in names):
        raw_lines = sum(line_counts[n] for n in names)
        sets["raw_four_csvs_lines_as_stored"] = raw_lines
        sets["raw_four_csvs_after_removing_boundary_overlaps"] = raw_lines - sum(
            1 for v in overlaps.values() if v
        )
    tr, te = "UNSW_NB15_training-set.csv", "UNSW_NB15_testing-set.csv"
    if tr in line_counts:
        sets["training_set_rows"] = line_counts[tr] - 1
    if te in line_counts:
        sets["testing_set_rows"] = line_counts[te] - 1
    if tr in line_counts and te in line_counts:
        sets["training_plus_testing_rows"] = line_counts[tr] + line_counts[te] - 2
    print(
        f"TOTAL-COUNT comparison with paper Table 6 total = {TABLE6_TOTAL:,}"
        " (totals only, no distributions)"
    )
    comparison: dict[str, Any] = {}
    for label, total in sets.items():
        assert total is not None
        diff = total - TABLE6_TOTAL
        comparison[label] = {
            "rows": total,
            "minus_table6_total": diff,
            "ratio_to_table6_total": round(total / TABLE6_TOTAL, 6),
            "equals_table6_total": diff == 0,
        }
        print(
            f"  {label}: {total:,}  (minus Table 6 total: {diff:+,};"
            f" ratio {total / TABLE6_TOTAL:.4f})"
        )
    page_claims: dict[str, Any] = {}
    if "raw_four_csvs_after_removing_boundary_overlaps" in sets:
        measured = sets["raw_four_csvs_after_removing_boundary_overlaps"]
        page_claims["raw_total_stated_on_page"] = PAGE_RAW_TOTAL
        page_claims["raw_lines_as_stored"] = sets["raw_four_csvs_lines_as_stored"]
        page_claims["raw_after_removing_boundary_overlaps"] = measured
        page_claims["equals_page_after_removing_overlaps"] = measured == PAGE_RAW_TOTAL
        print(
            f"  official page states {PAGE_RAW_TOTAL:,}; lines as stored "
            f"{sets['raw_four_csvs_lines_as_stored']:,};"
            f" after removing boundary overlaps {measured:,}"
        )

    exit_code = 1 if failures else (2 if mismatch else 0)
    sidecar = {
        "script": "docs/evidence/unsw_nb15_integrity.py",
        "tag": "[VERIFIED-DATA]",
        "host": args.host,
        "run_at_utc": datetime.now(UTC).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "provenance_file": PROVENANCE.relative_to(ROOT).as_posix(),
        "origin_status": prov.get("origin_status"),
        "manifest_sha256": manifest_sha,
        "files": report,
        "raw_boundary_overlaps": overlaps,
        "table6_total": TABLE6_TOTAL,
        "total_count_comparison": comparison,
        "official_page_claims": page_claims,
        "recalled_mismatch": mismatch,
        "failures": failures,
        "exit_code": exit_code,
    }
    if args.write_sidecar:
        LOGS.mkdir(parents=True, exist_ok=True)
        out = LOGS / f"unsw_nb15_integrity_{args.host}_{manifest_sha[:16]}.json"
        out.write_text(json.dumps(sidecar, indent=2, sort_keys=True) + "\n")
        print(f"sidecar: {out.relative_to(ROOT)}")
    else:
        print("sidecar: not written (read-only run; pass --write-sidecar)")
    print(f"exit {exit_code} ({'all gates pass' if exit_code == 0 else 'see above'})")
    return exit_code


if __name__ == "__main__":
    sys.exit(main())
