#!/usr/bin/env python3
"""Architecture integrity checker (ADR-0055 §6, metel-core#1162).

Validates `arch-*` records in `architecture/spec/*.md` and `LIMIT-*` records
in `architecture/limitations/*.md` (and, ADR-0057, `GAP-*` records in
`architecture/gaps/*.md`, which describe gaps in the Language Spec and carry
extra rules: area/scope agreement, `spec.*`/RFC `affects`, RFC-backed
`resolved`/`planned`, and reciprocal `LIMIT-*` links): ID well-formedness and uniqueness,
cross-reference resolution (`specified by` / `scope` anchors, `affects`
targets), required-field presence (including `last_reviewed`, metel-core#1191
-- shape only here; whether the cited code actually moved on since that
commit needs metel-core's git history, checked by
`generate_architecture_evidence.py` instead), the disposition rules ADR-0055
§4 states in prose (an `accepted` limitation needs a review date; a `resolved`
one needs real exit evidence, not a placeholder), and that an `arch-*`
requirement's `related` field never cites a since-superseded ADR (reads
`architecture/decisions/*.md`'s own `status:`/`supersedes:` fields, both
live frontmatter shapes in the corpus, to know which ADRs are superseded
and by what) -- `LIMIT-*`'s `discovered_by` is deliberately exempt from this
one check, since citing the ADR that originally documented a now-resolved
limitation is expected even after that ADR is itself superseded.

Also validates `architecture/decisions/*.md`'s own frontmatter structure
directly: every ADR has real YAML frontmatter (not a plain `**Status:**`
header) with non-empty `id`/`title`/`date`/`status`, `id` matching its own
filename exactly, and `status` either a known value or a well-formed
"superseded by ADR-NNNN" -- the structural backbone `#1172`'s hand-done
backfill depends on staying true, not just a one-time state to have
reached.

This generalizes `rfcs/tools/rfc.py`'s existing anchor/backlink/coverage
machinery rather than introducing new tooling -- per ADR-0055's explicit
deferral of a relational-schema-plus-Datalog composition (the prior-art
survey's own recommendation, `architecture-atlas-prior-art-survey.html` §7)
until real reconciliation-rule volume justifies it. It reports findings; it
never silently mutates a disposition or any other field -- a human triages
every finding.

Every relative Markdown link under `architecture/` must resolve to a real file
and, when it carries a `#fragment`, a real anchor in that file
(metel-core#1180): a broken cross-section link is otherwise only a warning in
the website build.

The published Architecture Spec is durable system documentation, not a task
log. Its overview and section prose may cite an issue or ADR where that adds
architectural context, but must not narrate a completed milestone, a next
step, or an unaudited session as if it were current behavior.

A `LIMIT-*` / `GAP-*` record may carry `tracked_by: metel-core#N[, ...]` and `rfc: RFC-NNNN[, ...]`,
the issue(s) and RFC(s) for pending work (the issue's milestone is its schedule; a version is chosen
only at a cut, so no record names one, metel-core#1525); a Language Spec chapter states a limit as a
one-line marker, `> **Gap** GAP-X-001` or `> **Limitation** LIMIT-X-001`, that cites an
existing active record, and the site renders the record's summary and these fields
into it (metel-core#1235). Only the checks are here; the chapters convert in a later step.

A requirement's claim is one or two sentences (at most about 300 characters); a longer
one is flagged warn-only, and its rationale belongs in the ADR it cites (metel-core#1234).

Fixture-sidecar `arch = [...]` cross-checking is a documented no-op here for
the same reason `rfc-check.yml` already documents for RFC-section fixture
coverage: the fixture corpus lives in `metel-interpreter/tests`, in
metel-core, one level up from this repo when it's embedded as a submodule --
a bare metel-docs checkout structurally can't reach it. It degrades to an
informational skip, not a failure.

With `--core <metel-core checkout>` (metel-core#1219), also checks that a skipped
integration fixture's `skip` reason cites the `LIMIT-*` record it reproduces (or is
marked plainly exempt, for a fixture ahead of an accepted-but-unbuilt RFC, which has
no current-spec divergence to track). The reverse, an active limitation record with
no citing skip and no named `metel-core#` reproduction, is reported too, warn-only --
run without `--core` from a bare metel-docs checkout, this check does not run either.

Usage:
  architecture/tools/check_architecture.py            # print a report
  architecture/tools/check_architecture.py --check     # CI gate: exit 1 on any finding
"""

from __future__ import annotations

import argparse
import json
import os
import re
import subprocess
import sys
from pathlib import Path
import tomllib

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "tools"))
import specindex  # noqa: E402  (finds spec pages and anchors whatever the directory layout)

REPO_ROOT = Path(__file__).resolve().parent.parent.parent
SPEC_DIR = REPO_ROOT / "architecture" / "spec"
LIMITATIONS_DIR = REPO_ROOT / "architecture" / "limitations"
DECISIONS_DIR = REPO_ROOT / "architecture" / "decisions"
GAPS_DIR = REPO_ROOT / "architecture" / "gaps"
LANGUAGE_SPEC_DIR = REPO_ROOT / "reference" / "spec"
RFCS_DIR = REPO_ROOT / "rfcs"

ARCH_ID_RE = re.compile(r"^arch\.[a-z0-9][a-z0-9.\-]*\.requirement-\d+$")
LIMIT_ID_RE = re.compile(r"^LIMIT-[A-Z0-9]+(?:-[A-Z0-9]+)*-\d{3}$")
# ADR-0057: `GAP-*` records describe a gap in what the Language Spec says; the
# area is the Language Spec chapter (its file stem, uppercased).
GAP_AREAS = ("TYPES", "EXPRESSIONS", "FUNCTIONS", "DECLARATIONS", "MODULES", "OWNERSHIP", "RUNTIME", "LEXICAL")
GAP_ID_RE = re.compile(r"^GAP-(" + "|".join(GAP_AREAS) + r")-\d{3}$")
SPEC_RULE_ID_RE = re.compile(r"^spec\.[a-z0-9][a-z0-9.\-]*$")
RFC_REF_RE = re.compile(r"^(?:RFC|rfc)-(\d{4})$")
RFC_LANDED_STAGES = {"integrated", "implemented"}
RFC_CLOSED_STAGES = {"superseded", "refused"}
# The `## Known limitations` / `## Known gaps` sections are rendered by the website
# from the records themselves; the page holds only the heading and this marker
# (metel-core#1182). The list is never written into the markdown.
LIMITATIONS_MARKER = "<!-- records:limitations -->"
GAPS_MARKER = "<!-- records:gaps -->"
KNOWN_GAPS_HEADING_RE = re.compile(r"^## Known gaps\s*$", re.MULTILINE)
SUMMARY_MAX_LENGTH = 240
# A Language Spec chapter states a limit as a one-line pointer to the record that
# tracks it (metel-core#1235): `> **Gap** GAP-X-001` or `> **Limitation** LIMIT-X-001`.
# The label says which kind of record it cites; the text and the version/RFC chips are
# taken from the record when the site is built, so the chapter never copies them.
SPEC_LIMIT_MARKER_RE = re.compile(
    r"^>\s*\*\*(Gap|Limitation)\*\*\s+((?:GAP|LIMIT)-[A-Z0-9]+(?:-[A-Z0-9]+)*-\d{3})\b", re.MULTILINE
)
MARKER_LABEL_FOR_PREFIX = {"GAP": "Gap", "LIMIT": "Limitation"}
# Optional scheduling fields on an active record: the release it is planned for and the
# RFC(s) that specify the change. The chapter marker renders them from here.
TRACKED_BY_RE = re.compile(r"^metel-core#(\d+)$")  # no bare `#N`: a YAML reader takes that for a comment
# Flipped on by the chapter conversion (metel-core#1235 step 3): until every active GAP
# is cited from its chapter, requiring it would fail the corpus.
REQUIRE_GAP_CITATIONS = True
GAP_ACTIVE_DISPOSITIONS = {"known", "accepted", "mitigated", "planned"}
STATUS_VALUES = {"implemented", "partial", "planned", "superseded", "retired"}
DISPOSITION_VALUES = {"known", "accepted", "mitigated", "planned", "resolved", "superseded"}

SECTION_ANCHOR_RE = re.compile(r"^#\s+.+\{#([a-z0-9][a-z0-9-]*)\}\s*$", re.MULTILINE)
REQUIREMENT_RE = re.compile(
    r"^#####\s+Requirement\s+\{#([a-z0-9.\-]+)\}\s*\n(.*?)(?=^#####\s+Requirement|\Z)",
    re.MULTILINE | re.DOTALL,
)
FIELD_ROW_RE = re.compile(r"^\|\s*`([a-z_ ]+)`\s*\|\s*(.+?)\s*\|\s*$", re.MULTILINE)
LAST_REVIEWED_SHA_RE = re.compile(r"^[0-9a-f]{7,40}$")

FRONTMATTER_KEY_RE = re.compile(
    r'^([a-z_]+):\s*(?:"((?:[^"\\]|\\.)*)"|(\S.*?)|)\s*$', re.MULTILINE
)
AFFECTS_ITEM_RE = re.compile(r"^-\s+`([A-Za-z0-9.\-]+)`", re.MULTILINE)

ADR_REF_RE = re.compile(r"\bADR-(\d{4})\b", re.IGNORECASE)
# Two live formats in the corpus: YAML `status: superseded by ADR-0029` /
# `supersedes: adr-0019`, and pre-frontmatter `**Status:** Superseded by ADR-0028`.
YAML_SUPERSEDED_BY_RE = re.compile(r"^status:\s*superseded by\s+(?:ADR-|adr-)?(\d{4})", re.MULTILINE | re.IGNORECASE)
YAML_SUPERSEDES_RE = re.compile(r"^supersedes:\s*(?:ADR-|adr-)?(\d{4})", re.MULTILINE | re.IGNORECASE)
PLAIN_SUPERSEDED_BY_RE = re.compile(r"^\*\*Status:\*\*\s*Superseded by\s+ADR-(\d{4})", re.MULTILINE | re.IGNORECASE)

ADR_FILENAME_ID_RE = re.compile(r"^(adr-\d{4})-")
ADR_STATUS_VALUES = {"accepted", "active", "implemented", "proposed", "historical", "retired"}
ADR_SUPERSEDED_STATUS_RE = re.compile(r"^superseded by (?:ADR-|adr-)\d{4}$", re.IGNORECASE)
STALE_PROCESS_PROSE_RE = re.compile(
    r"\b(?:runs next|next in the chain|not audited this session|landed since|"
    r"closing that parent tracking issue)\b",
    re.IGNORECASE,
)


class Finding:
    def __init__(self, source: str, message: str):
        self.source = source
        self.message = message

    def __str__(self) -> str:
        return f"{self.source}: {self.message}"


def frontmatter_and_body(text: str) -> tuple[dict, str]:
    lines = text.splitlines()
    if not lines or lines[0].strip() != "---":
        return {}, text
    end_idx = len(lines)
    for i in range(1, len(lines)):
        if lines[i].strip() == "---":
            end_idx = i
            break
    fm_text = "\n".join(lines[1:end_idx])
    body = "\n".join(lines[end_idx + 1 :])
    fm: dict = {}
    for m in FRONTMATTER_KEY_RE.finditer(fm_text):
        key = m.group(1)
        value = m.group(2) if m.group(2) is not None else m.group(3)
        if value is None:
            value = ""
        value = value.strip()
        if value == "null":
            value = None
        fm[key] = value
    return fm, body


def parse_known_limitations(text: str):
    """The section's marker line when the page carries the required
    `## Known limitations` heading followed only by the records marker, else
    None. The list itself is rendered from the LIMIT records."""
    match = re.search(
        r"^## Known limitations\n\n" + re.escape(LIMITATIONS_MARKER) + r"\n(?=\n*(?:^## |\Z))",
        text,
        re.MULTILINE,
    )
    return match.group(0) if match else None


def parse_spec_file(path: Path):
    text = path.read_text()
    section_ids = set(SECTION_ANCHOR_RE.findall(text))
    requirements = []
    for m in REQUIREMENT_RE.finditer(text):
        req_id = m.group(1)
        block = m.group(2)
        fields = {}
        for fm_field in FIELD_ROW_RE.finditer(block):
            fields[fm_field.group(1).strip()] = fm_field.group(2).strip()
        requirements.append((req_id, fields))
    return section_ids, requirements, parse_known_limitations(text)


def parse_limitation_file(path: Path):
    text = path.read_text()
    fm, body = frontmatter_and_body(text)
    affects = []
    affects_idx = body.find("## Affects")
    if affects_idx != -1:
        next_heading = body.find("\n## ", affects_idx + 1)
        segment = body[affects_idx : next_heading if next_heading != -1 else len(body)]
        affects = AFFECTS_ITEM_RE.findall(segment)
    resolution_text = ""
    res_idx = body.find("## Resolution")
    if res_idx != -1:
        resolution_text = body[res_idx + len("## Resolution") :].strip()
    return fm, affects, resolution_text


def load_adr_supersessions(decisions_dir: Path) -> dict:
    """{'0027': '0039', ...} -- normalized 4-digit ADR number -> the ADR that
    supersedes it, if known (empty string if superseded but no replacement
    was stated). Reads both live frontmatter shapes in the corpus (YAML
    `status:`/`supersedes:`, and pre-frontmatter `**Status:**`), and cross-fills
    from whichever side states the relationship -- a superseded ADR does not
    always say so about itself (see architecture/decisions/TRIAGE.md)."""
    superseded: dict = {}
    if not decisions_dir.is_dir():
        return superseded

    for path in sorted(decisions_dir.glob("adr-*.md")):
        m = re.match(r"adr-(\d{4})", path.name)
        if not m:
            continue
        own_number = m.group(1)
        text = path.read_text()

        by_match = YAML_SUPERSEDED_BY_RE.search(text) or PLAIN_SUPERSEDED_BY_RE.search(text)
        if by_match:
            superseded.setdefault(own_number, by_match.group(1))

        for m2 in YAML_SUPERSEDES_RE.finditer(text):
            superseded.setdefault(m2.group(1), own_number)

    return superseded


def check_adr_frontmatter(decisions_dir: Path, repo_root: Path) -> list:
    """Every architecture/decisions/adr-*.md has real YAML frontmatter with
    non-empty id/title/date/status, id matching its own filename exactly
    (catches e.g. an uppercase ADR-0025 id on a lowercase-filed file, or a
    legacy id: decision-N left over from before this convention), and a
    status that's either one of ADR_STATUS_VALUES or a well-formed
    "superseded by ADR-NNNN" -- not a general "did this get backfilled"
    survey but a real, CI-enforced structural check (#1172 did the backfill
    by hand; this is what stops it from silently rotting)."""
    findings: list = []
    if not decisions_dir.is_dir():
        return findings

    for path in sorted(decisions_dir.glob("adr-*.md")):
        rel = path.relative_to(repo_root)
        text = path.read_text()

        if not text.lstrip().startswith("---"):
            findings.append(Finding(str(rel), "no YAML frontmatter (file does not start with `---`)"))
            continue

        fm, _ = frontmatter_and_body(text)

        for required_field in ("id", "title", "date", "status"):
            if not fm.get(required_field):
                findings.append(Finding(str(rel), f"frontmatter missing or empty `{required_field}`"))

        expected_id_match = ADR_FILENAME_ID_RE.match(path.name)
        expected_id = expected_id_match.group(1) if expected_id_match else None
        fm_id = fm.get("id", "")
        if expected_id and fm_id and fm_id != expected_id:
            findings.append(
                Finding(str(rel), f"frontmatter `id: {fm_id}` does not match filename (expected `{expected_id}`)")
            )

        status = fm.get("status", "")
        if status and status not in ADR_STATUS_VALUES and not ADR_SUPERSEDED_STATUS_RE.match(status):
            findings.append(
                Finding(
                    str(rel),
                    f"status `{status}` is not one of {sorted(ADR_STATUS_VALUES)} or a well-formed "
                    f"\"superseded by ADR-NNNN\"",
                )
            )

    return findings


def check_stale_process_prose(spec_files: list[Path], repo_root: Path) -> list:
    """Reject task-log language in published Architecture Spec prose.

    Issue and ADR references remain valid evidence and context. This narrowly
    targets the time-sensitive phrases found in the #1181 audit, leaving
    durable descriptions of current boundaries and tracked limitations alone.
    """
    findings: list = []
    overview = repo_root / "architecture" / "architecture.md"
    paths = [*spec_files, overview] if overview.exists() else spec_files
    for path in paths:
        text = path.read_text()
        match = STALE_PROCESS_PROSE_RE.search(text)
        if match:
            findings.append(
                Finding(
                    str(path.relative_to(repo_root)),
                    f"stale process narration `{match.group(0)}` belongs in issue history, not published Architecture Spec prose",
                )
            )
    return findings


# Mirrors metel-website's docusaurus.config.ts docs `exclude` list for
# architecture/: these sources are not published, so a relative link into them
# from a published page resolves in the repo but 404s on the site.
UNPUBLISHED_DIRS = ("decisions", "reports", "tools")
MD_LINK_RE = re.compile(r"(?<!!)\[([^\]]*)\]\(([^)\s]+)\)")
FENCE_RE = re.compile(r"```.*?```", re.DOTALL)
HEADING_RE = re.compile(r"^#{1,6}[ \t]+(.*?)[ \t]*$", re.MULTILINE)
EXPLICIT_ANCHOR_RE = re.compile(r"\{#([^}\s]+)\}")


def markdown_anchors(path: Path) -> set:
    """Every anchor a link into `path` can target: explicit `{#id}` anchors
    and the slug of each heading (lowercased, punctuation dropped, spaces to
    hyphens -- the github-slugger shape Docusaurus uses)."""
    text = path.read_text()
    anchors = set(EXPLICIT_ANCHOR_RE.findall(text))
    for heading in HEADING_RE.findall(FENCE_RE.sub("", text)):
        heading = EXPLICIT_ANCHOR_RE.sub("", heading)
        slug = re.sub(r"[^\w\s-]", "", re.sub(r"[`*_]", "", heading).lower()).strip()
        anchors.add(re.sub(r"\s+", "-", slug))
    return anchors


def _under_unpublished(path: Path, root: Path) -> bool:
    try:
        return path.resolve().relative_to(root.resolve()).parts[0] in UNPUBLISHED_DIRS
    except (ValueError, IndexError):
        return False


def check_links(repo_root: Path) -> list:
    """Every relative Markdown link under `architecture/` must resolve to a
    real file, and a `#fragment` must resolve to a real anchor in it
    (metel-core#1180). Cross-section navigation is part of the reader
    contract; a link into a page that does not exist (or an anchor that was
    renamed) is otherwise only a build-time warning on the website.
    External URLs are out of scope, as are code fences."""
    findings: list = []
    root = repo_root / "architecture"
    if not root.is_dir():
        return findings
    anchor_cache: dict = {}
    for path in sorted(root.rglob("*.md")):
        rel = path.relative_to(repo_root)
        text = FENCE_RE.sub("", path.read_text())
        for match in MD_LINK_RE.finditer(text):
            url = match.group(2)
            if url.startswith(("http://", "https://", "mailto:")):
                continue
            target_part, _, fragment = url.partition("#")
            target = path if not target_part else Path(os.path.normpath(path.parent / target_part))
            if not target.exists():
                findings.append(Finding(str(rel), f"link `{url}` points at a file that does not exist"))
                continue
            if _under_unpublished(target, root) and not _under_unpublished(path, root):
                findings.append(
                    Finding(
                        str(rel),
                        f"link `{url}` targets an unpublished source (the website excludes "
                        f"architecture/{'|'.join(UNPUBLISHED_DIRS)}/**); link its repository URL instead",
                    )
                )
                continue
            if fragment and target.suffix == ".md":
                if target not in anchor_cache:
                    anchor_cache[target] = markdown_anchors(target)
                if fragment not in anchor_cache[target]:
                    findings.append(Finding(str(rel), f"link `{url}` points at an anchor that does not exist"))
    return findings


def resolve_scope_anchor(scope: str, all_section_ids_by_file: dict, repo_root: Path) -> bool:
    if "#" not in scope:
        # A Language Spec page (one page of a chapter that is a directory) is its own scope: the only
        # anchor naming it is its title, which the rendered page does not have, so it is written bare.
        page = repo_root / scope
        return scope.startswith("reference/spec/") and scope.endswith(".md") and page.is_file()
    file_part, anchor = scope.split("#", 1)
    candidate = repo_root / file_part
    if not candidate.exists():
        return False
    return anchor in all_section_ids_by_file.get(candidate.resolve(), set())


QUOTED_FRONTMATTER_LINE_RE = re.compile(r'^[A-Za-z_]+:\s+"(?:[^"\\]|\\.)*"\s*$')


def check_frontmatter_quoting(path: Path, rel: Path) -> list:
    """A double-quoted frontmatter value must be one well-formed YAML string. The checker
    reads frontmatter with a regex, so an unescaped inner quote passes here and then
    breaks the website build ("can not read a block mapping entry")."""
    lines = path.read_text().splitlines()
    end = next((i for i in range(1, len(lines)) if lines[i].strip() == "---"), len(lines))
    return [
        Finding(f"{rel}:{i + 1}", "double-quoted frontmatter value has an unescaped `\"` inside it; escape it (`\\\"`) or rephrase (invalid YAML breaks the website build)")
        for i, line in enumerate(lines[1:end], 1)
        if re.match(r'^[A-Za-z_]+:\s+"', line) and not QUOTED_FRONTMATTER_LINE_RE.match(line)
    ]


def validate_record(
    path: Path,
    rel: Path,
    fm: dict,
    affects: list,
    resolution_text: str,
    prefix: str,
    id_re,
    seen_ids: dict,
    section_ids_by_file: dict,
    repo_root: Path,
) -> list:
    """Checks shared by every durable limitation-style record (`LIMIT-*`,
    `GAP-*`): required fields, filename/ID agreement, ID shape and
    uniqueness, disposition rules, scope anchor, and a non-empty `## Affects`.
    Kind-specific rules live with their own kind."""
    findings: list = check_frontmatter_quoting(path, rel)
    findings.extend(check_repro_fences(path, rel, path.read_text()))
    for required_field in ("id", "title", "scope", "owner", "discovered_by", "disposition"):
        if not fm.get(required_field):
            findings.append(Finding(str(rel), f"missing or empty frontmatter field `{required_field}`"))

    summary = fm.get("summary", "")
    if not summary:
        findings.append(Finding(str(rel), "missing or empty frontmatter field `summary` (the one-line row shown in the section list)"))
    elif len(summary) > SUMMARY_MAX_LENGTH:
        findings.append(Finding(str(rel), f"`summary` is {len(summary)} characters; keep it to one line of at most {SUMMARY_MAX_LENGTH}"))

    record_id = fm.get("id", "")
    expected_slug = record_id.lower() + ".md"
    if record_id and path.name != expected_slug:
        findings.append(Finding(str(rel), f"filename does not match `id: {record_id}` (expected `{expected_slug}`)"))

    if record_id:
        if not id_re.match(record_id):
            findings.append(Finding(str(rel), f"`{record_id}` does not match the {prefix}-<AREA>-<NNN> shape"))
        if record_id in seen_ids:
            findings.append(
                Finding(str(rel), f"duplicate {prefix}-* id `{record_id}` (also in {seen_ids[record_id]})")
            )
        else:
            seen_ids[record_id] = str(rel)

    disposition = fm.get("disposition", "")
    if disposition and disposition not in DISPOSITION_VALUES:
        findings.append(
            Finding(str(rel), f"disposition `{disposition}` is not one of {sorted(DISPOSITION_VALUES)}")
        )

    if disposition == "accepted" and not fm.get("review"):
        findings.append(
            Finding(str(rel), "disposition `accepted` requires a `review` date (ADR-0055 §4: an accepted temporary limitation requires a review-by date)")
        )

    if disposition == "resolved":
        if not resolution_text or resolution_text.lower().startswith("none yet"):
            findings.append(
                Finding(str(rel), "disposition `resolved` requires real exit evidence in `## Resolution`, not a placeholder")
            )

    scope = fm.get("scope", "")
    if scope and not resolve_scope_anchor(scope, section_ids_by_file, repo_root):
        findings.append(Finding(str(rel), f"`scope: {scope}` does not resolve to a real file+anchor"))

    if not affects:
        findings.append(Finding(str(rel), "`## Affects` lists no targets"))
    return findings


def scope_chapter(scope_path: str) -> str:
    """`declarations` for `reference/spec/declarations.md` and `reference/spec/declarations/aspects/dyn.md`."""
    parts = Path(scope_path).parts
    rest = parts[parts.index("spec") + 1 :] if "spec" in parts else parts[-1:]
    return rest[0][:-3] if len(rest) == 1 and rest[0].endswith(".md") else rest[0]


def chapter_page(language_spec_dir: Path, area: str) -> Path | None:
    """The page that carries a chapter's closing sections: `area.md`, or `area/index.md` when the chapter is split."""
    for candidate in (language_spec_dir / f"{area.lower()}.md", language_spec_dir / area.lower() / "index.md"):
        if candidate.is_file():
            return candidate
    return None


def language_spec_ids(language_spec_dir: Path) -> set:
    """Every explicit or heading anchor in the Language Spec chapters."""
    if not language_spec_dir.is_dir():
        return set()
    ids: set = set()
    for path in specindex.spec_files(language_spec_dir.parents[1]):
        ids |= markdown_anchors(path)
    return ids


def rfc_stage(rfcs_dir: Path, number: str):
    """The status (`integrated`, ...) of RFC `number`, its frontmatter `status:` field (RFCs sit
    directly in rfcs/, 2027-01-02), or None if no such RFC file exists."""
    for path in rfcs_dir.glob(f"rfc-{number}-*.md"):
        m = re.search(r"^status:\s*['\"]?([\w-]+)", path.read_text().split("\n---", 1)[0], re.M)
        return m.group(1) if m else ""
    return None


def gap_landed_rfc_warnings(gap_files: list, rfcs_dir: Path, repo_root: Path) -> list:
    """A `known` or `planned` gap whose `rfc:` field names only RFCs that are now
    integrated or implemented: the spec text those RFCs were to supply has
    landed, so the record is stale. Resolve it, or name in `rfc:` the RFC that
    still has to land for what remains. An `accepted` gap is deliberate and not
    flagged. Warnings, not findings: deciding what is left is a judgment."""
    warnings = []
    for path in gap_files:
        fm, _affects, _resolution = parse_limitation_file(path)
        if fm.get("disposition", "") not in ("known", "planned"):
            continue
        numbers = re.findall(r"RFC-(\d{4})", fm.get("rfc", "") or "", re.IGNORECASE)
        if not numbers:
            continue
        stages = {n: rfc_stage(rfcs_dir, n) for n in numbers}
        # A refused or superseded RFC carries no remaining work either.
        if all(st in RFC_LANDED_STAGES or st in RFC_CLOSED_STAGES for st in stages.values()):
            named = ", ".join(f"RFC-{n} ({st})" for n, st in stages.items())
            warnings.append(Finding(
                str(path.relative_to(repo_root)),
                f"no RFC in `rfc:` still has to land ({named}): resolve this {fm.get('disposition')} gap, "
                "or name the RFC that still has to land for what remains",
            ))
    return warnings


def known_gaps_section(text: str):
    """The body of a chapter's `## Known gaps` section, or None if absent."""
    m = KNOWN_GAPS_HEADING_RE.search(text)
    if not m:
        return None
    rest = text[m.end():]
    nxt = re.search(r"^## ", rest, re.MULTILINE)
    return (rest[: nxt.start()] if nxt else rest).strip()


def check_known_gaps_sections(language_spec_dir: Path, repo_root: Path) -> list:
    """Each Language Spec chapter ends with a `## Known gaps` heading whose only
    content is the records marker; the website renders the list from the
    `GAP-*` records (ADR-0057 §3, metel-core#1182)."""
    findings: list = []
    for area in GAP_AREAS:
        chapter = chapter_page(language_spec_dir, area)
        if chapter is None:
            continue
        rel = chapter.relative_to(repo_root)
        section = known_gaps_section(chapter.read_text())
        if section is None:
            findings.append(Finding(str(rel), "missing `## Known gaps` section (ADR-0057 §3)"))
        elif section != GAPS_MARKER:
            findings.append(Finding(str(rel), f"`## Known gaps` must hold only the `{GAPS_MARKER}` marker; the list is rendered from the GAP records"))
    return findings


HEALTH_PAGES = (
    ("status/architecture-health.md", "<!-- health:architecture -->"),
    ("status/language-health.md", "<!-- health:language -->"),
)


def check_health_pages(repo_root: Path) -> list:
    """The two Health pages hold a marker the website replaces with a report
    computed from the specs and records (metel-core#1182 follow-up)."""
    findings: list = []
    for rel, marker in HEALTH_PAGES:
        path = repo_root / rel
        if not path.is_file():
            continue
        if path.read_text().count(marker) != 1:
            findings.append(Finding(rel, f"must contain the `{marker}` marker exactly once"))
    return findings


def check_gap_records(
    gap_files: list,
    limit_records: list,
    all_arch_ids: dict,
    repo_root: Path,
    rfcs_dir: Path,
    language_spec_dir: Path,
) -> tuple:
    """`GAP-*` records (ADR-0057): a known, accepted gap in what the Language
    Spec specifies. Returns (findings, {gap id: (path, fm, affects)})."""
    findings: list = []
    gap_ids: dict = {}
    gaps: list = []

    spec_files = specindex.spec_files(language_spec_dir.parents[1]) if language_spec_dir.is_dir() else []
    anchors_by_file = {p.resolve(): markdown_anchors(p) for p in spec_files}
    all_spec_ids = set().union(*anchors_by_file.values()) if anchors_by_file else set()

    for path in gap_files:
        rel = path.relative_to(repo_root)
        fm, affects, resolution_text = parse_limitation_file(path)
        findings.extend(
            validate_record(path, rel, fm, affects, resolution_text, "GAP", GAP_ID_RE, gap_ids, anchors_by_file, repo_root)
        )
        gaps.append((path, fm, affects, resolution_text))

        record_id = fm.get("id", "")
        area = record_id.split("-")[1] if GAP_ID_RE.match(record_id) else None
        scope = fm.get("scope", "")
        if scope and not scope.startswith("reference/spec/"):
            findings.append(Finding(str(rel), f"`scope: {scope}` must point into `reference/spec/` (a GAP describes the Language Spec)"))
        elif area and scope and scope_chapter(scope.split("#", 1)[0]).upper() != area:
            findings.append(Finding(str(rel), f"`{record_id}` area `{area}` does not match the chapter its `scope` points into"))

        rfc_targets = [t for t in affects if RFC_REF_RE.match(t)]
        rule_targets = [t for t in affects if SPEC_RULE_ID_RE.match(t)]
        if affects and not rfc_targets and not rule_targets:
            findings.append(Finding(str(rel), "`## Affects` must name at least one Language Spec rule (`spec.*`) or RFC"))

        disposition = fm.get("disposition", "")
        stages = {}
        for target in affects:
            m = RFC_REF_RE.match(target)
            if m:
                stage = rfc_stage(rfcs_dir, m.group(1))
                if stage is None:
                    findings.append(Finding(str(rel), f"`affects` RFC `{target}` does not exist under rfcs/"))
                stages[target] = stage
        if disposition == "resolved" and not any(st in RFC_LANDED_STAGES for st in stages.values()):
            findings.append(
                Finding(str(rel), "disposition `resolved` requires an `affects` RFC at status integrated or implemented (a closed issue is not enough, ADR-0055 §4)")
            )
        if disposition == "planned" and not stages and not re.search(r"#\d+", resolution_text):
            findings.append(Finding(str(rel), "disposition `planned` requires an RFC in `affects` or an issue reference in `## Resolution`"))
        if disposition == "accepted" and not re.search(r"\b(?:ADR|RFC)-\d{4}\b|#\d+", resolution_text, re.IGNORECASE):
            findings.append(Finding(str(rel), "disposition `accepted` requires an accepting ADR, RFC or issue named in `## Resolution`"))

        for target in affects:
            if SPEC_RULE_ID_RE.match(target):
                if target not in all_spec_ids:
                    findings.append(Finding(str(rel), f"`affects` spec rule `{target}` does not exist in reference/spec/"))
            elif RFC_REF_RE.match(target) or LIMIT_ID_RE.match(target):
                continue
            elif target not in all_arch_ids and target not in gap_ids:
                findings.append(Finding(str(rel), f"`affects` target `{target}` does not exist"))

    # A GAP and a LIMIT that cite each other must do so in both directions.
    limit_affects = {fm.get("id"): (path, affects) for path, fm, affects, _ in limit_records}
    for path, fm, affects, _ in gaps:
        rel = path.relative_to(repo_root)
        gap_id = fm.get("id", "")
        for target in affects:
            if not LIMIT_ID_RE.match(target):
                continue
            if target not in limit_affects:
                findings.append(Finding(str(rel), f"`affects` LIMIT record `{target}` does not exist"))
            elif gap_id not in limit_affects[target][1]:
                findings.append(Finding(str(rel), f"`{target}` does not link back to `{gap_id}` in its `## Affects`"))
    for limit_id, (lpath, affects) in limit_affects.items():
        for target in affects:
            if GAP_ID_RE.match(target):
                gap = next((g for g in gaps if g[1].get("id") == target), None)
                if gap is None:
                    continue  # reported by the generic affects-target check
                if limit_id not in gap[2]:
                    findings.append(
                        Finding(str(lpath.relative_to(repo_root)), f"`{target}` does not link back to `{limit_id}` in its `## Affects`")
                    )
    findings.extend(check_known_gaps_sections(language_spec_dir, repo_root))
    return findings, {fm.get("id"): (p, fm, a) for p, fm, a, _ in gaps}


def tracked_issues(fm: dict) -> list[int]:
    """The issue numbers a record's `tracked_by` names (malformed entries are left to the structural check)."""
    out = []
    for ref in [r.strip() for r in str(fm.get("tracked_by") or "").split(",") if r.strip()]:
        m = TRACKED_BY_RE.match(ref)
        if m:
            out.append(int(m.group(1)))
    return out


def check_schedule_fields(records: list, repo_root: Path, rfcs_dir: Path) -> list:
    """`tracked_by` (`metel-core#N`, comma-separated for several) and `rfc` (`RFC-NNNN`, likewise) are
    optional on an active record, and meaningless on a finished one. A `planned` record must name the
    issue that tracks it, so that a tool, not a grep, can tell when the plan has gone stale
    (metel-core#1525). The retired `planned_for: vX.Y.Z` is refused: a version is chosen at a cut."""
    findings: list = []
    for path, fm in records:
        rel = path.relative_to(repo_root)
        if fm.get("planned_for"):
            findings.append(Finding(str(rel), "`planned_for` is retired: name the tracking issue in `tracked_by: metel-core#N` instead (its milestone is the schedule)"))
        tracked_by = fm.get("tracked_by")
        rfc = fm.get("rfc")
        if fm.get("disposition") == "planned" and not tracked_by:
            findings.append(Finding(str(rel), "a `planned` record must name its tracking issue in `tracked_by: metel-core#N`"))
        if fm.get("disposition") == "accepted" and tracked_by:
            findings.append(Finding(str(rel), "an `accepted` record is a deliberate boundary and has no plan: drop `tracked_by`, or make the record `planned` if the work is scheduled"))
        if not tracked_by and not rfc:
            continue
        if fm.get("disposition") in ("resolved", "superseded"):
            findings.append(Finding(str(rel), "`tracked_by` / `rfc` describe pending work; remove them from a resolved or superseded record"))
            continue
        for ref in [r.strip() for r in str(tracked_by or "").split(",") if r.strip()]:
            if not TRACKED_BY_RE.match(ref):
                findings.append(Finding(str(rel), f"`tracked_by` entry `{ref}` must look like `metel-core#1234`"))
        for ref in [r.strip() for r in (rfc or "").split(",") if r.strip()]:
            m = RFC_REF_RE.match(ref)
            if not m or not ref.startswith("RFC-"):
                findings.append(Finding(str(rel), f"`rfc` entry `{ref}` must look like `RFC-0071`"))
            elif rfc_stage(rfcs_dir, m.group(1)) is None:
                findings.append(Finding(str(rel), f"`rfc` entry `{ref}` does not exist under rfcs/"))
    return findings


def tracked_record_problems(records: list, repo_root: Path, resolver, unresolved=None):
    """(errors, warnings) for the issues `tracked_by` names, by their state on GitHub (metel-core#1525).
    An issue that does not exist is an error. A record whose every tracked issue is closed (the plan
    has gone stale: resolve the record or re-plan it) or whose open issue has no milestone (nobody
    scheduled it) is a warning, which the release gate treats as blocking. An unreachable GitHub never
    fails the everyday check, the same rule as for pending markers."""
    errors: list = []
    warnings: list = []
    for path, fm in records:
        if fm.get("disposition") in ("resolved", "superseded"):
            continue
        numbers = tracked_issues(fm)
        if not numbers:
            continue
        rel = str(path.relative_to(repo_root))
        infos = {}
        for n in numbers:
            info = resolver(n)
            if info is None:
                if unresolved is not None:
                    unresolved.append(n)
                continue
            if info.get("missing"):
                errors.append(Finding(rel, f"`tracked_by` names metel-core#{n}, which does not exist"))
                continue
            infos[n] = info
        if infos and all(i.get("state") != "open" for i in infos.values()):
            warnings.append(Finding(rel, "every issue in `tracked_by` is closed (" + ", ".join(f"metel-core#{n}" for n in infos) + "): resolve the record or re-plan it with a new tracking issue"))
        for n, i in infos.items():
            if i.get("state") == "open" and not i.get("milestone"):
                warnings.append(Finding(rel, f"`tracked_by` names metel-core#{n}, which has no milestone: a planned record must be scheduled"))
    return errors, warnings


REPRO_FENCE_RE = re.compile(r"^```metel([^\n]*)$", re.MULTILINE)
REPRO_ATTR_RE = re.compile(r"\brepro=(\S*)")
REPRO_VALUE_RE = re.compile(r"^(?:ok|[A-Z]\d{4})$")


def check_repro_fences(path: Path, rel: Path, text: str) -> list:
    """A record's executable reproduction is a ```metel fence carrying `repro=ok` or
    `repro=<diagnostic code>`; metel-core's `tools/check_record_repros.py` runs it. Here only the
    spelling is checked, so a typo cannot silently disable the check."""
    findings: list = []
    for m in REPRO_FENCE_RE.finditer(text):
        attr = REPRO_ATTR_RE.search(m.group(1))
        if attr and not REPRO_VALUE_RE.match(attr.group(1)):
            findings.append(Finding(str(rel), f"`repro={attr.group(1)}` must be `ok` or a diagnostic code like `T0002`"))
    return findings


ISSUE_CITATION_RE = re.compile(r"(?:metel-core)?(?<![\w/])#(\d{2,5})\b|metel-core#(\d{2,5})\b")


def resolution_citation_problems(records: list, repo_root: Path, resolver, unresolved=None) -> list:
    """Warnings for an active record whose `## Resolution` names issues but whose `tracked_by` does
    not (the plan lives only in prose, where `tracked_record_problems` cannot see it), and every one of
    those issues is closed. That is how a record outlives its plan: 9 of the 11 stale records found
    in the 2026-11 audit said "tracked as metel-core#N" in prose, with `tracked_by` empty, and N had
    long been closed. `records` are `(path, frontmatter, resolution_text)`. A record with a live
    `tracked_by`, a finished record, and an unreachable GitHub are all left alone."""
    warnings: list = []
    for path, fm, resolution in records:
        if fm.get("disposition") not in GAP_ACTIVE_DISPOSITIONS or fm.get("tracked_by") or fm.get("rfc"):
            continue
        numbers = sorted({int(a or b) for a, b in ISSUE_CITATION_RE.findall(resolution)})
        if not numbers:
            continue
        infos = {}
        for n in numbers:
            info = resolver(n)
            if info is None:
                if unresolved is not None:
                    unresolved.append(n)
                continue
            if not info.get("missing"):
                infos[n] = info
        if infos and len(infos) == len(numbers) and all(i.get("state") != "open" for i in infos.values()):
            warnings.append(Finding(
                str(path.relative_to(repo_root)),
                "`## Resolution` cites only closed issues (" + ", ".join(f"metel-core#{n}" for n in infos)
                + ") and `tracked_by` is empty: resolve the record, or re-plan it with a new tracking issue in `tracked_by`",
            ))
    return warnings


def check_spec_limit_markers(
    language_spec_dir: Path,
    gap_records: dict,
    limit_records: list,
    repo_root: Path,
    require_gap_citations: bool,
) -> list:
    """The `> **Gap** ID` / `> **Limitation** ID` markers in the Language Spec chapters
    (metel-core#1235): each cites an existing, active record of the kind its label
    names (a chapter may cite a gap that belongs to another chapter, as the type
    system's note on tuple aspects cites a declarations gap); and (once
    `require_gap_citations` is on) every active `GAP-*` is cited at least once in the
    chapter its own `scope` names."""
    findings: list = []
    active = GAP_ACTIVE_DISPOSITIONS
    gaps = {rid: fm for rid, (_, fm, _) in gap_records.items()}
    limits = {fm.get("id"): fm for _, fm, _, _ in limit_records}
    cited: dict = {}
    for path in specindex.spec_files(language_spec_dir.parents[1]) if language_spec_dir.is_dir() else []:
        if path.name.upper() == "STYLEGUIDE.MD":
            continue
        rel = path.relative_to(repo_root)
        text = FENCE_RE.sub("", path.read_text())
        for m in SPEC_LIMIT_MARKER_RE.finditer(text):
            label, record_id = m.group(1), m.group(2)
            prefix = record_id.split("-")[0]
            if MARKER_LABEL_FOR_PREFIX[prefix] != label:
                findings.append(Finding(str(rel), f"marker `{label}` cites `{record_id}`; use `{MARKER_LABEL_FOR_PREFIX[prefix]}` for a {prefix}-* record"))
                continue
            fm = (gaps if prefix == "GAP" else limits).get(record_id)
            if fm is None:
                findings.append(Finding(str(rel), f"marker cites `{record_id}`, which does not exist"))
                continue
            if fm.get("disposition") not in active:
                findings.append(Finding(str(rel), f"marker cites `{record_id}`, which is `{fm.get('disposition')}`; remove the marker (only active records are cited)"))
                continue
            if prefix == "GAP":
                cited.setdefault(record_id, set()).add(specindex.chapter_of(path, language_spec_dir.parents[1]))
    if require_gap_citations:
        for record_id, fm in gaps.items():
            chapter = Path(fm.get("scope", "").split("#", 1)[0])
            if fm.get("disposition") in active and scope_chapter(str(chapter)) not in cited.get(record_id, set()):
                findings.append(Finding(str(chapter), f"active `{record_id}` is not cited by a `> **Gap** {record_id}` marker in this chapter"))
    return findings


# `> **Pending** metel-core#1234 optional note` (metel-core#1418): "this part of the spec is not
# implemented yet, and an issue tracks it". It is for the transient case -- the spec text lands
# first and the code follows in the same milestone -- where a GAP/LIMIT record's lifecycle (disposition,
# owner, review, resolution) is out of proportion. The record kinds stay reserved for what is
# deliberately left in a released version. A marker is valid while its issue is open and has a
# milestone; a closed issue means the marker is stale and must go.
PENDING_MARKER_LINE_RE = re.compile(r"^>\s*\*\*Pending\*\*(.*)$", re.MULTILINE)
PENDING_MARKER_REF_RE = re.compile(r"^\s+(?:metel-lang/)?metel-core#(\d+)\b")
PENDING_REPO = "metel-lang/metel-core"


def gh_issue_resolver(number: int):
    """What `check_pending_markers` needs to know about `metel-core#N`: `{"state": "open"|"closed",
    "milestone": title or None}`, `{"missing": True}` when there is no such issue, or `None` when
    GitHub cannot be reached (no `gh`, no network, no token): an unreachable API never fails the
    check, the same rule the generator applies to an exemption's issue."""
    try:
        out = subprocess.run(
            ["gh", "issue", "view", str(number), "--repo", PENDING_REPO, "--json", "state,milestone"],
            capture_output=True, text=True, timeout=30,
        )
    except (OSError, subprocess.TimeoutExpired):
        return None
    if out.returncode != 0:
        lowered = out.stderr.lower()
        return {"missing": True} if "could not resolve" in lowered or "not found" in lowered else None
    try:
        data = json.loads(out.stdout)
    except json.JSONDecodeError:
        return None
    return {"state": str(data.get("state", "")).lower(), "milestone": (data.get("milestone") or {}).get("title")}


def pending_issue_problem(number: int, info: dict, what: str = "`> **Pending**`") -> str | None:
    """Why `what` citing metel-core#N is no longer valid, given the resolver's answer, or None.
    Valid while the issue exists, is open, and has a milestone (metel-core#1418)."""
    if info.get("missing"):
        return f"{what} cites metel-core#{number}, which does not exist"
    if info.get("state") != "open":
        return (
            f"{what} cites metel-core#{number}, which is {info.get('state')}: it is stale; remove it "
            f"(or convert it to a Gap/Limitation record if the part is deliberately left unimplemented)"
        )
    if not info.get("milestone"):
        return f"{what} cites metel-core#{number}, which has no milestone; a pending part must be scheduled"
    return None


def check_pending_markers(language_spec_dir: Path, repo_root: Path, resolver=None, unresolved=None) -> list:
    """The `> **Pending** metel-core#N` markers in the Language Spec chapters (metel-core#1418):
    well formed, and (when a `resolver` is given) the issue exists, is open, and has a
    milestone. A closed issue is a stale marker. Numbers the resolver could not reach are
    appended to `unresolved`, never reported as findings."""
    findings: list = []
    for path in specindex.spec_files(language_spec_dir.parents[1]) if language_spec_dir.is_dir() else []:
        if path.name.upper() == "STYLEGUIDE.MD":
            continue
        rel = str(path.relative_to(repo_root))
        text = FENCE_RE.sub("", path.read_text())
        for m in PENDING_MARKER_LINE_RE.finditer(text):
            ref = PENDING_MARKER_REF_RE.match(m.group(1))
            if not ref:
                findings.append(Finding(rel, "a `> **Pending**` marker must name its issue: `> **Pending** metel-core#1234`"))
                continue
            number = int(ref.group(1))
            if resolver is None:
                continue
            info = resolver(number)
            if info is None:
                if unresolved is not None:
                    unresolved.append(number)
                continue
            problem = pending_issue_problem(number, info)
            if problem:
                findings.append(Finding(rel, problem))
    return findings


# A requirement's claim is one or two sentences; rationale and history belong in the ADR it
# cites (metel-core#1234). Longer claims are flagged, warn-only.
CLAIM_SOFT_MAX = 300
CLAIM_RE = re.compile(r"^#####\s+Requirement\s+\{#([a-z0-9.\-]+)\}\s*\n+(.*?)\n\s*\n\|", re.MULTILINE | re.DOTALL)


def lint_claim_length(spec_dir: Path, repo_root: Path) -> list[Finding]:
    """Warn-only (metel-core#1234): a requirement claim longer than CLAIM_SOFT_MAX characters."""
    warnings: list[Finding] = []
    for path in sorted(spec_dir.glob("*.md")) if spec_dir.is_dir() else []:
        text = path.read_text()
        for m in CLAIM_RE.finditer(text):
            length = len(re.sub(r"\s+", " ", m.group(2)).strip())
            if length > CLAIM_SOFT_MAX:
                line = text[: m.start()].count("\n") + 1
                warnings.append(Finding(f"{path.relative_to(repo_root)}:{line}", f"`{m.group(1)}` claim is {length} characters (guideline {CLAIM_SOFT_MAX}); state it in one or two sentences and move rationale to the ADR it cites"))
    return warnings


# A skipped integration fixture marks a known-unsupported case (metel-core#1219): its
# `skip` string must name the LIMIT-* record tracking that gap, or say plainly that it is
# exempt (a case the Atlas deliberately does not track -- rare; grep for "exempt" in a
# finding to find one). The fixture corpus lives in metel-core (`metel-interpreter/tests`),
# one level up from a `docs/` submodule checkout -- unreachable from a bare metel-docs
# checkout, same structural gap `arch=[...]` cross-checking already documents; this only
# runs with `--core`.
FIXTURE_LIMIT_RE = re.compile(r"\bLIMIT-[A-Z0-9]+(?:-[A-Z0-9]+)*-\d{3}\b")
# `skip = "pending: #1234"` (metel-core#1514): the fixture is skipped only until an issue lands,
# the transient case. Valid while the issue is open and has a milestone; a closed issue means the
# skip must go (the fixture should pass now).
FIXTURE_PENDING_RE = re.compile(r"^\s*pending:\s*(?:metel-core)?#(\d+)\b", re.IGNORECASE)
EXEMPT_RE = re.compile(r"\bexempt\b", re.IGNORECASE)


def find_skipped_fixtures(core_root: Path) -> list[tuple[Path, str]]:
    """(path, skip reason) for every `skip = "..."` fixture under core_root's integration
    corpus, whether the key sits at the fixture's top level or under `[options]`."""
    sources = core_root / "metel-interpreter" / "tests" / "integration" / "sources"
    if not sources.is_dir():
        return []
    out = []
    for path in sorted(sources.rglob("*.toml")):
        try:
            data = tomllib.loads(path.read_text())
        except tomllib.TOMLDecodeError:
            continue
        reason = data.get("skip") or data.get("options", {}).get("skip")
        if reason:
            out.append((path, reason))
    return out


def check_skip_fixture_citations(
    core_root: Path, limit_records: list, repo_root: Path, resolver=None, unresolved=None
) -> tuple[list[Finding], list[Finding]]:
    """Findings: a skipped fixture cites a missing or inactive LIMIT-*, or cites neither a
    LIMIT-* nor "exempt". Warnings (not findings): an active LIMIT-* with no citing skip
    and no `metel-core#` reproduction named in its own `discovered_by`/Resolution text --
    unevidenced, not necessarily wrong, since a limitation can show up as a wrong answer
    rather than a skip."""
    findings: list = []
    limits = {fm.get("id"): (fm, resolution_text) for _, fm, _, resolution_text in limit_records}
    cited: set = set()

    for path, reason in find_skipped_fixtures(core_root):
        rel = path.relative_to(core_root)
        pending = FIXTURE_PENDING_RE.match(reason)
        if pending:
            number = int(pending.group(1))
            info = resolver(number) if resolver is not None else {"state": "open", "milestone": "(unchecked)"}
            if info is None:
                if unresolved is not None:
                    unresolved.append(number)
            else:
                problem = pending_issue_problem(number, info, f"`skip = \"pending: #{number}\"`")
                if problem:
                    findings.append(Finding(str(rel), problem))
            continue
        ids = FIXTURE_LIMIT_RE.findall(reason)
        if not ids:
            if not EXEMPT_RE.search(reason):
                findings.append(
                    Finding(str(rel), f"`skip` cites no LIMIT-* record and is not marked exempt: {reason!r}")
                )
            continue
        for record_id in ids:
            entry = limits.get(record_id)
            if entry is None:
                findings.append(Finding(str(rel), f"`skip` cites `{record_id}`, which does not exist"))
            elif entry[0].get("disposition") not in GAP_ACTIVE_DISPOSITIONS:
                findings.append(Finding(str(rel), f"`skip` cites `{record_id}`, which is `{entry[0].get('disposition')}`; an inactive record no longer explains a live skip"))
            else:
                cited.add(record_id)

    warnings: list = []
    for record_id, (fm, resolution_text) in limits.items():
        if fm.get("disposition") not in GAP_ACTIVE_DISPOSITIONS or record_id in cited:
            continue
        text = f"{fm.get('discovered_by', '')} {resolution_text}"
        if re.search(r"metel-core#\d+", text):
            continue
        warnings.append(Finding(record_id, "active limitation has no citing skipped fixture and names no metel-core# reproduction; unevidenced"))
    return findings, warnings


def pending_references(language_spec_dir: Path, repo_root: Path, core_root: Path | None = None) -> list[tuple[str, int]]:
    """Every pending reference in the tree as `(where, issue number)`: the `> **Pending**` markers
    in the Language Spec chapters and, with a metel-core checkout, the `skip = "pending: #N"`
    fixtures (metel-core#1514)."""
    refs: list[tuple[str, int]] = []
    for path in specindex.spec_files(language_spec_dir.parents[1]) if language_spec_dir.is_dir() else []:
        if path.name.upper() == "STYLEGUIDE.MD":
            continue
        text = FENCE_RE.sub("", path.read_text())
        for m in PENDING_MARKER_LINE_RE.finditer(text):
            ref = PENDING_MARKER_REF_RE.match(m.group(1))
            if ref:
                refs.append((str(path.relative_to(repo_root)), int(ref.group(1))))
    if core_root is not None:
        for path, reason in find_skipped_fixtures(core_root):
            pending = FIXTURE_PENDING_RE.match(reason)
            if pending:
                refs.append((str(path.relative_to(core_root)), int(pending.group(1))))
    return refs


def release_gate_findings(references, resolver, milestone: str) -> list[Finding]:
    """The release gate (metel-core#1514, run by `/cut-release`): a pending reference blocks the
    release while its issue is still open in the milestone being released, or has no milestone,
    or is gone, or cannot be verified. A part that is not done by release is either implemented
    (the marker leaves with the issue), moved to a later milestone, or converted to a Gap or
    Limitation record. An unreachable GitHub is a failure here, unlike in the everyday check: a
    gate cannot pass what it could not verify."""
    findings: list[Finding] = []
    for where, number in references:
        info = resolver(number)
        if info is None:
            findings.append(Finding(where, f"pending on metel-core#{number}, which could not be verified (GitHub not reachable); the release gate cannot pass an unverified pending part"))
            continue
        problem = pending_issue_problem(number, info, "a pending part")
        if problem:
            findings.append(Finding(where, problem))
        elif info.get("milestone") == milestone:
            findings.append(Finding(where, f"pending on metel-core#{number}, which is still open in {milestone}: implement it, move it to a later milestone, or convert the part to a Gap/Limitation record"))
    return findings


def scheduled_resolutions(repo_root: Path = REPO_ROOT) -> list:
    """(path, frontmatter, `## Resolution` text) of every gap and limitation record, for the release gate."""
    out = []
    for d in (repo_root / "architecture" / "limitations", repo_root / "architecture" / "gaps"):
        for path in sorted(d.glob("*.md")) if d.is_dir() else []:
            fm, _, resolution = parse_limitation_file(path)
            out.append((path, fm, resolution))
    return out


def scheduled_records(repo_root: Path = REPO_ROOT) -> list:
    """(path, frontmatter) of every gap and limitation record, for the release gate."""
    out = []
    for d in (repo_root / "architecture" / "limitations", repo_root / "architecture" / "gaps"):
        for path in sorted(d.glob("*.md")) if d.is_dir() else []:
            out.append((path, parse_limitation_file(path)[0]))
    return out


def tracked_gate_findings(records: list, repo_root: Path, resolver) -> list[Finding]:
    """The release gate's view of `tracked_by` (metel-core#1525): a plan gone stale blocks the cut,
    and so does an issue GitHub could not be asked about."""
    unresolved: list = []
    errors, warnings = tracked_record_problems(records, repo_root, resolver, unresolved)
    gate = errors + warnings
    for n in sorted(set(unresolved)):
        gate.append(Finding("architecture records", f"`tracked_by` names metel-core#{n}, which could not be verified (GitHub not reachable); the release gate cannot pass an unverified plan"))
    return gate


def run_checks(
    repo_root: Path = REPO_ROOT,
    spec_dir: Path = None,
    limitations_dir: Path = None,
    decisions_dir: Path = None,
    gaps_dir: Path = None,
    language_spec_dir: Path = None,
    rfcs_dir: Path = None,
    require_gap_citations: bool = None,
    pending_resolver=None,
    pending_unresolved: list = None,
    tracked_warnings: list = None,
) -> list[Finding]:
    spec_dir = spec_dir or (repo_root / "architecture" / "spec")
    limitations_dir = limitations_dir or (repo_root / "architecture" / "limitations")
    decisions_dir = decisions_dir or (repo_root / "architecture" / "decisions")
    gaps_dir = gaps_dir or (repo_root / "architecture" / "gaps")
    language_spec_dir = language_spec_dir or (repo_root / "reference" / "spec")
    rfcs_dir = rfcs_dir or (repo_root / "rfcs")
    findings: list[Finding] = []
    superseded_adrs = load_adr_supersessions(decisions_dir)
    findings.extend(check_adr_frontmatter(decisions_dir, repo_root))

    if not spec_dir.is_dir():
        findings.append(Finding(str(spec_dir), "directory does not exist"))
        return findings

    spec_files = sorted(spec_dir.glob("*.md"))
    limitation_files = sorted(limitations_dir.glob("*.md")) if limitations_dir.is_dir() else []
    findings.extend(check_stale_process_prose(spec_files, repo_root))
    findings.extend(check_links(repo_root))
    findings.extend(check_health_pages(repo_root))

    all_section_ids_by_file: dict = {}
    all_arch_ids: dict = {}
    known_limitations_by_file: dict = {}

    for path in spec_files:
        section_ids, requirements, known_limitations = parse_spec_file(path)
        all_section_ids_by_file[path.resolve()] = section_ids
        known_limitations_by_file[path] = known_limitations

        rel = path.relative_to(repo_root)
        if not section_ids:
            findings.append(Finding(str(rel), "no top-level `{#section-id}` heading anchor found"))

        if known_limitations is None:
            findings.append(
                Finding(
                    str(rel),
                    f"`## Known limitations` must hold only the `{LIMITATIONS_MARKER}` marker; the list is rendered from the LIMIT records",
                )
            )

        for req_id, fields in requirements:
            if req_id in all_arch_ids:
                findings.append(
                    Finding(
                        str(rel),
                        f"duplicate arch-* id `{req_id}` (also in {all_arch_ids[req_id]})",
                    )
                )
            else:
                all_arch_ids[req_id] = str(rel)

            if not ARCH_ID_RE.match(req_id):
                findings.append(Finding(str(rel), f"`{req_id}` does not match the arch.<path>.requirement-<N> shape"))

            for required_field in ("status", "owner", "specified by", "implements", "verified by", "related", "last_reviewed"):
                if not fields.get(required_field):
                    findings.append(Finding(str(rel), f"`{req_id}`: missing or empty `{required_field}` field"))

            # metel-core#1191: this only checks the field's *shape* -- whether
            # the code it points at has actually moved on since that commit
            # needs real git history (the metel-core checkout), which a bare
            # metel-docs checkout structurally can't reach; that half of the
            # check lives in generate_architecture_evidence.py instead, the
            # same split this file already documents for fixture-sidecar
            # `arch = [...]` cross-checking.
            last_reviewed = fields.get("last_reviewed", "")
            if last_reviewed and not LAST_REVIEWED_SHA_RE.match(last_reviewed.strip("`")):
                findings.append(
                    Finding(str(rel), f"`{req_id}`: `last_reviewed` (`{last_reviewed}`) is not a 7-40 character hex commit SHA")
                )

            status = fields.get("status", "").strip("`")
            if status and status not in STATUS_VALUES:
                findings.append(Finding(str(rel), f"`{req_id}`: status `{status}` is not one of {sorted(STATUS_VALUES)}"))

            specified_by = fields.get("specified by", "").strip("`")
            if specified_by:
                anchor = specified_by.lstrip("#")
                if anchor not in section_ids:
                    findings.append(
                        Finding(
                            str(rel),
                            f"`{req_id}`: `specified by` anchor `{specified_by}` does not resolve within this file",
                        )
                    )

            related = fields.get("related", "")
            for adr_match in ADR_REF_RE.finditer(related):
                number = adr_match.group(1)
                if number in superseded_adrs:
                    replacement = superseded_adrs[number]
                    by_text = f" by ADR-{replacement}" if replacement else ""
                    findings.append(
                        Finding(
                            str(rel),
                            f"`{req_id}`: `related` cites ADR-{number}, which is superseded{by_text}",
                        )
                    )

    all_limit_ids: dict = {}
    limitation_records = []

    for path in limitation_files:
        rel = path.relative_to(repo_root)
        fm, affects, resolution_text = parse_limitation_file(path)
        limitation_records.append((path, fm, affects, resolution_text))
        findings.extend(
            validate_record(
                path, rel, fm, affects, resolution_text, "LIMIT", LIMIT_ID_RE, all_limit_ids,
                all_section_ids_by_file, repo_root,
            )
        )

    gap_files = sorted(gaps_dir.glob("*.md")) if gaps_dir.is_dir() else []
    gap_findings, gap_records = check_gap_records(
        gap_files, limitation_records, all_arch_ids, repo_root, rfcs_dir, language_spec_dir
    )
    findings.extend(gap_findings)
    findings.extend(
        check_schedule_fields(
            [(p, fm) for p, fm, _, _ in limitation_records] + [(p, fm) for p, fm, _ in gap_records.values()],
            repo_root,
            rfcs_dir,
        )
    )
    if pending_resolver is not None:
        tracked_errors, tracked_stale = tracked_record_problems(
            [(p, fm) for p, fm, _, _ in limitation_records] + [(p, fm) for p, fm, _ in gap_records.values()],
            repo_root,
            pending_resolver,
            pending_unresolved,
        )
        findings.extend(tracked_errors)
        if tracked_warnings is not None:
            tracked_warnings.extend(tracked_stale)
            tracked_warnings.extend(
                resolution_citation_problems(
                    [(p, fm, res) for p, fm, _, res in limitation_records] + [(p, fm, parse_limitation_file(p)[2]) for p, fm, _ in gap_records.values()],
                    repo_root,
                    pending_resolver,
                    pending_unresolved,
                )
            )
    findings.extend(
        check_spec_limit_markers(
            language_spec_dir,
            gap_records,
            limitation_records,
            repo_root,
            REQUIRE_GAP_CITATIONS if require_gap_citations is None else require_gap_citations,
        )
    )

    findings.extend(check_pending_markers(language_spec_dir, repo_root, pending_resolver, pending_unresolved))

    # Cross-file: every `affects` entry, and every standardized
    # "Known limitations" link, must resolve to a real id that actually exists
    # somewhere in the corpus. The groups must agree with record disposition.
    for path, fm, affects, _ in limitation_records:
        rel = path.relative_to(repo_root)
        for target in affects:
            if SPEC_RULE_ID_RE.match(target):
                # A limitation may cite the Language Spec rule that specifies its
                # behaviour (for example when it turns out not to be a limitation).
                if target not in language_spec_ids(language_spec_dir):
                    findings.append(Finding(str(rel), f"`affects` spec rule `{target}` does not exist in reference/spec/"))
                continue
            if target not in all_arch_ids and target not in all_limit_ids and target not in gap_records:
                findings.append(Finding(str(rel), f"`affects` target `{target}` does not exist"))

    # A record only renders in the section of the page its `scope` names, so that
    # page must carry the marker.
    without_marker = {path.resolve() for path, marker in known_limitations_by_file.items() if marker is None}
    for path, fm, _, _ in limitation_records:
        scope_page = (repo_root / fm.get("scope", "").split("#", 1)[0]).resolve()
        if scope_page in without_marker:
            findings.append(Finding(str(path.relative_to(repo_root)), f"`scope` page has no `## Known limitations` marker, so this record never renders"))

    return findings


def main() -> int:
    p = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    p.add_argument("--check", action="store_true", help="CI gate: exit 1 on any finding")
    p.add_argument("--core", type=Path, help="a metel-core checkout, to also check skipped-fixture LIMIT-* citations (metel-core#1219)")
    p.add_argument(
        "--release-gate",
        metavar="MILESTONE",
        help="the release gate (metel-core#1514): fail while a pending marker or fixture cites an issue "
        "still open in MILESTONE, without a milestone, or that cannot be verified, and while a record's "
        "`tracked_by` plan has gone stale (metel-core#1525). Runs only this gate",
    )
    args = p.parse_args()

    if args.release_gate:
        refs = pending_references(LANGUAGE_SPEC_DIR, REPO_ROOT, args.core)
        gate = release_gate_findings(refs, gh_issue_resolver, args.release_gate)
        gate += tracked_gate_findings(scheduled_records(), REPO_ROOT, gh_issue_resolver)
        gate += resolution_citation_problems(scheduled_resolutions(), REPO_ROOT, gh_issue_resolver)
        scope = "spec markers" + (" and skipped fixtures" if args.core else " (pass --core to include skipped fixtures)")
        print(f"Release gate for {args.release_gate}: {len(refs)} pending reference(s) in {scope}.")
        for f in gate:
            print(f"  - {f}")
        print("Release gate: PASS" if not gate else f"Release gate: {len(gate)} blocking finding(s).")
        return 1 if gate else 0

    pending_unresolved: list = []
    tracked_warnings: list = []
    findings = run_checks(pending_resolver=gh_issue_resolver, pending_unresolved=pending_unresolved, tracked_warnings=tracked_warnings)

    limitation_records_for_fixtures = [
        (path, *parse_limitation_file(path)) for path in sorted(LIMITATIONS_DIR.glob("*.md"))
    ] if LIMITATIONS_DIR.is_dir() else []
    fixture_warnings: list = []
    if args.core:
        fixture_findings, fixture_warnings = check_skip_fixture_citations(
            args.core, limitation_records_for_fixtures, REPO_ROOT, gh_issue_resolver, pending_unresolved
        )
        findings.extend(fixture_findings)

    spec_count = len(list(SPEC_DIR.glob("*.md"))) if SPEC_DIR.is_dir() else 0
    limit_count = len(list(LIMITATIONS_DIR.glob("*.md"))) if LIMITATIONS_DIR.is_dir() else 0
    gap_count = len(list(GAPS_DIR.glob("*.md"))) if GAPS_DIR.is_dir() else 0
    print(f"Checked {spec_count} spec file(s), {limit_count} limitation record(s), {gap_count} gap record(s).")
    print("Fixture-sidecar arch=[...] cross-checking: skipped (fixture corpus lives in metel-core, not reachable from a bare metel-docs checkout -- same degrade rfc-check.yml already documents for RFC coverage).")
    if args.core:
        print(f"Skipped-fixture LIMIT-* citations: checked against {args.core}.")
    else:
        print("Skipped-fixture LIMIT-* citations: skipped (needs --core; same structural gap as the arch=[...] cross-check above).")

    warnings = lint_claim_length(SPEC_DIR, REPO_ROOT) + fixture_warnings + tracked_warnings
    if GAPS_DIR.is_dir():
        warnings += gap_landed_rfc_warnings(sorted(GAPS_DIR.glob("*.md")), RFCS_DIR, REPO_ROOT)
    if pending_unresolved:
        print(
            "Issue state (pending markers, skipped fixtures, `tracked_by`) not checked for "
            + ", ".join(f"metel-core#{n}" for n in sorted(set(pending_unresolved)))
            + " (GitHub not reachable from here; an unreachable API never fails the check)."
        )
    if warnings:
        print(f"\n{len(warnings)} warning(s) (do not fail the check):")
        for w in warnings:
            print(f"  - {w}")
            if os.environ.get("GITHUB_ACTIONS"):
                file, _, line = w.source.partition(":")
                print(f"::warning file={file},line={line}::{w.message}")

    if not findings:
        print("No findings.")
        return 0

    print(f"\n{len(findings)} finding(s):")
    for f in findings:
        print(f"  - {f}")

    if args.check:
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
