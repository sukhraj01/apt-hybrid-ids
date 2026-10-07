"""Checks of the write-up documents (docs/DEVIATIONS.md DEV-37 item 4).

* generated blocks equal a fresh render (``docs_blocks``);
* every hand-typed number outside a generated block is either small (a count word), a year, or
  lies inside a snippet listed in the claims registry ``docs/doc_claims.csv`` with a file pointer,
  and each registry row is re-verified against its source by a lookup rule (``contains`` /
  ``csv`` / ``json``); rows with rule ``none`` are reported as not machine-checked;
* relative Markdown links (and their ``#anchors``) resolve, and repository paths named in code spans
  exist;
* the LaTeX skeleton's ``\\input`` / ``\\includegraphics`` paths, ``\\cite`` keys and
  ``\\ref`` labels resolve, and its braces and environments balance (a syntax-level check next
  to a real compile);
* no e-mail address, tokenised share URL or home-directory path in a new document.

Implements no paper step; it is the traceability layer of the M8 documents.
"""

from __future__ import annotations

import csv
import json
import re
from dataclasses import dataclass, field
from pathlib import Path

from apt_ids.bench.docs_blocks import BLOCK_RE, BlockError, find_blocks, stale_blocks

SMALL_INT_MAX = 20
YEAR_RANGE = range(1990, 2036)
CLAIM_RULES = ("contains", "csv", "json", "none")

NUMBER_RE = re.compile(
    r"(?<![\w.])(?<![A-Za-z]-)"
    r"(?P<n>\d{1,3}(?:,\d{3})+(?:\.\d+)?|\d+(?:\.\d+)?|\.\d+)(?P<pct>%)?(?![\w])"
)
#: definitional values that need no source (one half; the balanced point)
EXEMPT_TOKENS = frozenset({"0.5", ".5"})
_PURE_NUMERIC_SPAN = re.compile(r"^[\d.,%+\-± ]+$")
_PATH_SPAN = re.compile(
    r"^[\w./-]+/[\w./-]*$|^[\w./-]+\.(?:py|md|csv|json|yaml|tex|txt|png|svg|toml|sbatch)$"
)
_EMAIL = re.compile(r"[A-Za-z0-9._-]+@[A-Za-z0-9-]+(?:\.[A-Za-z0-9-]+)+")
_PRIVACY = (
    (_EMAIL, "e-mail address"),
    (re.compile(r"sharepoint\.com/:[a-z]:/"), "tokenised share URL"),
    (re.compile(r"[?&](?:e|token|sig|key)=[A-Za-z0-9_-]{4,}"), "URL token"),
    (re.compile(r"/home\d?/[a-z][\w.-]+"), "home-directory path"),
    (re.compile(r"/Users/[A-Za-z][\w.-]+"), "home-directory path"),
)


@dataclass(frozen=True)
class Issue:
    """One failed check."""

    kind: str
    doc: str
    message: str

    def __str__(self) -> str:
        return f"[{self.kind}] {self.doc}: {self.message}"


@dataclass(frozen=True)
class Claim:
    """One registry row: a snippet of a document that carries a hand-typed number."""

    doc: str
    snippet: str
    tag: str
    source: str
    rule: str
    key: str
    expected: str


@dataclass
class Report:
    """The outcome of ``run_all``."""

    issues: list[Issue] = field(default_factory=list)
    n_blocks: int = 0
    n_claims: int = 0
    unchecked_claims: list[Claim] = field(default_factory=list)
    n_links: int = 0
    n_paths: int = 0

    @property
    def ok(self) -> bool:
        return not self.issues


# ----------------------------------------------------------------------------- claims registry
def load_claims(path: Path) -> list[Claim]:
    """Read ``docs/doc_claims.csv``."""
    with path.open(newline="", encoding="utf-8") as f:
        return [
            Claim(r["doc"], r["snippet"], r["tag"], r["source"], r["rule"], r["key"], r["expected"])
            for r in csv.DictReader(f)
        ]


def _compare(actual: str, expected: str) -> bool:
    """Equal as text, or equal as numbers at the precision ``expected`` is written in."""
    if actual.strip() == expected.strip():
        return True
    try:
        decimals = len(expected.split(".")[1]) if "." in expected else 0
        return round(float(actual), decimals) == round(float(expected), decimals)
    except ValueError:
        return False


def _json_get(data: object, dotted: str) -> object:
    cur = data
    for part in dotted.split("."):
        cur = cur[int(part)] if isinstance(cur, list) else cur[part]  # type: ignore[index]
    return cur


def verify_claim(root: Path, claim: Claim) -> str | None:
    """None when the claim's source holds the expected value, else why not."""
    if claim.rule not in CLAIM_RULES:
        return f"unknown rule {claim.rule!r}"
    if claim.rule == "none":
        return None
    src = root / claim.source
    if not src.exists():
        return f"source {claim.source} missing"
    text = src.read_text("utf-8")
    if claim.rule == "contains":
        return (
            None
            if claim.expected in text
            else f"{claim.source} does not contain {claim.expected!r}"
        )
    if claim.rule == "json":
        try:
            actual = _json_get(json.loads(text), claim.key)
        except (KeyError, IndexError, ValueError, TypeError):
            return f"{claim.source}: path {claim.key!r} not found"
        return (
            None
            if _compare(str(actual), claim.expected)
            else (f"{claim.source}:{claim.key} is {actual!r}, expected {claim.expected!r}")
        )
    where, _, target = claim.key.partition("|")
    wanted = dict(part.split("=", 1) for part in where.split(";") if part)
    for row in csv.DictReader(text.splitlines()):
        if all(row.get(k) == v for k, v in wanted.items()):
            if target not in row:
                return f"{claim.source}: no column {target!r}"
            return (
                None
                if _compare(row[target], claim.expected)
                else (
                    f"{claim.source} {wanted} {target} is {row[target]!r}, "
                    f"expected {claim.expected!r}"
                )
            )
    return f"{claim.source}: no row matches {wanted}"


# ---------------------------------------------------------------------------- number scanning
def _mask(text: str, pattern: re.Pattern[str]) -> str:
    return pattern.sub(lambda m: " " * len(m.group(0)), text)


def mask_for_numbers(text: str, *, latex: bool = False) -> str:
    """``text`` with everything exempt from the number scan replaced by spaces (offsets kept)."""
    text = _mask(text, BLOCK_RE)
    text = _mask(text, re.compile(r"<!--.*?-->", re.DOTALL))
    text = _mask(text, re.compile(r"```.*?```", re.DOTALL))
    if latex:
        text = _mask(text, re.compile(r"(?<!\\)%.*$", re.MULTILINE))
        text = _mask(
            text,
            re.compile(
                r"\\(?:input|includegraphics|label|ref|cite|nocite|bibliography|bibliographystyle|"
                r"usepackage|documentclass|graphicspath|begin|end)"
                r"\s*(?:\[[^\]]*\])?\s*(?:\{[^}]*\})+"
            ),
        )
    text = _mask(text, re.compile(r"\]\([^)]*\)"))
    text = _mask(text, re.compile(r"https?://\S+"))
    text = _mask(text, re.compile(r"\b[Ss]ections?[ ~]\d+(?:\.\d+)?"))
    text = _mask(text, re.compile(r"\b[Ss]essions?\s+\d+(?:\s*(?:,|and|to|-)\s*\d+)*"))
    text = _mask(text, re.compile(r"\b10\.\d{4,}/\S+"))

    def code_span(m: re.Match[str]) -> str:
        inner = m.group(1)
        return m.group(0) if _PURE_NUMERIC_SPAN.match(inner) else " " * len(m.group(0))

    return re.sub(r"`([^`\n]*)`", code_span, text)


def scan_numbers(text: str, claims: list[Claim], *, latex: bool = False) -> list[tuple[str, int]]:
    """Numeric tokens that are neither exempt nor inside a registered snippet: (token, offset)."""
    masked = mask_for_numbers(text, latex=latex)
    covered: list[tuple[int, int]] = []
    for c in claims:
        start = 0
        while (i := text.find(c.snippet, start)) != -1:
            covered.append((i, i + len(c.snippet)))
            start = i + 1
    untraced: list[tuple[str, int]] = []
    for m in NUMBER_RE.finditer(masked):
        token, pct = m.group("n"), m.group("pct")
        if token in EXEMPT_TOKENS and not pct:
            continue
        plain = "," not in token and "." not in token
        if plain and not pct:
            value = int(token)
            if value <= SMALL_INT_MAX or (len(token) == 4 and value in YEAR_RANGE):
                continue
        if any(a <= m.start() and m.end() <= b for a, b in covered):
            continue
        untraced.append((token + (pct or ""), m.start()))
    return untraced


# --------------------------------------------------------------------------------- Markdown
_LINK = re.compile(r"(?<!\!)\[[^\]]*\]\(([^)\s]+)\)")
_HEADING = re.compile(r"^(#{1,6})\s+(.*?)\s*#*\s*$", re.MULTILINE)


def github_slug(heading: str) -> str:
    """The anchor GitHub gives a heading: lower case, punctuation dropped, spaces to hyphens."""
    text = re.sub(r"`", "", heading.strip().lower())
    text = re.sub(r"[^\w\- ]", "", text, flags=re.UNICODE)
    return text.replace(" ", "-")


def anchors_of(markdown: str) -> set[str]:
    """Anchors of a Markdown file, with GitHub's numeric suffix for repeated headings."""
    seen: dict[str, int] = {}
    out: set[str] = set()
    for m in _HEADING.finditer(re.sub(r"```.*?```", "", markdown, flags=re.DOTALL)):
        slug = github_slug(m.group(2))
        n = seen.get(slug, 0)
        seen[slug] = n + 1
        out.add(slug if n == 0 else f"{slug}-{n}")
    return out


def check_links(root: Path, rel: str, text: str) -> tuple[list[Issue], int]:
    """Relative links (and anchors) of one Markdown file."""
    issues: list[Issue] = []
    n = 0
    base = (root / rel).parent
    for m in _LINK.finditer(re.sub(r"```.*?```", "", text, flags=re.DOTALL)):
        target = m.group(1)
        if re.match(r"^[a-z][a-z0-9+.-]*:", target):
            continue
        n += 1
        path_part, _, anchor = target.partition("#")
        dest = (base / path_part) if path_part else (root / rel)
        if not dest.exists():
            issues.append(Issue("link", rel, f"broken link {target!r}"))
            continue
        if anchor and dest.suffix == ".md":
            if anchor not in anchors_of(dest.read_text("utf-8")):
                issues.append(
                    Issue("anchor", rel, f"no heading anchor {anchor!r} in {path_part or rel}")
                )
    return issues, n


def check_code_paths(root: Path, rel: str, text: str) -> tuple[list[Issue], int]:
    """Repository paths named in code spans must exist (wildcards and placeholders are skipped)."""
    issues: list[Issue] = []
    n = 0
    base = (root / rel).parent
    for m in re.finditer(r"`([^`\n]+)`", re.sub(r"```.*?```", "", text, flags=re.DOTALL)):
        span = m.group(1).strip()
        if any(ch in span for ch in "*<>{}$~|()[]=") or span.startswith(("-", "/", ".")):
            continue
        if not _PATH_SPAN.match(span) or span.endswith(("..", "...")):
            continue
        if (
            "/" not in span
            and "." in span
            and not span.endswith((".py", ".md", ".csv", ".json", ".yaml", ".tex"))
        ):
            continue
        n += 1
        if not ((root / span).exists() or (base / span).exists()):
            issues.append(Issue("path", rel, f"named path does not exist: {span}"))
    return issues, n


def check_privacy(rel: str, text: str) -> list[Issue]:
    """No e-mail address, tokenised share URL or home-directory path."""
    return [
        Issue("privacy", rel, f"{label}: {m.group(0)!r}")
        for pattern, label in _PRIVACY
        for m in pattern.finditer(text)
    ]


# ---------------------------------------------------------------------------------- LaTeX
def _strip_tex_comments(text: str) -> str:
    return re.sub(r"(?<!\\)%.*$", "", text, flags=re.MULTILINE)


def check_latex(root: Path, report_dir: Path) -> list[Issue]:
    """Syntax-level check of the report skeleton (used when no TeX engine is available)."""
    issues: list[Issue] = []
    tex_files = sorted(report_dir.rglob("*.tex"))
    bib = report_dir / "references.bib"
    keys = set(re.findall(r"@\w+\{([^,\s]+),", bib.read_text("utf-8"))) if bib.exists() else set()
    texts = {p: _strip_tex_comments(p.read_text("utf-8")) for p in tex_files}
    labels: set[str] = set()
    graphics = [g for t in texts.values() for g in re.findall(r"\\graphicspath\{\{([^}]+)\}\}", t)]
    for t in texts.values():
        labels |= set(re.findall(r"\\label\{([^}]+)\}", t))
        for inp in re.findall(r"\\input\{([^}]+)\}", t):
            target = report_dir / inp
            target = target if target.suffix else target.with_suffix(".tex")
            if target.exists():
                labels |= set(
                    re.findall(
                        r"\\label\{([^}]+)\}", _strip_tex_comments(target.read_text("utf-8"))
                    )
                )
    for p, t in texts.items():
        rel = str(p.relative_to(root))
        flat = t.replace("\\{", "").replace("\\}", "")
        if flat.count("{") != flat.count("}"):
            issues.append(Issue("tex", rel, "unbalanced braces"))
        begins = re.findall(r"\\begin\{([^}]+)\}", t)
        ends = re.findall(r"\\end\{([^}]+)\}", t)
        if sorted(begins) != sorted(ends):
            issues.append(
                Issue("tex", rel, f"\\begin/\\end mismatch: {sorted(set(begins) ^ set(ends))}")
            )
        for inp in re.findall(r"\\input\{([^}]+)\}", t):
            target = report_dir / inp
            target = target if target.suffix else target.with_suffix(".tex")
            if not target.exists():
                issues.append(Issue("tex", rel, f"\\input target missing: {inp}"))
        for fig in re.findall(r"\\includegraphics(?:\[[^\]]*\])?\{([^}]+)\}", t):
            dirs = [report_dir / g for g in graphics] if graphics else []
            if not any((d / fig).exists() for d in dirs) and not (p.parent / fig).exists():
                issues.append(Issue("tex", rel, f"\\includegraphics target missing: {fig}"))
        for group in re.findall(r"\\(?:cite|nocite)\{([^}]+)\}", t):
            for key in (k.strip() for k in group.split(",")):
                if key not in keys:
                    issues.append(Issue("tex", rel, f"\\cite key not in references.bib: {key}"))
        for lab in re.findall(r"\\ref\{([^}]+)\}", t):
            if lab not in labels:
                issues.append(Issue("tex", rel, f"\\ref label not defined: {lab}"))
    main = report_dir / "main.tex"
    if not main.exists():
        issues.append(Issue("tex", str(report_dir.relative_to(root)), "main.tex missing"))
    return issues


# ---------------------------------------------------------------------------------- driver
def run_all(
    root: Path,
    markdown_docs: tuple[str, ...],
    *,
    claims_path: str = "docs/doc_claims.csv",
    report_dir: str = "docs/report",
) -> Report:
    """Every check over the named Markdown documents, the claims registry and the LaTeX skeleton."""
    rep = Report()
    claims = load_claims(root / claims_path) if (root / claims_path).exists() else []
    by_doc: dict[str, list[Claim]] = {}
    for c in claims:
        by_doc.setdefault(c.doc, []).append(c)
    for c in claims:
        rep.n_claims += 1
        if c.rule == "none":
            rep.unchecked_claims.append(c)
        elif (why := verify_claim(root, c)) is not None:
            rep.issues.append(Issue("claim", c.doc, f"{c.snippet!r}: {why}"))
    for rel in markdown_docs:
        path = root / rel
        if not path.exists():
            rep.issues.append(Issue("missing", rel, "document does not exist"))
            continue
        text = path.read_text("utf-8")
        try:
            blocks = find_blocks(text)
            rep.n_blocks += len(blocks)
            for name in stale_blocks(text, root):
                rep.issues.append(Issue("block", rel, f"stale generated block {name}"))
        except BlockError as exc:
            rep.issues.append(Issue("block", rel, str(exc)))
        opened = len(re.findall(r"<!-- GEN:", text))
        closed = len(re.findall(r"<!-- /GEN:", text))
        if opened != closed or opened != len(find_blocks(text)):
            rep.issues.append(Issue("block", rel, "unmatched GEN markers"))
        doc_claims = by_doc.get(rel, [])
        for c in doc_claims:
            if c.snippet not in text:
                rep.issues.append(
                    Issue("claim", rel, f"registry snippet not in the document: {c.snippet!r}")
                )
        for token, offset in scan_numbers(text, doc_claims):
            line = text.count("\n", 0, offset) + 1
            rep.issues.append(
                Issue(
                    "untraced", rel, f"line {line}: number {token} is not generated or registered"
                )
            )
        link_issues, n_links = check_links(root, rel, text)
        path_issues, n_paths = check_code_paths(root, rel, text)
        rep.issues += link_issues + path_issues + check_privacy(rel, text)
        rep.n_links += n_links
        rep.n_paths += n_paths
    rdir = root / report_dir
    if rdir.exists():
        rep.issues += check_latex(root, rdir)
        for p in sorted(rdir.rglob("*.tex")) + sorted(rdir.glob("*.bib")):
            rel = str(p.relative_to(root))
            text = p.read_text("utf-8")
            rep.issues += check_privacy(rel, text)
            if p.suffix == ".tex":
                for token, offset in scan_numbers(text, by_doc.get(rel, []), latex=True):
                    line = text.count("\n", 0, offset) + 1
                    rep.issues.append(
                        Issue(
                            "untraced",
                            rel,
                            f"line {line}: number {token} is not generated or registered",
                        )
                    )
    return rep
