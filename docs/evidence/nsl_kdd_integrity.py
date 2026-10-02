#!/usr/bin/env python3
"""Check the acquired NSL-KDD files against their provenance record (stdlib only).

Reads docs/evidence/provenance/nsl_kdd.json. For every accepted file it checks existence, size
and SHA-256 against the record. For every KDD*.txt it checks structure (no header line, exactly
43 comma-separated fields, field 42 non-empty, field 43 an integer) and records the line count
and the min/max of field 43 (informational). Line counts are compared with the RECALLED counts
(DEV-16); class distributions are NOT computed here -- that belongs to the M2a checks.

Read-only by default: a plain run only checks, prints the verdict and sets the exit code; it
writes nothing. With --write-sidecar it also writes
results/logs/nsl_kdd_integrity_<first 16 hex of sha256 of the sorted "relpath:sha256"
manifest>.json. Tag: [VERIFIED-DATA].

Exit codes: 0 = all gates pass; 1 = a hash/structure gate failed (bad copy or bug);
2 = hashes and structure pass but a recalled line count differs (a FINDING: the recall is the
suspect, not the data -- see recalled_mismatch in the sidecar).
Run: python docs/evidence/nsl_kdd_integrity.py [--write-sidecar]
"""

from __future__ import annotations

import argparse
import hashlib
import json
import sys
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[2]
PROVENANCE = ROOT / "docs" / "evidence" / "provenance" / "nsl_kdd.json"
LOGS = ROOT / "results" / "logs"

N_FIELDS = 43  # 41 features + label + difficulty
# [RECALLED] line counts (DEV-16). The first two gate exit code 2; the others are informational.
RECALLED_GATING = {"KDDTrain+.txt": 125_973, "KDDTest+.txt": 22_544}
RECALLED_INFO = {"KDDTrain+_20Percent.txt": 25_192, "KDDTest-21.txt": 11_850}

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


def structure(path: Path) -> dict[str, Any]:
    """Line-by-line structural scan of one KDD*.txt file."""
    n = 0
    bad_fields = 0
    empty_label = 0
    non_int_difficulty = 0
    crlf = 0
    d_min: int | None = None
    d_max: int | None = None
    first_field_of_first_line = ""
    with path.open("rb") as fh:
        for raw in fh:
            if raw.endswith(b"\r\n"):
                crlf += 1
            parts = raw.rstrip(b"\r\n").decode("ascii").split(",")
            if n == 0:
                first_field_of_first_line = parts[0]
            n += 1
            if len(parts) != N_FIELDS:
                bad_fields += 1
                continue
            if not parts[41].strip():
                empty_label += 1
            try:
                d = int(parts[42])
            except ValueError:
                non_int_difficulty += 1
                continue
            d_min = d if d_min is None else min(d_min, d)
            d_max = d if d_max is None else max(d_max, d)
    try:
        float(first_field_of_first_line)
        header_free = True
    except ValueError:
        header_free = False
    return {
        "lines": n,
        "header_free": header_free,
        "lines_not_43_fields": bad_fields,
        "empty_field_42": empty_label,
        "non_integer_field_43": non_int_difficulty,
        "crlf_lines": crlf,
        "field_43_min": d_min,
        "field_43_max": d_max,
    }


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument(
        "--write-sidecar",
        action="store_true",
        help="also write results/logs/nsl_kdd_integrity_<manifest>.json (default: read-only)",
    )
    args = ap.parse_args()

    prov = json.loads(PROVENANCE.read_text())
    accepted: list[dict[str, Any]] = prov["accepted_set"]["files"]
    base = ROOT / prov["accepted_set"]["directory"]
    print(f"NSL-KDD integrity -- {len(accepted)} accepted files under {base.relative_to(ROOT)}")

    report: dict[str, Any] = {}
    manifest: list[str] = []
    for rec in sorted(accepted, key=lambda r: r["name"]):
        name = rec["name"]
        path = base / name
        print(f"{name}")
        entry: dict[str, Any] = {"recorded_sha256": rec["sha256"], "recorded_size": rec["size"]}
        report[name] = entry
        if not check("exists", path.is_file()):
            continue
        size = path.stat().st_size
        digest = sha256_of(path)
        entry.update(size=size, sha256=digest)
        manifest.append(f"{path.relative_to(ROOT).as_posix()}:{digest}")
        check("size matches record", size == rec["size"], f"{size}")
        check("sha256 matches record", digest == rec["sha256"], digest)
        if name.startswith("KDD") and name.endswith(".txt"):
            st = structure(path)
            entry["structure"] = st
            check("no header line (first field numeric)", st["header_free"])
            check(
                f"every line has exactly {N_FIELDS} fields",
                st["lines_not_43_fields"] == 0,
                f"bad={st['lines_not_43_fields']}",
            )
            check("field 42 (label) non-empty on every line", st["empty_field_42"] == 0)
            check(
                "field 43 (difficulty) is an integer on every line", st["non_integer_field_43"] == 0
            )
            print(
                f"       lines={st['lines']}"
                f"  field43 min/max={st['field_43_min']}/{st['field_43_max']}"
                f"  crlf_lines={st['crlf_lines']}  (informational)"
            )

    manifest.sort()
    manifest_sha = hashlib.sha256("\n".join(manifest).encode()).hexdigest()

    mismatch: dict[str, dict[str, int]] = {}
    print("line counts vs RECALLED (DEV-16)")
    for name, recalled in {**RECALLED_GATING, **RECALLED_INFO}.items():
        st = report.get(name, {}).get("structure")
        if st is None:
            check(f"{name} present for line-count comparison", False)
            continue
        same = st["lines"] == recalled
        gating = name in RECALLED_GATING
        print(
            f"  [{'ok' if same else 'DIFF'}] {name}: measured {st['lines']} vs recalled {recalled}"
            f"{'' if gating else '  (informational)'}"
        )
        if not same and gating:
            mismatch[name] = {"measured": st["lines"], "recalled": recalled}

    exit_code = 1 if failures else (2 if mismatch else 0)
    sidecar = {
        "script": "docs/evidence/nsl_kdd_integrity.py",
        "tag": "[VERIFIED-DATA]",
        "run_at_utc": datetime.now(UTC).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "provenance_file": PROVENANCE.relative_to(ROOT).as_posix(),
        "origin_status": prov.get("origin_status"),
        "manifest_sha256": manifest_sha,
        "files": report,
        "recalled_mismatch": mismatch,
        "failures": failures,
        "exit_code": exit_code,
    }
    if args.write_sidecar:
        LOGS.mkdir(parents=True, exist_ok=True)
        out = LOGS / f"nsl_kdd_integrity_{manifest_sha[:16]}.json"
        out.write_text(json.dumps(sidecar, indent=2, sort_keys=True) + "\n")
        print(f"sidecar: {out.relative_to(ROOT)}")
    else:
        print("sidecar: not written (read-only run; pass --write-sidecar)")
    print(f"exit {exit_code} ({'all gates pass' if exit_code == 0 else 'see above'})")
    return exit_code


if __name__ == "__main__":
    sys.exit(main())
