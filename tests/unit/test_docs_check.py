"""docs_check: claim verification, number scan, links, paths, privacy and LaTeX checks (DEV-37)."""

from __future__ import annotations

import csv
import json
from pathlib import Path

from apt_ids.bench import docs_check as dc


def claim(snippet: str, rule: str = "contains", **kw: str) -> dc.Claim:
    base = {"doc": "d.md", "tag": "t", "source": "src.txt", "key": "", "expected": ""}
    base.update(kw)
    return dc.Claim(
        base["doc"], snippet, base["tag"], base["source"], rule, base["key"], base["expected"]
    )


# ------------------------------------------------------------------------------ claims
def test_contains_rule(tmp_path: Path) -> None:
    (tmp_path / "src.txt").write_text("the share was .5000 in all 50 runs", "utf-8")
    assert dc.verify_claim(tmp_path, claim("50 runs", expected="all 50 runs")) is None
    why = dc.verify_claim(tmp_path, claim("51 runs", expected="all 51 runs"))
    assert why is not None and "does not contain" in why


def test_csv_rule_compares_at_the_written_precision(tmp_path: Path) -> None:
    with (tmp_path / "src.txt").open("w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["dataset", "model", "mean"])
        w.writerow(["a", "knn", "0.98765432"])
    ok = claim("98.77", "csv", key="dataset=a;model=knn|mean", expected="0.9877")
    assert dc.verify_claim(tmp_path, ok) is None
    wrong = claim("98.7", "csv", key="dataset=a;model=knn|mean", expected="0.9870")
    assert "expected" in (dc.verify_claim(tmp_path, wrong) or "")
    nothing = claim("x", "csv", key="dataset=zzz|mean", expected="1")
    assert "no row matches" in (dc.verify_claim(tmp_path, nothing) or "")
    nocol = claim("x", "csv", key="dataset=a|nope", expected="1")
    assert "no column" in (dc.verify_claim(tmp_path, nocol) or "")


def test_json_rule_and_rejections(tmp_path: Path) -> None:
    (tmp_path / "src.txt").write_text(json.dumps({"env": {"python": "3.12.15"}, "xs": [1, 2.5]}))
    assert (
        dc.verify_claim(tmp_path, claim("p", "json", key="env.python", expected="3.12.15")) is None
    )
    assert dc.verify_claim(tmp_path, claim("p", "json", key="xs.1", expected="2.5")) is None
    assert "expected" in (
        dc.verify_claim(tmp_path, claim("p", "json", key="env.python", expected="3.11")) or ""
    )
    assert "not found" in (
        dc.verify_claim(tmp_path, claim("p", "json", key="env.nope", expected="1")) or ""
    )
    assert "unknown rule" in (dc.verify_claim(tmp_path, claim("p", "magic")) or "")
    assert "missing" in (
        dc.verify_claim(tmp_path, claim("p", source="gone.txt", expected="x")) or ""
    )
    assert dc.verify_claim(tmp_path, claim("p", "none")) is None  # reported elsewhere as unchecked


# ------------------------------------------------------------------------ number scanning
def tokens(text: str, claims: list[dc.Claim] | None = None, *, latex: bool = False) -> list[str]:
    return [t for t, _ in dc.scan_numbers(text, claims or [], latex=latex)]


def test_small_integers_years_and_one_half_are_exempt() -> None:
    assert tokens("3 seeds, 15 units, 20 folds; the year 2026; a share of .5 or 0.5") == []


def test_other_numbers_are_flagged_with_their_form() -> None:
    assert tokens("accuracy 98.91 and 12,345 rows, 87%, .463, 0.0059, 4096") == [
        "98.91",
        "12,345",
        "87%",
        ".463",
        "0.0059",
        "4096",
    ]


def test_registered_snippet_covers_every_occurrence() -> None:
    text = "the split is 70:30 here and 70:30 there, but 71:29 is not covered"
    assert tokens(text, [claim("70:30")]) == ["71", "29"]


def test_generated_blocks_code_links_and_identifiers_are_exempt() -> None:
    text = (
        "Intro DEV-37, F5, Q4, M7b and 2b and `scripts/run_x2.py` and `results/a_123.csv`.\n"
        "<!-- GEN:figures -->\n| 98.91 |\n<!-- /GEN:figures -->\n"
        "See [the file](docs/file_12345.md#x) and https://example.org/9999 and section 5.1,\n"
        "sessions 06, 07 and 08, DOI 10.1002/cpe.7865.\n```\npython x.py --n 4096\n```\n"
    )
    assert tokens(text) == []
    assert tokens("a `0.90` threshold") == ["0.90"]  # a pure number in a code span is still a claim


def test_latex_options_and_comments_are_exempt() -> None:
    tex = (
        "\\documentclass[11pt]{article}\n% a comment with 99.99\n"
        "\\includegraphics[width=0.85\\textwidth]{fig07_x.png}\nTable~3 and Section~3.2, 95.5.\n"
    )
    assert tokens(tex, latex=True) == ["95.5"]


# ----------------------------------------------------------------------- links and paths
def test_slug_and_anchor_rules_match_github() -> None:
    assert (
        dc.github_slug("F2 - the CNN / ANN rows; two Eq. 4 errors")
        == "f2---the-cnn--ann-rows-two-eq-4-errors"
    )
    assert dc.github_slug("(e) `Dst Port` / `Destination Port`") == "e-dst-port--destination-port"
    assert dc.anchors_of("# A\n## B\n## B\n```\n# not\n```\n") == {"a", "b", "b-1"}


def test_links_anchors_and_code_paths(tmp_path: Path) -> None:
    (tmp_path / "docs").mkdir()
    (tmp_path / "docs" / "other.md").write_text("# Title\n## Part two\n", "utf-8")
    (tmp_path / "docs" / "f.csv").write_text("x\n", "utf-8")
    text = (
        "[ok](other.md#part-two) [anchor](other.md#nope) [gone](missing.md) [web](https://a.b/c)\n"
        "`docs/f.csv` `docs/none.csv` `docs/*.csv` `a.b` `scripts/<name>.py`\n"
    )
    issues, n = dc.check_links(tmp_path, "docs/x.md", text)
    assert n == 3
    assert {i.kind for i in issues} == {"anchor", "link"}
    path_issues, n_paths = dc.check_code_paths(tmp_path, "docs/x.md", text)
    assert [i.message for i in path_issues] == ["named path does not exist: docs/none.csv"]
    assert n_paths == 2


def test_privacy_flags_addresses_tokens_and_home_paths() -> None:
    bad = (
        "mail a.b@univ.edu; https://x-my.sharepoint.com/:f:/g/p/abc?e=AbCd12; "
        "see /home2/someone/data and /Users/someone/x"
    )
    kinds = {i.message.split(":")[0] for i in dc.check_privacy("d.md", bad)}
    assert kinds == {"e-mail address", "tokenised share URL", "URL token", "home-directory path"}
    assert dc.check_privacy("d.md", "clean text, ~/apt-ids-data/x and noreply") == []


# ------------------------------------------------------------------------------ LaTeX
def make_report(tmp_path: Path, **overrides: str) -> Path:
    rep = tmp_path / "docs" / "report"
    (rep / "sections").mkdir(parents=True)
    files = {
        "main.tex": "\\graphicspath{{../figs/}}\n\\begin{document}\n\\input{sections/a}\n"
        "\\bibliography{references}\n\\end{document}\n",
        "sections/a.tex": "Text \\cite{k1} Table~\\ref{tab:x}.\n\\includegraphics{f.png}\n"
        "\\begin{table}\\label{tab:x}\\end{table}\n",
        "references.bib": "@article{k1,\n  title={t}\n}\n",
    }
    files.update(overrides)
    for name, body in files.items():
        (rep / name).write_text(body, "utf-8")
    (tmp_path / "docs" / "figs").mkdir(exist_ok=True)
    (tmp_path / "docs" / "figs" / "f.png").write_bytes(b"x")
    return rep


def test_latex_skeleton_that_resolves_passes(tmp_path: Path) -> None:
    assert dc.check_latex(tmp_path, make_report(tmp_path)) == []


def test_latex_detects_missing_inputs_keys_labels_and_imbalance(tmp_path: Path) -> None:
    rep = make_report(
        tmp_path,
        **{
            "sections/a.tex": "\\cite{nope} \\ref{tab:none} \\input{sections/gone}\n"
            "\\includegraphics{gone.png} {unclosed \\begin{figure}\n"
        },
    )
    messages = " | ".join(i.message for i in dc.check_latex(tmp_path, rep))
    for needle in (
        "not in references.bib: nope",
        "label not defined: tab:none",
        "\\input target missing",
        "includegraphics target missing",
        "unbalanced braces",
        "begin/\\end mismatch",
    ):
        assert needle in messages


# --------------------------------------------------------------------------------- driver
def test_run_all_end_to_end_on_a_small_repo(tmp_path: Path) -> None:
    (tmp_path / "results" / "figures").mkdir(parents=True)
    (tmp_path / "results" / "figures" / "fig03_a.png").write_bytes(b"x")
    (tmp_path / "docs").mkdir()
    (tmp_path / "scripts").mkdir()
    (tmp_path / "scripts" / "build_docs.py").write_text("", "utf-8")  # named in every block header
    (tmp_path / "docs" / "src.txt").write_text("seen 4096 times", "utf-8")
    with (tmp_path / "docs" / "doc_claims.csv").open("w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["doc", "snippet", "tag", "source", "rule", "key", "expected"])
        w.writerow(["d.md", "4096 times", "t", "docs/src.txt", "contains", "", "4096 times"])
        w.writerow(["d.md", "7.5", "t", "docs/src.txt", "none", "", ""])
    doc = tmp_path / "d.md"
    from apt_ids.bench.docs_blocks import replace_blocks

    body = "Seen 4096 times and a value 7.5.\n\n<!-- GEN:figures -->\n<!-- /GEN:figures -->\n"
    doc.write_text(replace_blocks(body, tmp_path), "utf-8")
    rep = dc.run_all(tmp_path, ("d.md",))
    assert rep.ok, [str(i) for i in rep.issues]
    assert rep.n_blocks == 1 and rep.n_claims == 2 and len(rep.unchecked_claims) == 1
    # now break things: an extra number and a stale block; then a snippet that left the text
    doc.write_text(doc.read_text("utf-8").replace("Seen", "Saw 9999 and seen") + "x", "utf-8")
    (tmp_path / "results" / "figures" / "fig04_b.png").write_bytes(b"x")
    rep2 = dc.run_all(tmp_path, ("d.md",))
    kinds = sorted(i.kind for i in rep2.issues)
    assert kinds == ["block", "untraced"]
    doc.write_text("no numbers here\n", "utf-8")
    kinds3 = sorted(i.kind for i in dc.run_all(tmp_path, ("d.md",)).issues)
    assert kinds3 == ["claim", "claim"]


def test_missing_document_is_an_issue(tmp_path: Path) -> None:
    rep = dc.run_all(tmp_path, ("nope.md",))
    assert [i.kind for i in rep.issues] == ["missing"]
