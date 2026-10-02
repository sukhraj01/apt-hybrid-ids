#!/usr/bin/env python3
"""Check the acquired CSE-CIC-IDS2018 processed CSVs against their provenance record (stdlib only).

Reads docs/evidence/provenance/cse_cic_ids2018.json. For each of the ten daily CSVs it checks
existence, size and SHA-256 against the record, and recomputes the S3 multipart ETag (MD5 of the
concatenated per-part MD5 digests, "-N" suffix) with the part size recorded in the provenance file;
a plain MD5 does not exist for these objects, so that composite is the independent cross-check
against the bucket listing. Structure is read with a quote-aware csv pass: the header record, the
width (column count) of every record with the line numbers of those that differ from the header,
the data lines equal to the header line (repeated header lines; line numbers kept), the physical
line count, the observed text encoding (UTF-8 first; on failure the byte offset of the first
undecodable byte is recorded and cp1252, then latin-1, is tried -- nothing is repaired), and the
shape of the first and last data row's timestamp (digits replaced by 'd'). Across files it records
the distinct headers, which files carry which, and the columns that are not common to all files.

Total data rows are compared with the figure in docs/PAPER_NOTES.md (16,233,002, sum of the paper's
Table 2, and the paper's own stated 16,228,322): informational; a difference is a finding, not a
failed gate. Label and class distributions are deliberately NOT computed here: that belongs to the
next session.

Streaming only: one pass reads binary blocks (hash, parts, lines, encoding), one pass the csv
reader; no file is ever loaded whole. Compatible with Python 3.9 (ada).

Read-only by default: a plain run writes nothing. With --write-sidecar it writes
results/logs/cse_cic_ids2018_integrity_<host>_<first 16 hex of the manifest sha256>.json. Tag:
[VERIFIED-DATA].

Exit codes: 0 = all gates pass; 1 = a hash / ETag / structure gate failed (header variants and
row-total differences are findings, never gates).
Run: python docs/evidence/cse_cic_ids2018_integrity.py [--host mac|ada] [--base DIR]
     [--provenance FILE] [--write-sidecar]
"""

from __future__ import annotations

import argparse
import codecs
import csv
import hashlib
import json
import sys
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[2]
PROVENANCE = ROOT / "docs" / "evidence" / "provenance" / "cse_cic_ids2018.json"
LOGS = ROOT / "results" / "logs"

DOC_TOTAL_ROWS_TABLE2_SUM = (
    16_233_002  # docs/PAPER_NOTES.md: sum of the ten per-day counts in the paper's Table 2
)
DOC_TOTAL_ROWS_PAPER_STATED = 16_228_322  # the total the paper itself states
BOM = b"\xef\xbb\xbf"
KEEP = 20  # how many line numbers to keep per irregularity list

csv.field_size_limit(1 << 24)
failures: list[str] = []


def check(label: str, ok: bool, detail: str = "") -> bool:
    print("  [{}] {}".format("ok" if ok else "FAIL", label) + ("  " + detail if detail else ""))
    if not ok:
        failures.append((label + " " + detail).strip())
    return ok


def binary_pass(path: Path, part_size: int) -> dict[str, Any]:
    """One streaming pass: SHA-256, multipart-ETag MD5s, line/CRLF counts, BOM, incremental UTF-8
    decode."""
    sha = hashlib.sha256()
    part_md5s: list[bytes] = []
    part = hashlib.md5()
    part_fill = 0
    lines = crlf = 0
    last_byte = b""
    dec = codecs.getincrementaldecoder("utf-8")()
    utf8_ok, bad_offset, offset = True, None, 0
    bom = False
    with path.open("rb") as fh:
        first = True
        for block in iter(lambda: fh.read(1 << 20), b""):
            if first:
                bom = block[:3] == BOM
                first = False
            sha.update(block)
            pos = 0
            while pos < len(block):  # split the block on part boundaries
                take = min(len(block) - pos, part_size - part_fill)
                part.update(block[pos : pos + take])
                part_fill += take
                pos += take
                if part_fill == part_size:
                    part_md5s.append(part.digest())
                    part, part_fill = hashlib.md5(), 0
            lines += block.count(b"\n")
            crlf += block.count(
                b"\r\n"
            )  # a CRLF split over two blocks is missed; checked via last_byte below
            if last_byte == b"\r" and block[:1] == b"\n":
                crlf += 1
            last_byte = block[-1:]
            if utf8_ok:
                try:
                    dec.decode(block)
                except UnicodeDecodeError as exc:
                    utf8_ok, bad_offset = (
                        False,
                        offset + exc.start,
                    )  # approximate if a multibyte tail is split
            offset += len(block)
    if part_fill:
        part_md5s.append(part.digest())
    if utf8_ok:
        try:
            dec.decode(b"", final=True)
        except UnicodeDecodeError:
            utf8_ok, bad_offset = False, offset
    if last_byte not in (b"\n", b""):
        lines += 1  # final line without a trailing newline
    composite = (
        hashlib.md5(b"".join(part_md5s)).hexdigest() + "-" + str(len(part_md5s))
        if len(part_md5s) > 1
        else (part_md5s[0].hex() if part_md5s else hashlib.md5(b"").hexdigest())
    )
    return {
        "sha256": sha.hexdigest(),
        "multipart_etag_recomputed": composite,
        "n_parts": len(part_md5s),
        "physical_lines": lines,
        "crlf_lines": crlf,
        "bom": bom,
        "utf8": utf8_ok,
        "first_bad_byte_offset": bad_offset,
    }


def fallback_encoding(path: Path) -> str | None:
    """Streamed: the first of cp1252 / latin-1 that decodes the whole file."""
    for enc in ("cp1252", "latin-1"):
        dec = codecs.getincrementaldecoder(enc)()
        try:
            with path.open("rb") as fh:
                for block in iter(lambda: fh.read(1 << 20), b""):
                    dec.decode(block)
            return enc
        except UnicodeDecodeError:
            continue
    return None


def shape(value: str) -> str:
    return "".join("d" if ch.isdigit() else ch for ch in value)


def csv_pass(path: Path, encoding: str, bom: bool) -> dict[str, Any]:
    widths: dict[int, int] = {}
    odd_rows: list[dict[str, int]] = []  # records whose width differs from the header's
    n_odd = 0
    repeated: list[int] = []
    n_repeated = 0
    header: list[str] = []
    ts_idx: int | None = None
    first_ts = last_ts = None
    records = 0
    with path.open("r", encoding=encoding, newline="") as fh:
        if bom:
            fh.read(1)
        reader = csv.reader(fh)
        for rec in reader:
            records += 1
            if records == 1:
                header = rec
                for i, h in enumerate(header):
                    if h.strip().lower() == "timestamp":
                        ts_idx = i
                        break
                widths[len(rec)] = 1
                continue
            widths[len(rec)] = widths.get(len(rec), 0) + 1
            if rec == header:
                n_repeated += 1
                if len(repeated) < KEEP:
                    repeated.append(reader.line_num)
                continue
            if len(rec) != len(header):
                n_odd += 1
                if len(odd_rows) < KEEP:
                    odd_rows.append({"line": reader.line_num, "width": len(rec)})
                continue
            if ts_idx is not None:
                if first_ts is None:
                    first_ts = rec[ts_idx]
                last_ts = rec[ts_idx]
    return {
        "csv_records_incl_header": records,
        "header": header,
        "header_fields": len(header),
        "record_width_counts": {str(k): v for k, v in sorted(widths.items())},
        "rows_with_width_different_from_header": n_odd,
        "rows_with_different_width_first_lines": odd_rows,
        "repeated_header_lines": n_repeated,
        "repeated_header_first_line_numbers": repeated,
        "data_rows_excl_header_and_repeated_headers": records - 1 - n_repeated,
        "timestamp_column_index": ts_idx,
        "first_data_timestamp": first_ts,
        "first_data_timestamp_shape": shape(first_ts) if first_ts else None,
        "last_data_timestamp": last_ts,
        "last_data_timestamp_shape": shape(last_ts) if last_ts else None,
        "header_names_with_leading_or_trailing_space": [h for h in header if h != h.strip()],
    }


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--host", choices=["mac", "ada"], default="mac")
    ap.add_argument("--base", default=None, help="directory holding the ten CSVs on this host")
    ap.add_argument("--provenance", default=None, help="provenance JSON (default: the repo copy)")
    ap.add_argument(
        "--write-sidecar",
        action="store_true",
        help="also write the sidecar under results/logs/ (default: read-only)",
    )
    args = ap.parse_args()

    prov = json.loads(
        Path(args.provenance).read_text() if args.provenance else PROVENANCE.read_text()
    )
    if args.base:
        base = Path(args.base).expanduser()
    elif args.host == "mac":
        base = ROOT / prov["accepted_set"]["directory_mac"]
    else:
        base = Path(prov["accepted_set"]["directory_ada"]).expanduser()
    part_size = prov["s3"]["multipart_part_size_bytes"]
    files = sorted(prov["accepted_set"]["files"], key=lambda r: r["name"])
    print(f"CSE-CIC-IDS2018 integrity [{args.host}] -- {len(files)} files, base {base}")

    report: dict[str, Any] = {}
    manifest: list[str] = []
    headers: dict[str, list[str]] = {}
    total_records = total_data = total_repeated = 0
    all_counted = True
    for rec in files:
        name = rec["name"]
        path = base / name
        print(name)
        entry: dict[str, Any] = {
            "recorded_sha256": rec["sha256"],
            "recorded_size": rec["size"],
            "recorded_etag": rec["s3_etag"],
        }
        report[name] = entry
        if not check("exists", path.is_file()):
            all_counted = False
            continue
        size = path.stat().st_size
        bp = binary_pass(path, part_size)
        entry.update(size=size, **bp)
        manifest.append("{}:{}".format(name, bp["sha256"]))
        check("size matches record (= bucket listing)", size == rec["size"], str(size))
        check("sha256 matches record", bp["sha256"] == rec["sha256"], bp["sha256"])
        check(
            "recomputed multipart ETag equals bucket ETag",
            bp["multipart_etag_recomputed"] == rec["s3_etag"],
            bp["multipart_etag_recomputed"],
        )
        check(
            "physical line count matches record",
            bp["physical_lines"] == rec["lines"],
            str(bp["physical_lines"]),
        )
        enc = "utf-8"
        if not bp["utf8"]:
            enc = fallback_encoding(path) or "latin-1"
        entry["encoding_used"] = enc
        print(
            "       encoding: utf-8 ok={}".format(bp["utf8"])
            + (
                ""
                if bp["utf8"]
                else " first bad byte offset {}, decodes as {}".format(
                    bp["first_bad_byte_offset"], enc
                )
            )
            + "  bom={}  crlf_lines={}".format(bp["bom"], bp["crlf_lines"])
        )
        st = csv_pass(path, enc, bp["bom"])
        entry["structure"] = st
        headers[name] = st["header"]
        check(
            "header record present (first field is text)",
            bool(st["header"]) and not st["header"][0].strip().replace(".", "").isdigit(),
            repr(st["header"][:1]),
        )
        check(
            "every record has the header's column count",
            st["rows_with_width_different_from_header"] == 0,
            "widths={} different={}".format(
                st["record_width_counts"], st["rows_with_width_different_from_header"]
            ),
        )
        check(
            "csv records equal physical lines (no multi-line fields)",
            st["csv_records_incl_header"] == bp["physical_lines"],
            "{} vs {}".format(st["csv_records_incl_header"], bp["physical_lines"]),
        )
        print(
            (
                "       lines={}  columns={}  repeated header lines={}"
                "  first ts={!r} ({})  last ts={!r} ({})"
            ).format(
                bp["physical_lines"],
                st["header_fields"],
                st["repeated_header_lines"],
                st["first_data_timestamp"],
                st["first_data_timestamp_shape"],
                st["last_data_timestamp"],
                st["last_data_timestamp_shape"],
            )
        )
        total_records += st["csv_records_incl_header"] - 1
        total_data += st["data_rows_excl_header_and_repeated_headers"]
        total_repeated += st["repeated_header_lines"]

    # across files
    by_header: dict[tuple, list[str]] = {}
    for n, h in headers.items():
        by_header.setdefault(tuple(h), []).append(n)
    variants = [
        {"columns": len(h), "files": sorted(ns), "header": list(h)}
        for h, ns in sorted(by_header.items(), key=lambda kv: -len(kv[1]))
    ]
    common = set.intersection(*[set(h) for h in headers.values()]) if headers else set()
    union = set().union(*[set(h) for h in headers.values()]) if headers else set()
    not_common = sorted(union - common)
    presence = {c: sorted(n for n, h in headers.items() if c in h) for c in not_common}
    print(f"distinct headers: {len(variants)}")
    for v in variants:
        print(
            "  {} columns in {} file(s): {}".format(
                v["columns"], len(v["files"]), ", ".join(v["files"])
            )
        )
    print("columns not common to all files: {}".format(not_common if not_common else "none"))
    print(
        f"  [info] all ten files share one header: {len(variants) <= 1}"
        f" ({len(variants)} distinct; a finding, not a gate)"
    )

    manifest.sort()
    manifest_sha = hashlib.sha256("\n".join(manifest).encode()).hexdigest()
    rows: dict[str, Any] = {
        "doc_total_table2_sum": DOC_TOTAL_ROWS_TABLE2_SUM,
        "doc_total_paper_stated": DOC_TOTAL_ROWS_PAPER_STATED,
    }
    if all_counted:
        rows.update(
            records_excl_first_header_per_file=total_records,
            repeated_header_lines=total_repeated,
            data_rows_excl_all_header_lines=total_data,
            difference_vs_table2_sum=total_data - DOC_TOTAL_ROWS_TABLE2_SUM,
            difference_vs_paper_stated=total_data - DOC_TOTAL_ROWS_PAPER_STATED,
            equal_table2_sum=total_data == DOC_TOTAL_ROWS_TABLE2_SUM,
            records_incl_repeated_headers_equal_table2_sum=total_records
            == DOC_TOTAL_ROWS_TABLE2_SUM,
        )
        print(
            f"data rows (header and repeated header lines excluded) {total_data:,};"
            f" records incl. repeated headers {total_records:,}"
        )
        print(
            "records incl. repeated headers vs docs Table 2 sum {:,}: {}".format(
                DOC_TOTAL_ROWS_TABLE2_SUM,
                "equal" if total_records == DOC_TOTAL_ROWS_TABLE2_SUM else "DIFFERENT",
            )
        )
        print(
            "vs docs {:,} (Table 2 sum): {}; vs paper-stated {:,}: {}".format(
                DOC_TOTAL_ROWS_TABLE2_SUM,
                "equal"
                if total_data == DOC_TOTAL_ROWS_TABLE2_SUM
                else f"DIFFERENT by {total_data - DOC_TOTAL_ROWS_TABLE2_SUM:+,}",
                DOC_TOTAL_ROWS_PAPER_STATED,
                "equal"
                if total_data == DOC_TOTAL_ROWS_PAPER_STATED
                else f"DIFFERENT by {total_data - DOC_TOTAL_ROWS_PAPER_STATED:+,}",
            )
        )

    exit_code = 1 if failures else 0
    sidecar = {
        "script": "docs/evidence/cse_cic_ids2018_integrity.py",
        "tag": "[VERIFIED-DATA]",
        "host": args.host,
        "run_at_utc": datetime.now(UTC).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "python": sys.version.split()[0],
        "origin_status": prov.get("origin_status"),
        "manifest_sha256": manifest_sha,
        "files": report,
        "header_variants": variants,
        "columns_not_common_to_all_files": not_common,
        "files_carrying_each_non_common_column": presence,
        "row_totals_vs_docs": rows,
        "failures": failures,
        "exit_code": exit_code,
    }
    if args.write_sidecar:
        LOGS.mkdir(parents=True, exist_ok=True)
        out = LOGS / f"cse_cic_ids2018_integrity_{args.host}_{manifest_sha[:16]}.json"
        out.write_text(json.dumps(sidecar, indent=2, sort_keys=True) + "\n")
        print(f"sidecar: {out.relative_to(ROOT) if ROOT in out.parents else out}")
    else:
        print("sidecar: not written (read-only run; pass --write-sidecar)")
    print("exit {} ({})".format(exit_code, "all gates pass" if exit_code == 0 else "see above"))
    return exit_code


if __name__ == "__main__":
    sys.exit(main())
