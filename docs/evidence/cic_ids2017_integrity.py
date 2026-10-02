#!/usr/bin/env python3
"""Check the acquired CIC-IDS2017 MachineLearningCSV files against their provenance record (stdlib
only).

Reads docs/evidence/provenance/cic_ids2017.json. Checks, for the archive and for each of the eight
daily CSVs: existence, size and SHA-256 against the record. For every CSV it checks structure with a
quote-aware parse (csv module): a header record, the same column count on every record, the physical
line count, and the observed text encoding (UTF-8 first; on failure the file and byte offset of the
first undecodable byte are recorded and cp1252, then latin-1, is tried -- nothing is repaired).
Header names are recorded exactly as stored, with the names that carry leading/trailing spaces
listed.

The total number of data rows is compared with the RECALLED 2,830,743 (informational: a mismatch is
a finding, exit code 2 is NOT used for it). Label and class distributions are deliberately NOT
computed here: that belongs to the next session's pre-registered checks.

Read-only by default: a plain run writes nothing. With --write-sidecar it writes
results/logs/cic_ids2017_integrity_<first 16 hex of the manifest sha256>.json. Tag: [VERIFIED-DATA].

Exit codes: 0 = all gates pass; 1 = a hash/structure gate failed.
Run: python docs/evidence/cic_ids2017_integrity.py [--base DIR] [--write-sidecar]
"""

from __future__ import annotations

import argparse
import csv
import hashlib
import json
import sys
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[2]
PROVENANCE = ROOT / "docs" / "evidence" / "provenance" / "cic_ids2017.json"
LOGS = ROOT / "results" / "logs"

RECALLED_TOTAL_ROWS = 2_830_743  # [RECALLED] data rows over the eight CSVs, header lines excluded
BOM = b"\xef\xbb\xbf"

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


def detect_encoding(path: Path) -> dict[str, Any]:
    """Try UTF-8 incrementally; on failure record the byte offset and the fallback that decodes."""
    import codecs

    dec = codecs.getincrementaldecoder("utf-8")()
    offset = 0
    try:
        with path.open("rb") as fh:
            for block in iter(lambda: fh.read(1 << 20), b""):
                dec.decode(block)
                offset += len(block)
        dec.decode(b"", final=True)
        return {"utf8": True, "first_bad_byte_offset": None, "fallback": None}
    except UnicodeDecodeError as exc:
        bad = (
            offset + exc.start
        )  # exc.start is relative to the block (a split multibyte tail is tolerated)
        raw = path.read_bytes()
        try:
            raw.decode("utf-8")
            return {"utf8": True, "first_bad_byte_offset": None, "fallback": None}
        except UnicodeDecodeError as exc2:
            bad = exc2.start
        fallback = None
        for enc in ("cp1252", "latin-1"):
            try:
                raw.decode(enc)
                fallback = enc
                break
            except UnicodeDecodeError:
                continue
        return {"utf8": False, "first_bad_byte_offset": bad, "fallback": fallback}


def scan_csv(path: Path, encoding: str) -> dict[str, Any]:
    n_lines = 0
    crlf = 0
    with path.open("rb") as fh:
        head = fh.read(3)
        bom = head == BOM
        fh.seek(0)
        for raw in fh:
            n_lines += 1
            crlf += raw.endswith(b"\r\n")
    widths: dict[int, int] = {}
    records = 0
    header: list[str] = []
    with path.open("r", encoding=encoding, newline="") as fh:
        if bom:
            fh.read(1)
        for rec in csv.reader(fh):
            records += 1
            if records == 1:
                header = rec
            widths[len(rec)] = widths.get(len(rec), 0) + 1
    spaced = [h for h in header if h != h.strip()]
    return {
        "physical_lines": n_lines,
        "csv_records_incl_header": records,
        "data_rows": records - 1,
        "bom": bom,
        "crlf_lines": crlf,
        "header_fields": len(header),
        "record_width_counts": {str(k): v for k, v in sorted(widths.items())},
        "header": header,
        "header_names_with_leading_or_trailing_space": spaced,
        "header_first_field_is_text": bool(header)
        and not header[0].strip().replace(".", "").isdigit(),
    }


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument(
        "--base", default=None, help="directory holding the extracted data (default: from record)"
    )
    ap.add_argument(
        "--write-sidecar",
        action="store_true",
        help="also write the sidecar under results/logs/ (default: read-only)",
    )
    args = ap.parse_args()

    prov = json.loads(PROVENANCE.read_text())
    base = Path(args.base).expanduser() if args.base else ROOT / prov["accepted_set"]["directory"]
    print(f"CIC-IDS2017 integrity -- base {base}")

    manifest: list[str] = []
    arc = prov["archive"]
    arc_path = base / "_source" / arc["name"]
    print(arc["name"])
    arc_entry: dict[str, Any] = {"recorded_sha256": arc["sha256"], "recorded_size": arc["size"]}
    if check("archive exists", arc_path.is_file()):
        size, digest = arc_path.stat().st_size, sha256_of(arc_path)
        arc_entry.update(size=size, sha256=digest)
        manifest.append(f"{arc['name']}:{digest}")
        check("size matches record", size == arc["size"], str(size))
        check("sha256 matches record", digest == arc["sha256"], digest)

    report: dict[str, Any] = {}
    total_rows = 0
    all_rows_counted = True
    headers: dict[str, list[str]] = {}
    for rec in sorted(prov["accepted_set"]["files"], key=lambda r: r["name"]):
        name = rec["name"]
        path = base / rec["relpath"]
        print(name)
        entry: dict[str, Any] = {"recorded_sha256": rec["sha256"], "recorded_size": rec["size"]}
        report[name] = entry
        if not check("exists", path.is_file()):
            all_rows_counted = False
            continue
        size, digest = path.stat().st_size, sha256_of(path)
        entry.update(size=size, sha256=digest)
        manifest.append(f"{name}:{digest}")
        check("size matches record", size == rec["size"], str(size))
        check("sha256 matches record", digest == rec["sha256"], digest)
        enc = detect_encoding(path)
        entry["encoding"] = enc
        used = "utf-8" if enc["utf8"] else (enc["fallback"] or "latin-1")
        print(
            f"       encoding: utf-8 ok={enc['utf8']}"
            + (
                ""
                if enc["utf8"]
                else f" first bad byte offset {enc['first_bad_byte_offset']},"
                f" decodes as {enc['fallback']}"
            )
        )
        st = scan_csv(path, used)
        entry["structure"] = st
        headers[name] = st["header"]
        check(
            "header record present (first field is text)",
            st["header_first_field_is_text"],
            repr(st["header"][:1]),
        )
        check(
            "same column count on every record",
            len(st["record_width_counts"]) == 1,
            f"widths={st['record_width_counts']}",
        )
        check(
            "line count matches record",
            st["physical_lines"] == rec["lines"],
            str(st["physical_lines"]),
        )
        print(
            f"       physical_lines={st['physical_lines']}"
            f"  csv_records={st['csv_records_incl_header']}"
            f"  columns={st['header_fields']}  bom={st['bom']}  crlf_lines={st['crlf_lines']}"
            "  header names with edge spaces="
            f"{len(st['header_names_with_leading_or_trailing_space'])}"
        )
        total_rows += st["data_rows"]

    distinct_headers = {tuple(h) for h in headers.values()}
    same_header = len(distinct_headers) <= 1
    print(f"header identical across files: {same_header} ({len(distinct_headers)} distinct)")
    check("all eight files share one header", same_header)

    manifest.sort()
    manifest_sha = hashlib.sha256("\n".join(manifest).encode()).hexdigest()

    recalled: dict[str, Any] = {"recalled_total_data_rows": RECALLED_TOTAL_ROWS}
    if all_rows_counted:
        recalled.update(
            measured_total_data_rows=total_rows,
            difference=total_rows - RECALLED_TOTAL_ROWS,
            equal=total_rows == RECALLED_TOTAL_ROWS,
        )
        print(
            f"total data rows {total_rows:,} vs RECALLED {RECALLED_TOTAL_ROWS:,}: "
            + (
                "equal"
                if total_rows == RECALLED_TOTAL_ROWS
                else "DIFFERENT (finding, informational)"
            )
        )

    exit_code = 1 if failures else 0
    sidecar = {
        "script": "docs/evidence/cic_ids2017_integrity.py",
        "tag": "[VERIFIED-DATA]",
        "run_at_utc": datetime.now(UTC).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "provenance_file": PROVENANCE.relative_to(ROOT).as_posix(),
        "origin_status": prov.get("origin_status"),
        "manifest_sha256": manifest_sha,
        "archive": arc_entry,
        "files": report,
        "header_identical_across_files": same_header,
        "recalled_comparison": recalled,
        "failures": failures,
        "exit_code": exit_code,
    }
    if args.write_sidecar:
        LOGS.mkdir(parents=True, exist_ok=True)
        out = LOGS / f"cic_ids2017_integrity_{manifest_sha[:16]}.json"
        out.write_text(json.dumps(sidecar, indent=2, sort_keys=True) + "\n")
        print(f"sidecar: {out.relative_to(ROOT)}")
    else:
        print("sidecar: not written (read-only run; pass --write-sidecar)")
    print(f"exit {exit_code} ({'all gates pass' if exit_code == 0 else 'see above'})")
    return exit_code


if __name__ == "__main__":
    sys.exit(main())
