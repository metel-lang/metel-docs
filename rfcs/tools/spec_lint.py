#!/usr/bin/env python3
"""Style lint for the public specification (reference/spec/*.md, error-codes.md, spec.md).

The rules enforce reference/spec/STYLEGUIDE.md and rfcs/PROCESS.md ("Public availability"):

  internal-number       an RFC, ADR, issue, PR or GAP/LIMIT record number in the public text. The marker blocks
                        (`> **Gap`, `> **Limitation`, `> **Pending`, `> **Planned for`) are the one exception:
                        they cite the record that tracks what is not yet true, and so does the issue a pending
                        doc example names (`doc-example: skip reason="pending: metel-core#N ..."`).
  provenance-marker     an `Availability`, `Available in`, `Since` or `Changed in` callout, or a sentence saying
                        which version added or changed something. The spec states the current language; versions
                        live in the changelog and in the versioned docs snapshots.
  long-paragraph        a prose paragraph or list item of more than MAX_PARAGRAPH_WORDS words.
  long-quote            a quote block of more than MAX_QUOTE_WORDS words.
  unlinked-normative    a paragraph that states a rule ("is an error", an error code) with no link to a rule.
  section-links-no-rule a section with rules whose prose never links one of them.
  limit-in-prose        a limit stated in prose ("not yet", "planned", "in this release", "under review") instead of
                        a `Gap`, `Limitation` or `Pending` marker that cites the record tracking it.
  grammar-unpending     a page states a grammar production (`Name → ...` in a code block) that the generated
                        grammar.md does not have, and carries no `> **Pending**` marker: grammar.md is the grammar
                        the parser accepts, so a production only a chapter states is ahead of the parser.
  allow-invalid         a malformed or useless `spec-lint: allow` comment (below).

A finding that is right is accepted in one of two ways. The baseline grandfathers what predates a rule. A single
justified exception is written next to the text, on the line before the paragraph, quote or heading it covers (for a
rule block, right after the rule's `last_reviewed` line, where rfc.py keeps it):

    <!-- spec-lint: allow RULE reason="why this is correct" -->

The reason is required, RULE must be a rule above, and an allow that covers nothing is itself a finding, so
exceptions cannot rot. `--allows` lists every one.

Existing violations are grandfathered by reference/spec/SPEC-LINT-BASELINE.json, a ratchet: a count above the
baseline is a problem, a count below it is a warning to shrink the baseline (a release treats that as a problem).

    python3 rfcs/tools/spec_lint.py                    # check against the baseline
    python3 rfcs/tools/spec_lint.py --write-baseline   # record the current counts
    python3 rfcs/tools/spec_lint.py --list internal-number
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from dataclasses import dataclass
from pathlib import Path

DOCS_ROOT = Path(__file__).resolve().parents[2]
BASELINE_PATH = DOCS_ROOT / "reference" / "spec" / "SPEC-LINT-BASELINE.json"
sys.path.insert(0, str(DOCS_ROOT / "tools"))
import specindex  # noqa: E402  (finds spec pages whatever the directory layout)

# Pages under reference/spec that are not the specification's prose: the style guide carries the
# rules' own worked examples and grammar.md is generated.
EXCLUDED = {"STYLEGUIDE.md", "grammar.md"}


def spec_pages(root: Path = DOCS_ROOT) -> list[str]:
    """Paths relative to the docs root of every page the lint covers, in a stable order."""
    base = specindex.spec_root(root)
    pages = [p.relative_to(root).as_posix() for p in specindex.spec_files(root)
             if not (p.parent == base and p.name in EXCLUDED)]
    return pages + ["reference/error-codes.md", "reference/spec.md"]
RULES = (
    "internal-number",
    "provenance-marker",
    "long-paragraph",
    "long-quote",
    "unlinked-normative",
    "section-links-no-rule",
    "limit-in-prose",
    "section-size",
    "page-size",
    "heading-depth",
    "grammar-unpending",
    "allow-invalid",
)
MAX_PARAGRAPH_WORDS = 120
# Hierarchy: a reader finds a topic by walking pages and sections, so none is long. A section's own text
# (its subsections count separately, generated blocks and blank lines not at all) and a page are measured
# in lines; a rule block is a `#####` heading and does not count as a level.
MAX_SECTION_LINES = 250
MAX_SECTION_RULES = 12
MAX_PAGE_LINES = 600
MAX_HEADING_LEVEL = 4
MAX_QUOTE_WORDS = 60

NUMBER_RE = re.compile(
    r"\bRFC-?\d{2,4}\b|\brfc-\d{4}\b|\bmetel-(?:core|docs)#\d+|(?<![\w&/])#\d{3,5}\b"
    r"|\b(?:GAP|LIMIT)-[A-Z]+-\d+\b|\bADR-\d+\b"
)
MARKER_START_RE = re.compile(r"^>\s*\*\*(?:Gap|Limitation|Pending|Planned for)\b")
PROVENANCE_RE = re.compile(
    r"\*\*(?:Availability:|Since\b|Changed in\b|Available in\b)"
    r"|\b(?:[Ss]ince|[Aa]vailable in|[Cc]hanged in|[Aa]dded in|[Ii]ntroduced in) v\d+\.\d+"
)
RULE_HEADING_RE = re.compile(r"^#{5} (?:Legality Rule|Dynamic Semantics(?: Rule)?) \{#")
RULE_LINK_RE = re.compile(r"#spec\.[a-z0-9_.-]+\.(?:legality|dynamics)-\d+")
NORMATIVE_RE = re.compile(
    r"\b(?:is an error|are an error|is rejected|are rejected|is illegal|is a compile error|is a type error"
    r"|is a parse error|must not)\b|\b[TP]\d{4}\b"
)
LIST_ITEM_RE = re.compile(r"^\s*(?:[-*+]|\d+\.)\s")
LIMIT_PHRASE_RE = re.compile(
    r"\bnot yet\b|\bdeferred (?:to|pending|until)\b|\bnot supported\b|\bplanned, not implemented\b"
    r"|\b(?:is|are) (?:only )?planned\b|\bnot (?:yet )?implemented\b|\bfuture release\b"
    r"|\bnot part of this release\b|\bdoes not (?:yet )?exist\b|\bin this release\b|\bunder review\b"
    r"|\bplanned extension\b|\bstage note\b|\bonce [\w`' -]{0,40}(?:lands|ships)\b",
    re.IGNORECASE,
)
PENDING_MARKER_RE = re.compile(r"^>\s*\*\*Pending\*\*")
ALLOW_RE = re.compile(r'^<!--\s*spec-lint:\s*allow\s+(?P<rule>[\w-]+)\s+reason="(?P<reason>[^"]*)"\s*-->\s*$')
MIN_REASON_CHARS = 8


@dataclass(frozen=True)
class Finding:
    rule: str
    path: str
    line: int
    detail: str


@dataclass(frozen=True)
class Allow:
    rule: str
    path: str
    line: int
    reason: str


def _label(lines: list[str]) -> list[str]:
    """Classify each line: code, gen (generated block), rule (a rule block), head, table, quote, html, blank, text."""
    labels = ["text"] * len(lines)
    fenced = generated = in_rule = False
    for i, line in enumerate(lines):
        stripped = line.strip()
        if stripped.startswith("```"):
            fenced = not fenced
            labels[i] = "code"
            continue
        if fenced:
            labels[i] = "code"
            continue
        if "rfc.py:fixtures:start" in stripped or "rfc.py:origins:start" in stripped:
            generated = True
        if generated:
            labels[i] = "gen"
            if "rfc.py:fixtures:end" in stripped or "rfc.py:origins:end" in stripped:
                generated = False
            continue
        if RULE_HEADING_RE.match(line):
            in_rule = True
            labels[i] = "rule"
            continue
        if in_rule:
            if "rfc.py:last_reviewed" in stripped:
                in_rule = False
                labels[i] = "rule"
                continue
            if re.match(r"^#{1,6} ", line):
                in_rule = False
            else:
                labels[i] = "rule"
                continue
        if re.match(r"^#{1,6} ", line):
            labels[i] = "head"
        elif stripped == "":
            labels[i] = "blank"
        elif stripped.startswith("|"):
            labels[i] = "table"
        elif stripped.startswith(">"):
            labels[i] = "quote"
        elif stripped.startswith("<"):
            labels[i] = "html"
    return labels


def _blocks(lines: list[str], labels: list[str], kind: str):
    """Contiguous runs of `kind` lines; a prose run also breaks at each list item, so an item is its own paragraph."""
    i = 0
    while i < len(lines):
        if labels[i] != kind:
            i += 1
            continue
        j = i + 1
        while j < len(lines) and labels[j] == kind and not (kind == "text" and LIST_ITEM_RE.match(lines[j])):
            j += 1
        yield i, j
        i = j


def lint_text(text: str, path: str, grammar: dict[str, str] | None = None) -> list[Finding]:
    return lint_text_with_allows(text, path, grammar)[0]


PRODUCTION_RE = re.compile(r"^\s*(?P<name>[A-Z][A-Za-z0-9_]*)\s+→\s*(?P<rhs>.*)$")
ALTERNATIVE_RE = re.compile(r"^\s*\|\s*(?P<rhs>.*)$")
FENCE_OPEN_RE = re.compile(r"^\s{0,3}(?P<fence>`{3,}|~{3,})\s*(?P<info>[^\s`]*)")
# A grammar is stated in a `text` block, or in an unlabelled one.
GRAMMAR_FENCE_INFOS = {"", "text"}


def production_occurrences(text: str, fenced_only: bool = True) -> list[tuple[str, str, int]]:
    """`(name, normalized right-hand side, 0-based line)` for each production written in
    the text's grammar code blocks (or the whole text), `| ...` alternatives folded in.
    Each occurrence stands alone: one production stated twice on a page is two entries."""
    found: list[tuple[str, list[str], int]] = []
    fence = None  # the opening fence while inside a block
    in_grammar = not fenced_only
    current = None
    for i, line in enumerate(text.split("\n")):
        if fenced_only:
            m = FENCE_OPEN_RE.match(line)
            if fence is None and m:
                fence, in_grammar, current = m.group("fence"), m.group("info") in GRAMMAR_FENCE_INFOS, None
                continue
            if fence is not None and line.strip().startswith(fence[0] * len(fence)) and not line.strip().strip(fence[0]):
                fence, in_grammar, current = None, False, None
                continue
        if not in_grammar:
            continue
        m = PRODUCTION_RE.match(line)
        if m:
            found.append((m.group("name"), [m.group("rhs")], i))
            current = found[-1]
            continue
        alt = ALTERNATIVE_RE.match(line)
        if alt and current:
            current[1].append("| " + alt.group("rhs"))
            continue
        current = None
    return [(name, " ".join(" ".join(parts).split()), line) for name, parts, line in found]


def productions(text: str, fenced_only: bool = True) -> dict[str, tuple[str, int]]:
    """`{name: (normalized right-hand side, 0-based line)}`, the first occurrence of each."""
    out: dict[str, tuple[str, int]] = {}
    for name, rhs, line in production_occurrences(text, fenced_only):
        out.setdefault(name, (rhs, line))
    return out


def _has_pending_marker(text: str) -> bool:
    """A `> **Pending**` marker outside code blocks: one inside a code sample excuses nothing."""
    fence = None
    for line in text.split("\n"):
        m = FENCE_OPEN_RE.match(line)
        if fence is None and m:
            fence = m.group("fence")
            continue
        if fence is not None:
            if line.strip().startswith(fence[0] * len(fence)) and not line.strip().strip(fence[0]):
                fence = None
            continue
        if MARKER_PENDING_RE.match(line):
            return True
    return False


def _grammar_findings(text: str, path: str, grammar: dict[str, str] | None) -> list[Finding]:
    if grammar is None or _has_pending_marker(text):
        return []
    return [
        Finding("grammar-unpending", path, line + 1, f"{name} differs from grammar.md")
        for name, rhs, line in production_occurrences(text)
        if grammar.get(name) != rhs
    ]


MARKER_PENDING_RE = re.compile(r"^> \*\*Pending\*\*")


def load_grammar(root: Path) -> dict[str, str] | None:
    path = specindex.spec_root(root) / "grammar.md"
    if not path.is_file():
        return None
    return {name: rhs for name, (rhs, _line) in productions(path.read_text(encoding="utf-8")).items()}


def _pending_excused(lines: list[str]) -> set[int]:
    """0-based lines of the prose a `> **Pending**` marker excuses: its own block and the one before it."""
    blocks: list[tuple[int, int]] = []
    start = None
    for i, line in enumerate(lines + [""]):
        if line.strip():
            start = i if start is None else start
        elif start is not None:
            blocks.append((start, i - 1))
            start = None
    excused: set[int] = set()
    for index, (first, last) in enumerate(blocks):
        if any(PENDING_MARKER_RE.match(lines[i]) for i in range(first, last + 1)):
            for a, b in ([blocks[index - 1]] if index else []) + [(first, last)]:
                excused.update(range(a, b + 1))
    return excused


def _allows(lines: list[str], labels: list[str], path: str) -> tuple[list[Allow], list[Finding], dict[Allow, range]]:
    """The `spec-lint: allow` comments, the findings for bad ones, and the lines each one covers (1-based)."""
    allows: list[Allow] = []
    bad: list[Finding] = []
    covers: dict[Allow, range] = {}
    for i, line in enumerate(lines):
        if labels[i] != "html" or "spec-lint:" not in line:
            continue
        match = ALLOW_RE.match(line.strip())
        if not match:
            bad.append(Finding("allow-invalid", path, i + 1, "expected <!-- spec-lint: allow RULE reason=\"…\" -->"))
            continue
        rule, reason = match.group("rule"), match.group("reason").strip()
        if rule not in RULES or rule == "allow-invalid":
            bad.append(Finding("allow-invalid", path, i + 1, f"unknown rule `{rule}`"))
            continue
        if len(reason) < MIN_REASON_CHARS:
            bad.append(Finding("allow-invalid", path, i + 1, "the reason is missing or too short to review"))
            continue
        before = next((k for k in range(i - 1, -1, -1) if lines[k].strip()), None)
        if before is not None and "rfc.py:last_reviewed" in lines[before]:
            # The canonical spot for a rule: right after its `last_reviewed` line, where rfc.py keeps it.
            head = next((k for k in range(before, -1, -1) if RULE_HEADING_RE.match(lines[k])), None)
            if head is None:
                bad.append(Finding("allow-invalid", path, i + 1, "no rule block above the comment"))
                continue
            allow = Allow(rule, path, i + 1, reason)
            allows.append(allow)
            covers[allow] = range(head + 1, before + 2)
            continue
        first = next((k for k in range(i + 1, len(lines)) if lines[k].strip() and "spec-lint:" not in lines[k]), None)
        if first is None:
            bad.append(Finding("allow-invalid", path, i + 1, "nothing follows the comment"))
            continue
        last = first
        if RULE_HEADING_RE.match(lines[first]):
            while last + 1 < len(lines) and labels[last + 1] == "rule":
                last += 1
        else:
            while last + 1 < len(lines) and lines[last + 1].strip():
                last += 1
        allow = Allow(rule, path, i + 1, reason)
        allows.append(allow)
        covers[allow] = range(first + 1, last + 2)
    return allows, bad, covers


EXEMPTION_REF_RE = re.compile(r'(\bref=")[^"]*(")')
EXEMPTION_BLOCKED_ON_RE = re.compile(r"(— blocked on )metel-(?:core|docs)#\d+")


# The same reason grammar as check_doc_examples.py: case and leading space ignored.
PENDING_SKIP_REF_RE = re.compile(r'(doc-example:\s*skip\s+reason="\s*pending:\s+)(?:[a-z0-9_.-]+)?#\d+', re.IGNORECASE)


def _without_exemption_ref(line: str) -> str:
    """A fixture-coverage exemption cites the issue that blocks it in `ref="..."`, and the generated
    "blocked on <issue>" line repeats it. That citation is a tracking marker by design, like a `Gap`
    marker, so it is not an internal number; the `reason` text beside it still is."""
    if "rfc.py:exemption " in line:
        return EXEMPTION_REF_RE.sub(r"\1\2", line)
    if "Exempt from fixture coverage" in line:
        return EXEMPTION_BLOCKED_ON_RE.sub(r"\1", line)
    # A pending doc example names the issue that builds it, as a `Pending` marker does
    # (metel-core's check_doc_examples.py checks that the issue is open and milestoned).
    if "doc-example:" in line:
        return PENDING_SKIP_REF_RE.sub(r"\1", line)
    return line


def _size_findings(lines: list[str], labels: list[str], path: str) -> list[Finding]:
    """`section-size`, `page-size` and `heading-depth`: how the page is put together, not what it says."""
    found: list[Finding] = []
    counted = [i for i, lab in enumerate(labels) if lab not in ("gen", "blank")]
    if len(counted) > MAX_PAGE_LINES:
        found.append(Finding("page-size", path, 1, f"{len(counted)} lines"))
    heads = [(i, len(lines[i]) - len(lines[i].lstrip("#"))) for i, lab in enumerate(labels) if lab == "head"]
    for i, level in heads:
        if level > MAX_HEADING_LEVEL:
            found.append(Finding("heading-depth", path, i + 1, lines[i].strip()[:50]))
    boundaries = [i for i, level in heads if level <= MAX_HEADING_LEVEL] + [len(lines)]
    for k, (i, level) in enumerate([(i, lv) for i, lv in heads if lv <= MAX_HEADING_LEVEL]):
        end = next(b for b in boundaries if b > i)
        n = sum(1 for j in range(i + 1, end) if labels[j] not in ("gen", "blank"))
        rules = sum(1 for j in range(i + 1, end) if RULE_HEADING_RE.match(lines[j]))
        if n > MAX_SECTION_LINES or rules > MAX_SECTION_RULES:
            found.append(Finding("section-size", path, i + 1, f"{lines[i].strip()[:40]}: {n} lines, {rules} rules"))
    return found


def lint_text_with_allows(
    text: str, path: str, grammar: dict[str, str] | None = None
) -> tuple[list[Finding], list[Allow]]:
    lines = text.split("\n")
    labels = _label(lines)
    found: list[Finding] = _size_findings(lines, labels, path) + _grammar_findings(text, path, grammar)

    # Quote blocks that are tracking markers are exempt from the number rule.
    # A marker inside a rule block is labelled "rule", not "quote", so find markers by their opening
    # line rather than by block label, and take the quote lines that continue them.
    marker_lines: set[int] = set()
    for i, line in enumerate(lines):
        if labels[i] in {"code", "gen"} or not MARKER_START_RE.match(line):
            continue
        j = i
        while j < len(lines) and lines[j].startswith(">"):
            marker_lines.add(j)
            j += 1
    for i, line in enumerate(lines):
        if labels[i] in {"code", "gen"}:
            continue
        if i not in marker_lines:
            for match in NUMBER_RE.finditer(_without_exemption_ref(line)):
                found.append(Finding("internal-number", path, i + 1, match.group(0)))
        if PROVENANCE_RE.search(line):
            found.append(Finding("provenance-marker", path, i + 1, line.strip()[:70]))

    for start, end in _blocks(lines, labels, "text"):
        words = sum(len(line.split()) for line in lines[start:end])
        if words > MAX_PARAGRAPH_WORDS:
            found.append(Finding("long-paragraph", path, start + 1, f"{words} words"))
        paragraph = " ".join(lines[start:end])
        if NORMATIVE_RE.search(paragraph) and not RULE_LINK_RE.search(paragraph):
            found.append(Finding("unlinked-normative", path, start + 1, paragraph.strip()[:70]))
    for start, end in _blocks(lines, labels, "quote"):
        words = sum(len(line.lstrip("> ").split()) for line in lines[start:end])
        if words > MAX_QUOTE_WORDS:
            found.append(Finding("long-quote", path, start + 1, f"{words} words"))

    excused = _pending_excused(lines)
    for i, line in enumerate(lines):
        if labels[i] not in {"text", "quote", "rule"} or i in marker_lines or i in excused:
            continue
        if line.lstrip().startswith("<") or line.startswith("#"):
            continue
        match = LIMIT_PHRASE_RE.search(line)
        if match:
            found.append(Finding("limit-in-prose", path, i + 1, match.group(0)))

    headings = [i for i, line in enumerate(lines) if re.match(r"^#{2,3} ", line)] + [len(lines)]
    for a, b in zip(headings, headings[1:]):
        rules = sum(1 for k in range(a, b) if labels[k] == "rule" and re.match(r"^#{5} ", lines[k]))
        if not rules:
            continue
        linked = any(RULE_LINK_RE.search(lines[k]) for k in range(a, b) if labels[k] in {"text", "quote", "table"})
        if not linked:
            found.append(Finding("section-links-no-rule", path, a + 1, f"{lines[a][:60]} ({rules} rules)"))

    allows, bad, covers = _allows(lines, labels, path)
    used: set[Allow] = set()
    kept: list[Finding] = []
    for f in found:
        owner = next((al for al in allows if al.rule == f.rule and f.line in covers[al]), None)
        if owner:
            used.add(owner)
        else:
            kept.append(f)
    for allow in allows:
        if allow not in used:
            bad.append(Finding("allow-invalid", path, allow.line, f"the `{allow.rule}` allow covers no finding"))
    return kept + bad, allows


def lint_all(root: Path = DOCS_ROOT) -> list[Finding]:
    found: list[Finding] = []
    grammar = load_grammar(root)
    for rel in spec_pages(root):
        path = root / rel
        if path.is_file():
            found.extend(lint_text(path.read_text(encoding="utf-8"), rel, grammar))
    return found


def all_allows(root: Path = DOCS_ROOT) -> list[Allow]:
    found: list[Allow] = []
    for rel in spec_pages(root):
        path = root / rel
        if path.is_file():
            found.extend(lint_text_with_allows(path.read_text(encoding="utf-8"), rel)[1])
    return found


def counts(found: list[Finding]) -> dict[str, dict[str, int]]:
    table: dict[str, dict[str, int]] = {}
    for f in found:
        table.setdefault(f.path, {}).setdefault(f.rule, 0)
        table[f.path][f.rule] += 1
    return {path: dict(sorted(rules.items())) for path, rules in sorted(table.items())}


def load_baseline(path: Path = BASELINE_PATH) -> dict[str, dict[str, int]]:
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except FileNotFoundError:
        return {}


def check_problems(root: Path = DOCS_ROOT, baseline_path: Path | None = None) -> tuple[list[str], list[str]]:
    """(problems, warnings): a count above the baseline is a problem, one below it a warning to shrink it."""
    baseline_path = baseline_path or root / "reference" / "spec" / BASELINE_PATH.name
    found = lint_all(root)
    now = counts(found)
    baseline = load_baseline(baseline_path)
    by_key: dict[tuple[str, str], list[Finding]] = {}
    for f in found:
        by_key.setdefault((f.path, f.rule), []).append(f)
    problems: list[str] = []
    warnings: list[str] = []
    for path in sorted(set(now) | set(baseline)):
        for rule in RULES:
            have = now.get(path, {}).get(rule, 0)
            allowed = baseline.get(path, {}).get(rule, 0)
            if have > allowed:
                where = ", ".join(str(f.line) for f in by_key[(path, rule)][:6])
                problems.append(
                    f"{path}: {have} `{rule}` finding(s), the baseline allows {allowed} "
                    f"(lines {where}{', …' if have > 6 else ''}); see reference/spec/STYLEGUIDE.md"
                )
            elif have < allowed:
                warnings.append(
                    f"{path}: `{rule}` is down to {have} from {allowed} in {BASELINE_PATH.name}; "
                    "run `python3 rfcs/tools/spec_lint.py --write-baseline`"
                )
    return problems, warnings


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--write-baseline", action="store_true", help="record the current counts as the baseline")
    parser.add_argument("--list", metavar="RULE", choices=RULES, help="print every finding of one rule")
    parser.add_argument("--allows", action="store_true", help="print every `spec-lint: allow` comment with its reason")
    args = parser.parse_args(argv)
    if args.allows:
        for allow in all_allows():
            print(f"{allow.path}:{allow.line}: {allow.rule}: {allow.reason}")
        return 0
    found = lint_all()
    if args.list:
        for f in found:
            if f.rule == args.list:
                print(f"{f.path}:{f.line}: {f.detail}")
        return 0
    if args.write_baseline:
        BASELINE_PATH.write_text(json.dumps(counts(found), indent=2) + "\n", encoding="utf-8")
        total = sum(sum(rules.values()) for rules in counts(found).values())
        print(f"wrote {BASELINE_PATH.relative_to(DOCS_ROOT)}: {total} grandfathered finding(s)")
        return 0
    problems, warnings = check_problems()
    for problem in problems:
        print(f"  - {problem}")
    for warning in warnings:
        print(f"warning: {warning}")
    print("spec-lint: no new findings." if not problems else f"spec-lint: {len(problems)} problem(s).")
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main())
