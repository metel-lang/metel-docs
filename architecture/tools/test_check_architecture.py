#!/usr/bin/env python3
"""Regression tests for check_architecture.py (metel-core#1162).

Builds a synthetic minimal architecture/{spec,limitations}/ tree per test
case rather than depending on the real corpus, so these stay meaningful even
as real content changes. Each "broken" case exists because the acceptance
criteria for #1162 requires a deliberately-broken reference to produce a
reported finding, not a silent pass -- this is that requirement checked in
CI on every future change, not just a one-off manual run.
"""

import shutil
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import check_architecture as ca

VALID_SPEC = """# Resolution {#resolution}

Intro prose.

##### Requirement {#arch.resolution.requirement-1}

Some claim.

| Field | Value |
|---|---|
| `status` | `implemented` |
| `owner` | `metel-frontend` |
| `specified by` | `#resolution` |
| `implements` | `metel-frontend/src/identity.rs` |
| `verified by` | `metel-frontend/src/identity/tests.rs::some_test` |
| `related` | ADR-0054 |
| `last_reviewed` | 0123456789ab |

## Known limitations

<!-- records:limitations -->
"""

VALID_LIMITATION = """---
id: LIMIT-RESOLUTION-001
title: "Example limitation"
summary: "An example limitation."
scope: "architecture/spec/resolution.md#resolution"
owner: metel-frontend
discovered_by: "a test"
disposition: known
review: null
---

## Limitation

Some limitation.

## Impact

Some impact.

## Affects

- `arch.resolution.requirement-1`

## Resolution

None yet.
"""


class ArchitectureCorpusCase(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp())
        self.spec_dir = self.tmp / "architecture" / "spec"
        self.limitations_dir = self.tmp / "architecture" / "limitations"
        self.decisions_dir = self.tmp / "architecture" / "decisions"
        self.spec_dir.mkdir(parents=True)
        self.limitations_dir.mkdir(parents=True)
        self.decisions_dir.mkdir(parents=True)

    def tearDown(self):
        shutil.rmtree(self.tmp, ignore_errors=True)

    def write_corpus(self, spec_text=VALID_SPEC, limitation_text=VALID_LIMITATION):
        (self.spec_dir / "resolution.md").write_text(spec_text)
        if limitation_text is not None:
            (self.limitations_dir / "limit-resolution-001.md").write_text(limitation_text)

    def write_adr(self, filename: str, text: str):
        (self.decisions_dir / filename).write_text(text)

    def run_checks(self, **kwargs):
        # The synthetic corpora do not cite their gaps; the citation rule has its own tests.
        kwargs.setdefault("require_gap_citations", False)
        return ca.run_checks(
            repo_root=self.tmp,
            spec_dir=self.spec_dir,
            limitations_dir=self.limitations_dir,
            decisions_dir=self.decisions_dir,
            gaps_dir=self.tmp / "architecture" / "gaps",
            language_spec_dir=self.tmp / "reference" / "spec",
            rfcs_dir=self.tmp / "rfcs",
            **kwargs,
        )


class CheckArchitectureTests(ArchitectureCorpusCase):
    def test_valid_corpus_has_no_findings(self):
        self.write_corpus()
        findings = self.run_checks()
        self.assertEqual([], [str(f) for f in findings])

    def test_dangling_specified_by_anchor_is_a_finding(self):
        broken = VALID_SPEC.replace("| `specified by` | `#resolution` |", "| `specified by` | `#nonexistent` |")
        self.write_corpus(spec_text=broken)
        findings = [str(f) for f in self.run_checks()]
        self.assertTrue(any("does not resolve within this file" in f for f in findings), findings)

    def test_duplicate_arch_id_is_a_finding(self):
        doubled = VALID_SPEC + "\n" + VALID_SPEC
        self.write_corpus(spec_text=doubled)
        findings = [str(f) for f in self.run_checks()]
        self.assertTrue(any("duplicate arch-* id" in f for f in findings), findings)

    def test_accepted_without_review_is_a_finding(self):
        broken = VALID_LIMITATION.replace("disposition: known", "disposition: accepted")
        self.write_corpus(limitation_text=broken)
        findings = [str(f) for f in self.run_checks()]
        self.assertTrue(any("requires a `review` date" in f for f in findings), findings)

    def test_resolved_with_placeholder_resolution_is_a_finding(self):
        broken = VALID_LIMITATION.replace("disposition: known", "disposition: resolved")
        self.write_corpus(limitation_text=broken)
        findings = [str(f) for f in self.run_checks()]
        self.assertTrue(any("real exit evidence" in f for f in findings), findings)

    def test_resolved_with_real_evidence_is_not_a_finding_for_that_rule(self):
        fixed = VALID_LIMITATION.replace("disposition: known", "disposition: resolved").replace(
            "## Resolution\n\nNone yet.\n", "## Resolution\n\nFixed by #999, verified by some_test.\n"
        )
        self.write_corpus(limitation_text=fixed)
        findings = [str(f) for f in self.run_checks()]
        self.assertFalse(any("real exit evidence" in f for f in findings), findings)

    def test_affects_target_that_does_not_exist_is_a_finding(self):
        broken = VALID_LIMITATION.replace(
            "- `arch.resolution.requirement-1`", "- `arch.resolution.requirement-999`"
        )
        self.write_corpus(limitation_text=broken)
        findings = [str(f) for f in self.run_checks()]
        self.assertTrue(any("does not exist" in f for f in findings), findings)

    def test_malformed_limit_id_is_a_finding(self):
        broken = VALID_LIMITATION.replace("id: LIMIT-RESOLUTION-001", "id: LIMIT-resolution-001")
        self.write_corpus(limitation_text=broken)
        findings = [str(f) for f in self.run_checks()]
        self.assertTrue(any("does not match the LIMIT-<AREA>-<NNN> shape" in f for f in findings), findings)

    def test_stale_process_narration_is_a_finding(self):
        self.write_corpus()
        (self.tmp / "architecture" / "architecture.md").write_text(
            "# Architecture\n\nThe limitation inventory runs next in the chain.\n"
        )
        findings = [str(f) for f in self.run_checks()]
        self.assertTrue(any("stale process narration" in f for f in findings), findings)

    def test_known_limitations_must_hold_only_the_marker(self):
        broken = VALID_SPEC.replace("<!-- records:limitations -->", "- a hand-written list item")
        self.write_corpus(spec_text=broken)
        findings = [str(f) for f in self.run_checks()]
        self.assertTrue(any("must hold only the `<!-- records:limitations -->` marker" in f for f in findings), findings)

    def test_record_summary_is_required(self):
        self.write_corpus(limitation_text=VALID_LIMITATION.replace('summary: "An example limitation."\n', ""))
        findings = [str(f) for f in self.run_checks()]
        self.assertTrue(any("missing or empty frontmatter field `summary`" in f for f in findings), findings)

    def test_overlong_summary_is_a_finding(self):
        long = VALID_LIMITATION.replace("An example limitation.", "x" * (ca.SUMMARY_MAX_LENGTH + 1))
        self.write_corpus(limitation_text=long)
        findings = [str(f) for f in self.run_checks()]
        self.assertTrue(any("keep it to one line" in f for f in findings), findings)

    def test_record_whose_scope_page_lacks_the_marker_is_a_finding(self):
        page = VALID_SPEC[: VALID_SPEC.index("## Known limitations")]
        self.write_corpus(spec_text=page)
        findings = [str(f) for f in self.run_checks()]
        self.assertTrue(any("never renders" in f for f in findings), findings)

    def test_missing_last_reviewed_is_a_finding(self):
        broken = VALID_SPEC.replace("| `last_reviewed` | 0123456789ab |\n", "")
        self.write_corpus(spec_text=broken)
        findings = [str(f) for f in self.run_checks()]
        self.assertTrue(any("missing or empty `last_reviewed`" in f for f in findings), findings)

    def test_malformed_last_reviewed_is_a_finding(self):
        broken = VALID_SPEC.replace("| `last_reviewed` | 0123456789ab |", "| `last_reviewed` | not-a-sha |")
        self.write_corpus(spec_text=broken)
        findings = [str(f) for f in self.run_checks()]
        self.assertTrue(any("is not a 7-40 character hex commit SHA" in f for f in findings), findings)

    def write_page(self, name: str, text: str):
        (self.tmp / "architecture" / name).write_text(text)

    def test_link_to_a_missing_file_is_a_finding(self):
        self.write_corpus()
        self.write_page("overview.md", "See [the index](spec/index.md).\n")
        findings = [str(f) for f in self.run_checks()]
        self.assertTrue(any("points at a file that does not exist" in f and "spec/index.md" in f for f in findings), findings)

    def test_link_to_a_missing_anchor_is_a_finding(self):
        self.write_corpus()
        self.write_page("overview.md", "See [x](spec/resolution.md#no-such-anchor).\n")
        findings = [str(f) for f in self.run_checks()]
        self.assertTrue(any("points at an anchor that does not exist" in f for f in findings), findings)

    def test_valid_links_are_not_findings(self):
        self.write_corpus()
        self.write_page(
            "overview.md",
            "# Overview {#overview}\n\nSee [claim](spec/resolution.md#arch.resolution.requirement-1), "
            "[section](spec/resolution.md#resolution), [heading](spec/resolution.md#known-limitations), "
            "[here](#overview), [ext](https://example.com/x#y), and ```[fenced](nope.md)```.\n",
        )
        findings = [str(f) for f in self.run_checks()]
        self.assertFalse(any("does not exist" in f and "overview" in f for f in findings), findings)

    def test_published_page_linking_an_unpublished_adr_is_a_finding(self):
        self.write_corpus()
        self.write_adr("adr-0054-x.md", "---\nid: adr-0054\ntitle: \"X\"\ndate: '2026-01-01'\nstatus: accepted\n---\n\nBody.\n")
        self.write_page("overview.md", "See [the ADR](decisions/adr-0054-x.md).\n")
        findings = [str(f) for f in self.run_checks()]
        self.assertTrue(any("targets an unpublished source" in f for f in findings), findings)

    def test_an_unpublished_page_may_link_other_unpublished_pages(self):
        self.write_corpus()
        self.write_adr("adr-0001-a.md", "---\nid: adr-0001\ntitle: \"A\"\ndate: '2026-01-01'\nstatus: accepted\n---\n\nSee [b](adr-0002-b.md).\n")
        self.write_adr("adr-0002-b.md", "---\nid: adr-0002\ntitle: \"B\"\ndate: '2026-01-01'\nstatus: accepted\n---\n\nBody.\n")
        findings = [str(f) for f in self.run_checks()]
        self.assertFalse(any("unpublished" in f for f in findings), findings)

    def test_missing_spec_dir_reports_one_finding_not_a_crash(self):
        shutil.rmtree(self.spec_dir)
        findings = self.run_checks()
        self.assertEqual(1, len(findings))
        self.assertIn("does not exist", str(findings[0]))

    def test_related_citing_a_yaml_superseded_adr_is_a_finding(self):
        self.write_adr(
            "adr-0019-old.md",
            "---\nid: adr-0019\nstatus: superseded by ADR-0029\n---\n\nOld.\n",
        )
        self.write_adr(
            "adr-0029-new.md",
            "---\nid: adr-0029\nsupersedes: adr-0019\n---\n\nNew.\n",
        )
        broken = VALID_SPEC.replace("| `related` | ADR-0054 |", "| `related` | ADR-0019 |")
        self.write_corpus(spec_text=broken)
        findings = [str(f) for f in self.run_checks()]
        self.assertTrue(any("cites ADR-0019, which is superseded by ADR-0029" in f for f in findings), findings)

    def test_related_citing_a_plain_status_superseded_adr_is_a_finding(self):
        self.write_adr(
            "adr-0016-old.md",
            "# ADR-0016: Old Thing\n\n**Status:** Superseded by ADR-0028\n\nOld.\n",
        )
        broken = VALID_SPEC.replace("| `related` | ADR-0054 |", "| `related` | ADR-0016 |")
        self.write_corpus(spec_text=broken)
        findings = [str(f) for f in self.run_checks()]
        self.assertTrue(any("cites ADR-0016, which is superseded by ADR-0028" in f for f in findings), findings)

    def test_related_citing_a_current_adr_is_not_a_finding(self):
        self.write_adr("adr-0054-current.md", "---\nid: adr-0054\nstatus: accepted\n---\n\nCurrent.\n")
        self.write_corpus()
        findings = [str(f) for f in self.run_checks()]
        self.assertFalse(any("is superseded" in f for f in findings), findings)

    def test_adr_with_no_frontmatter_is_a_finding(self):
        self.write_adr("adr-0001-old-style.md", "# ADR-0001: Old Style\n\n**Status:** Accepted\n")
        self.write_corpus()
        findings = [str(f) for f in self.run_checks()]
        self.assertTrue(any("no YAML frontmatter" in f for f in findings), findings)

    def test_adr_id_not_matching_filename_is_a_finding(self):
        self.write_adr(
            "adr-0002-mismatch.md",
            "---\nid: ADR-0099\ntitle: \"X\"\ndate: '2026-01-01'\nstatus: accepted\n---\n\nBody.\n",
        )
        self.write_corpus()
        findings = [str(f) for f in self.run_checks()]
        self.assertTrue(any("does not match filename" in f for f in findings), findings)

    def test_adr_missing_required_field_is_a_finding(self):
        self.write_adr(
            "adr-0003-no-date.md",
            "---\nid: adr-0003\ntitle: \"X\"\nstatus: accepted\n---\n\nBody.\n",
        )
        self.write_corpus()
        findings = [str(f) for f in self.run_checks()]
        self.assertTrue(any("missing or empty `date`" in f for f in findings), findings)

    def test_adr_unrecognized_status_is_a_finding(self):
        self.write_adr(
            "adr-0003-bad-status.md",
            "---\nid: adr-0003\ntitle: \"X\"\ndate: '2026-01-01'\nstatus: banana\n---\n\nBody.\n",
        )
        self.write_corpus()
        findings = [str(f) for f in self.run_checks()]
        self.assertTrue(any("is not one of" in f and "banana" in f for f in findings), findings)

    def test_adr_well_formed_superseded_status_is_not_a_finding(self):
        self.write_adr(
            "adr-0004-good.md",
            "---\nid: adr-0004\ntitle: \"X\"\ndate: '2026-01-01'\nstatus: superseded by ADR-0005\n---\n\nBody.\n",
        )
        self.write_corpus()
        findings = [str(f) for f in self.run_checks()]
        self.assertFalse(any("adr-0004-good.md" in f for f in findings), findings)

    def test_limit_discovered_by_citing_a_superseded_adr_is_exempt(self):
        # LIMIT-*'s discovered_by is historical (who originally found/documented
        # the limitation) -- citing an ADR that's since been superseded there is
        # expected, not a bug, unlike an arch-* requirement's `related` field.
        self.write_adr(
            "adr-0027-old.md",
            "---\nid: adr-0027\nstatus: superseded by adr-0039\n---\n\nOld.\n",
        )
        broken = VALID_LIMITATION.replace('discovered_by: "a test"', 'discovered_by: "ADR-0027"')
        self.write_corpus(limitation_text=broken)
        findings = [str(f) for f in self.run_checks()]
        self.assertFalse(any("is superseded" in f for f in findings), findings)


LANGUAGE_SPEC = """# Types

##### Legality Rule {#spec.types.generics.legality-1}

A rule.
"""

VALID_GAP = """---
id: GAP-TYPES-001
title: "Function parameters are monotypes"
summary: "A one-line summary."
scope: "reference/spec/types.md#spec.types.generics.legality-1"
owner: language
discovered_by: "a test"
disposition: known
review: null
---

## Gap

Some gap.

## Impact

Some impact.

## Affects

- `spec.types.generics.legality-1`

## Resolution

None yet.
"""


class HealthPageTests(ArchitectureCorpusCase):
    def test_health_page_needs_its_marker(self):
        self.write_corpus()
        (self.tmp / "status").mkdir(exist_ok=True)
        (self.tmp / "status" / "architecture-health.md").write_text("# Architecture Health\n")
        findings = [str(f) for f in self.run_checks()]
        self.assertTrue(any("health:architecture" in f for f in findings), findings)

    def test_health_page_with_its_marker_passes(self):
        self.write_corpus()
        (self.tmp / "status").mkdir(exist_ok=True)
        (self.tmp / "status" / "architecture-health.md").write_text("# Architecture Health\n\n<!-- health:architecture -->\n")
        self.assertEqual([], [str(f) for f in self.run_checks()])


class GapRecordTests(ArchitectureCorpusCase):
    """ADR-0057 `GAP-*` records (architecture/gaps/), validated by the same
    checker as `LIMIT-*` with Language-Spec-specific rules."""

    def write_gap_corpus(self, gap_text=VALID_GAP, gap_name="gap-types-001.md", limitation_text=None):
        self.write_corpus(limitation_text=limitation_text if limitation_text is not None else VALID_LIMITATION)
        (self.tmp / "reference" / "spec").mkdir(parents=True, exist_ok=True)
        (self.tmp / "reference" / "spec" / "types.md").write_text(LANGUAGE_SPEC + self.known_gaps_for(gap_text))
        gaps = self.tmp / "architecture" / "gaps"
        gaps.mkdir(parents=True, exist_ok=True)
        (gaps / gap_name).write_text(gap_text)

    @staticmethod
    def known_gaps_for(gap_text):
        """The chapter's `## Known gaps` section: only the records marker."""
        return "\n## Known gaps\n\n" + ca.GAPS_MARKER + "\n"

    def write_rfc(self, stage, number="0122"):
        d = self.tmp / "rfcs"
        d.mkdir(parents=True, exist_ok=True)
        (d / f"rfc-{number}-x.md").write_text(f"---\nid: rfc-{number}\nstatus: {stage}\n---\n# rfc\n")

    def findings(self):
        return [str(f) for f in self.run_checks()]

    def test_valid_gap_has_no_findings(self):
        self.write_gap_corpus()
        self.assertEqual([], self.findings())

    def landed_warnings(self, disposition, stage):
        text = VALID_GAP.replace("disposition: known", f"disposition: {disposition}\nrfc: RFC-0122")
        self.write_gap_corpus(gap_text=text)
        self.write_rfc(stage)
        gaps = sorted((self.tmp / "architecture" / "gaps").glob("*.md"))
        return [str(w) for w in ca.gap_landed_rfc_warnings(gaps, self.tmp / "rfcs", self.tmp)]

    def test_a_known_gap_whose_rfcs_all_landed_is_warned_about(self):
        warnings = self.landed_warnings("known", "integrated")
        self.assertEqual(1, len(warnings))
        self.assertIn("no RFC in `rfc:` still has to land", warnings[0])

    def test_a_gap_whose_rfc_has_not_landed_or_that_is_accepted_is_not(self):
        self.assertEqual([], self.landed_warnings("known", "accepted"))
        self.assertEqual([], self.landed_warnings("accepted", "implemented"))

    def test_a_refused_rfc_is_no_remaining_work(self):
        self.assertEqual(1, len(self.landed_warnings("known", "refused")))

    def test_unknown_area_is_a_finding(self):
        text = VALID_GAP.replace("GAP-TYPES-001", "GAP-WIDGETS-001")
        self.write_gap_corpus(gap_text=text, gap_name="gap-widgets-001.md")
        self.assertTrue(any("does not match the GAP-<AREA>-<NNN> shape" in f for f in self.findings()))

    def test_scope_outside_language_spec_is_a_finding(self):
        text = VALID_GAP.replace("reference/spec/types.md#spec.types.generics.legality-1", "architecture/spec/resolution.md#resolution")
        self.write_gap_corpus(gap_text=text)
        self.assertTrue(any("must point into `reference/spec/`" in f for f in self.findings()))

    def test_area_must_match_scope_chapter(self):
        text = VALID_GAP.replace("GAP-TYPES-001", "GAP-FUNCTIONS-001")
        self.write_gap_corpus(gap_text=text, gap_name="gap-functions-001.md")
        self.assertTrue(any("does not match the chapter" in f for f in self.findings()))

    def test_dangling_scope_anchor_is_a_finding(self):
        text = VALID_GAP.replace("legality-1\"", "legality-9\"")
        self.write_gap_corpus(gap_text=text)
        self.assertTrue(any("does not resolve to a real file+anchor" in f for f in self.findings()))

    def test_affects_unknown_spec_rule_is_a_finding(self):
        text = VALID_GAP.replace("- `spec.types.generics.legality-1`", "- `spec.types.generics.legality-9`")
        self.write_gap_corpus(gap_text=text)
        self.assertTrue(any("spec rule `spec.types.generics.legality-9` does not exist" in f for f in self.findings()))

    def test_affects_needs_a_spec_rule_or_rfc(self):
        text = VALID_GAP.replace("- `spec.types.generics.legality-1`", "- `arch.resolution.requirement-1`")
        self.write_gap_corpus(gap_text=text)
        self.assertTrue(any("at least one Language Spec rule" in f for f in self.findings()))

    def test_affects_missing_rfc_is_a_finding(self):
        text = VALID_GAP.replace("- `spec.types.generics.legality-1`", "- `spec.types.generics.legality-1`\n- `RFC-0122`")
        self.write_gap_corpus(gap_text=text)
        self.assertTrue(any("RFC `RFC-0122` does not exist" in f for f in self.findings()))

    def test_resolved_needs_a_landed_rfc(self):
        text = VALID_GAP.replace("disposition: known", "disposition: resolved").replace(
            "- `spec.types.generics.legality-1`", "- `spec.types.generics.legality-1`\n- `RFC-0122`"
        ).replace("None yet.", "Landed via the RFC.")
        self.write_rfc("under-review")
        self.write_gap_corpus(gap_text=text)
        self.assertTrue(any("requires an `affects` RFC at status integrated or implemented" in f for f in self.findings()))

    def test_resolved_with_landed_rfc_passes(self):
        text = VALID_GAP.replace("disposition: known", "disposition: resolved").replace(
            "- `spec.types.generics.legality-1`", "- `spec.types.generics.legality-1`\n- `RFC-0122`"
        ).replace("None yet.", "Landed via the RFC.")
        self.write_rfc("integrated")
        self.write_gap_corpus(gap_text=text)
        self.assertEqual([], self.findings())

    def test_planned_needs_an_rfc_or_issue(self):
        text = VALID_GAP.replace("disposition: known", "disposition: planned").replace("review: null", "tracked_by: metel-core#239\nreview: null")
        self.write_gap_corpus(gap_text=text)
        self.assertTrue(any("`planned` requires an RFC" in f for f in self.findings()))
        ok = text.replace("None yet.", "Tracked as #239.")
        self.write_gap_corpus(gap_text=ok)
        self.assertEqual([], self.findings())

    def test_accepted_needs_an_accepting_reference(self):
        text = VALID_GAP.replace("disposition: known", "disposition: accepted").replace("review: null", "review: 2027-01-01")
        self.write_gap_corpus(gap_text=text)
        self.assertTrue(any("requires an accepting ADR, RFC or issue" in f for f in self.findings()))
        ok = text.replace("None yet.", "Accepted per ADR-0057.")
        self.write_gap_corpus(gap_text=ok)
        self.assertEqual([], self.findings())

    def _linked_gap(self):
        return VALID_GAP.replace("- `spec.types.generics.legality-1`", "- `spec.types.generics.legality-1`\n- `LIMIT-RESOLUTION-001`")

    def test_gap_limit_link_must_be_reciprocal(self):
        self.write_gap_corpus(gap_text=self._linked_gap())
        self.assertTrue(any("`LIMIT-RESOLUTION-001` does not link back to `GAP-TYPES-001`" in f for f in self.findings()))

    def test_limit_gap_link_must_be_reciprocal(self):
        limit = VALID_LIMITATION.replace("- `arch.resolution.requirement-1`", "- `arch.resolution.requirement-1`\n- `GAP-TYPES-001`")
        self.write_gap_corpus(limitation_text=limit)
        self.assertTrue(any("`GAP-TYPES-001` does not link back to `LIMIT-RESOLUTION-001`" in f for f in self.findings()))

    def test_limitation_may_cite_a_language_spec_rule(self):
        limit = VALID_LIMITATION.replace("- `arch.resolution.requirement-1`", "- `arch.resolution.requirement-1`\n- `spec.types.generics.legality-1`")
        self.write_gap_corpus(limitation_text=limit)
        self.assertEqual([], self.findings())

    def test_limitation_citing_a_missing_spec_rule_is_a_finding(self):
        limit = VALID_LIMITATION.replace("- `arch.resolution.requirement-1`", "- `arch.resolution.requirement-1`\n- `spec.types.generics.legality-9`")
        self.write_gap_corpus(limitation_text=limit)
        self.assertTrue(any("spec rule `spec.types.generics.legality-9` does not exist" in f for f in self.findings()))

    def test_reciprocal_gap_limit_link_passes(self):
        limit = VALID_LIMITATION.replace("- `arch.resolution.requirement-1`", "- `arch.resolution.requirement-1`\n- `GAP-TYPES-001`")
        self.write_gap_corpus(gap_text=self._linked_gap(), limitation_text=limit)
        self.assertEqual([], self.findings())

    def test_duplicate_gap_id_is_a_finding(self):
        self.write_gap_corpus()
        (self.tmp / "architecture" / "gaps" / "gap-types-002.md").write_text(VALID_GAP)
        f = self.findings()
        self.assertTrue(any("duplicate GAP-* id" in x for x in f), f)

    def _types_md(self, section):
        (self.tmp / "reference" / "spec" / "types.md").write_text(LANGUAGE_SPEC + section)

    def test_missing_known_gaps_section_is_a_finding(self):
        self.write_gap_corpus()
        self._types_md("")
        self.assertTrue(any("missing `## Known gaps` section" in f for f in self.findings()))

    def test_known_gaps_must_hold_only_the_marker(self):
        self.write_gap_corpus()
        self._types_md("\n## Known gaps\n\n- `GAP-TYPES-001` — a hand-written entry\n")
        self.assertTrue(any("must hold only the `<!-- records:gaps -->` marker" in f for f in self.findings()))

    def test_known_gaps_marker_alone_passes_even_with_no_active_records(self):
        self.write_gap_corpus(gap_text=VALID_GAP.replace("disposition: known", "disposition: superseded"))
        self.assertEqual([], self.findings())


if __name__ == "__main__":
    unittest.main()


class SpecLimitMarkerTests(GapRecordTests):
    """`> **Gap** ID` / `> **Limitation** ID` markers in Language Spec chapters, and the
    optional `planned_for` / `rfc` scheduling fields on records (metel-core#1235)."""

    def chapter_with(self, marker_line):
        (self.tmp / "reference" / "spec" / "types.md").write_text(
            LANGUAGE_SPEC + "\n" + marker_line + "\n" + self.known_gaps_for(VALID_GAP)
        )

    def marker_findings(self, **kwargs):
        return [str(f) for f in self.run_checks(**kwargs)]

    def test_marker_for_an_active_gap_passes(self):
        self.write_gap_corpus()
        self.chapter_with("> **Gap** GAP-TYPES-001: a one-line boundary.")
        self.assertEqual([], self.marker_findings(require_gap_citations=True))

    def test_marker_for_missing_record_is_a_finding(self):
        self.write_gap_corpus()
        self.chapter_with("> **Gap** GAP-TYPES-009")
        self.assertTrue(any("GAP-TYPES-009" in f and "does not exist" in f for f in self.marker_findings()))

    def test_marker_label_must_match_the_record_kind(self):
        self.write_gap_corpus()
        self.chapter_with("> **Limitation** GAP-TYPES-001")
        self.assertTrue(any("use `Gap`" in f for f in self.marker_findings()))

    def test_marker_for_resolved_record_is_a_finding(self):
        resolved = VALID_GAP.replace("disposition: known", "disposition: superseded")
        self.write_gap_corpus(gap_text=resolved)
        self.chapter_with("> **Gap** GAP-TYPES-001")
        self.assertTrue(any("only active records are cited" in f for f in self.marker_findings()))

    def test_gap_may_be_cited_from_another_chapter_but_must_be_cited_in_its_own(self):
        self.write_gap_corpus()
        (self.tmp / "reference" / "spec" / "functions.md").write_text(LANGUAGE_SPEC + "\n> **Gap** GAP-TYPES-001\n")
        findings = self.marker_findings(require_gap_citations=True)
        self.assertFalse(any("does not exist" in f or "own chapter" in f for f in findings), findings)
        self.assertTrue(any("is not cited by" in f for f in findings), findings)

    def test_uncited_active_gap_is_flagged_only_when_required(self):
        self.write_gap_corpus()
        self.assertEqual([], self.marker_findings(require_gap_citations=False))
        self.assertTrue(any("is not cited by" in f for f in self.marker_findings(require_gap_citations=True)))

    def test_limitation_marker_cites_an_active_limit_record(self):
        self.write_gap_corpus()
        self.chapter_with("> **Gap** GAP-TYPES-001\n\n> **Limitation** LIMIT-RESOLUTION-001")
        self.assertEqual([], self.marker_findings(require_gap_citations=True))

    def test_marker_inside_a_code_fence_is_ignored(self):
        self.write_gap_corpus()
        self.chapter_with("```\n> **Gap** GAP-TYPES-009\n```")
        self.assertEqual([], self.marker_findings(require_gap_citations=False))

    def test_planned_for_is_retired(self):
        text = VALID_GAP.replace("review: null", "planned_for: v0.16.0\nreview: null")
        self.write_gap_corpus(gap_text=text)
        self.assertTrue(any("`planned_for` is retired" in f and "tracked_by" in f for f in self.marker_findings()))

    def test_tracked_by_must_look_like_an_issue(self):
        text = VALID_GAP.replace("review: null", "tracked_by: soon\nreview: null")
        self.write_gap_corpus(gap_text=text)
        self.assertTrue(any("`tracked_by` entry `soon`" in f for f in self.marker_findings()))

    def test_a_planned_record_must_name_its_tracking_issue(self):
        text = VALID_GAP.replace("disposition: known", "disposition: planned").replace("None yet.", "Tracked as #239.")
        self.write_gap_corpus(gap_text=text)
        self.assertTrue(any("must name its tracking issue" in f for f in self.marker_findings()))

    def test_valid_schedule_fields_pass(self):
        self.write_rfc("accepted", "0122")
        text = VALID_GAP.replace("review: null", "tracked_by: metel-core#1293, metel-core#12\nrfc: RFC-0122\nreview: null")
        self.write_gap_corpus(gap_text=text)
        self.assertEqual([], self.marker_findings())

    def test_rfc_field_must_exist(self):
        text = VALID_GAP.replace("review: null", "rfc: RFC-0999\nreview: null")
        self.write_gap_corpus(gap_text=text)
        self.assertTrue(any("RFC-0999" in f and "does not exist" in f for f in self.marker_findings()))

    def test_schedule_fields_are_rejected_on_a_finished_record(self):
        text = VALID_GAP.replace("disposition: known", "disposition: superseded").replace("review: null", "tracked_by: metel-core#5\nreview: null")
        self.write_gap_corpus(gap_text=text)
        self.assertTrue(any("remove them from a resolved or superseded record" in f for f in self.marker_findings()))


class SpecPageScopeTests(GapRecordTests):
    """A gap about a whole page of a chapter that is a directory names the page, with no fragment."""

    def test_a_bare_spec_page_resolves_and_a_missing_page_or_architecture_page_does_not(self):
        page = self.tmp / "reference" / "spec" / "types" / "tuples.md"
        page.parent.mkdir(parents=True, exist_ok=True)
        page.write_text("# Tuples\n")
        self.assertTrue(ca.resolve_scope_anchor("reference/spec/types/tuples.md", {}, self.tmp))
        self.assertFalse(ca.resolve_scope_anchor("reference/spec/types/missing.md", {}, self.tmp))
        self.assertFalse(ca.resolve_scope_anchor("architecture/spec/x.md", {}, self.tmp))


class TrackedByStateTests(GapRecordTests):
    """The state of the issues a record's `tracked_by` names (metel-core#1525): resolved through the
    same resolver as pending markers, so a fake one stands in for GitHub."""

    def corpus(self, tracked="metel-core#7"):
        text = VALID_GAP.replace("disposition: known", "disposition: planned").replace("review: null", f"tracked_by: {tracked}\nreview: null").replace("None yet.", "Tracked as #7.")
        self.write_gap_corpus(gap_text=text)

    def problems(self, answers, tracked="metel-core#7"):
        self.corpus(tracked)
        warnings, unresolved = [], []
        findings = self.run_checks(pending_resolver=lambda n: answers.get(n), pending_unresolved=unresolved, tracked_warnings=warnings)
        return [str(f) for f in findings], [str(w) for w in warnings], unresolved

    def test_an_open_scheduled_issue_is_clean(self):
        self.assertEqual(([], [], []), self.problems({7: {"state": "open", "milestone": "Drop and partial moves"}}))

    def test_a_missing_issue_is_a_finding(self):
        findings, _, _ = self.problems({7: {"missing": True}})
        self.assertTrue(any("metel-core#7, which does not exist" in f for f in findings))

    def test_a_record_whose_every_issue_is_closed_is_a_stale_plan_warning(self):
        findings, warnings, _ = self.problems({7: {"state": "closed", "milestone": "v0.14.0"}})
        self.assertEqual([], findings)
        self.assertTrue(any("every issue in `tracked_by` is closed" in w for w in warnings))

    def test_one_open_issue_keeps_the_plan_alive(self):
        _, warnings, _ = self.problems({7: {"state": "closed", "milestone": "x"}, 8: {"state": "open", "milestone": "y"}}, "metel-core#7, metel-core#8")
        self.assertEqual([], warnings)

    def test_an_open_issue_without_a_milestone_is_a_warning(self):
        _, warnings, _ = self.problems({7: {"state": "open", "milestone": None}})
        self.assertTrue(any("has no milestone" in w for w in warnings))

    def test_an_unreachable_github_is_reported_not_failed(self):
        findings, warnings, unresolved = self.problems({})
        self.assertEqual(([], []), (findings, warnings))
        self.assertEqual([7], unresolved)

    def test_the_release_gate_blocks_a_stale_plan_and_an_unverifiable_one(self):
        self.corpus()
        recs = ca.scheduled_records(self.tmp)
        self.assertEqual([], [str(f) for f in ca.tracked_gate_findings(recs, self.tmp, lambda n: {"state": "open", "milestone": "m"})])
        stale = [str(f) for f in ca.tracked_gate_findings(recs, self.tmp, lambda n: {"state": "closed", "milestone": "m"})]
        self.assertTrue(any("is closed" in f for f in stale))
        blind = [str(f) for f in ca.tracked_gate_findings(recs, self.tmp, lambda n: None)]
        self.assertTrue(any("could not be verified" in f for f in blind))



class ResolutionCitationTests(GapRecordTests):
    """A record whose plan lives only in `## Resolution` prose (`tracked_by` empty) goes stale
    silently: 9 of the 11 stale records of the 2026-11 audit said "tracked as metel-core#N" there."""

    def corpus(self, resolution="None yet; tracked as metel-core#77.", extra=""):
        text = VALID_GAP.replace("None yet.", resolution)
        if extra:
            text = text.replace("review: null", extra + "\nreview: null")
        self.write_gap_corpus(gap_text=text)

    def warnings(self, answers, **kw):
        self.corpus(**kw)
        warnings, unresolved = [], []
        self.run_checks(pending_resolver=lambda n: answers.get(n), pending_unresolved=unresolved, tracked_warnings=warnings)
        return [str(w) for w in warnings], unresolved

    def test_only_closed_issues_in_the_resolution_is_a_warning(self):
        warnings, _ = self.warnings({77: {"state": "closed", "milestone": "x"}})
        self.assertTrue(any("cites only closed issues (metel-core#77)" in w for w in warnings))

    def test_a_bare_hash_citation_counts(self):
        warnings, _ = self.warnings({77: {"state": "closed", "milestone": "x"}}, resolution="Fixed by #77 for the symptom, nothing for the cause.")
        self.assertTrue(any("cites only closed issues" in w for w in warnings))

    def test_one_open_issue_is_enough(self):
        warnings, _ = self.warnings({77: {"state": "closed", "milestone": "x"}, 78: {"state": "open", "milestone": "y"}}, resolution="Was #77, now #78.")
        self.assertEqual([], [w for w in warnings if "cites only closed" in w])

    def test_a_tracked_by_or_an_rfc_means_the_plan_is_not_prose_only(self):
        self.write_rfc("accepted", "0122")
        for extra in ("tracked_by: metel-core#78", "rfc: RFC-0122"):
            warnings, _ = self.warnings({77: {"state": "closed", "milestone": "x"}, 78: {"state": "open", "milestone": "y"}}, extra=extra)
            self.assertEqual([], [w for w in warnings if "cites only closed" in w], extra)

    def test_a_resolved_record_is_not_checked(self):
        self.corpus()
        text = VALID_GAP.replace("disposition: known", "disposition: resolved").replace("None yet.", "Fixed by metel-core#77, RFC-0122.")
        self.write_rfc("implemented", "0122")
        self.write_gap_corpus(gap_text=text.replace("## Affects\n\n- `spec.types.generics.legality-1`", "## Affects\n\n- `spec.types.generics.legality-1`\n- `RFC-0122`"))
        warnings, unresolved = [], []
        self.run_checks(pending_resolver=lambda n: {"state": "closed", "milestone": None}, pending_unresolved=unresolved, tracked_warnings=warnings)
        self.assertEqual([], [str(w) for w in warnings if "cites only closed" in str(w)])

    def test_an_unreachable_github_is_not_a_warning(self):
        warnings, unresolved = self.warnings({})
        self.assertEqual([], [w for w in warnings if "cites only closed" in w])
        self.assertEqual([77], unresolved)

    def test_an_accepted_record_may_not_carry_tracked_by(self):
        text = VALID_GAP.replace("disposition: known", "disposition: accepted").replace("review: null", "tracked_by: metel-core#77\nreview: 2027-01-01")
        self.write_gap_corpus(gap_text=text)
        self.assertTrue(any("`accepted` record is a deliberate boundary" in f for f in [str(f) for f in self.run_checks()]))


class ReproFenceTests(GapRecordTests):
    """`repro=` on a record's Metel fence is spelled `ok` or a diagnostic code (metel-core runs it)."""

    def findings_for(self, info):
        self.write_gap_corpus(gap_text=VALID_GAP.replace("Some gap.", f"```metel{info}\nfun main() {{}}\n```"))
        return [str(f) for f in self.run_checks()]

    def test_a_diagnostic_code_and_ok_are_accepted(self):
        for info in (" repro=T0002", " repro=ok", ""):
            self.assertEqual([], self.findings_for(info), info)

    def test_a_malformed_expectation_is_a_finding(self):
        for info in (" repro=fails", " repro=T2", " repro="):
            self.assertTrue(any("must be `ok` or a diagnostic code" in f for f in self.findings_for(info)), info)


class PendingMarkerTests(unittest.TestCase):
    """`> **Pending** metel-core#N` markers (metel-core#1418): the transient "not implemented yet,
    an issue tracks it" marker, valid while the issue is open and has a milestone."""

    def setUp(self):
        self.root = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, self.root, True)
        self.spec = self.root / "reference" / "spec"
        self.spec.mkdir(parents=True)

    def chapter(self, text):
        (self.spec / "types.md").write_text(text)

    def check(self, resolver=None, unresolved=None):
        return [str(f) for f in ca.check_pending_markers(self.spec, self.root, resolver, unresolved)]

    OPEN = staticmethod(lambda n: {"state": "open", "milestone": "v0.14.1"})

    def test_a_marker_for_an_open_scheduled_issue_passes(self):
        self.chapter("# T\n\nProse.\n\n> **Pending** metel-core#1480 the new form.\n")
        self.assertEqual([], self.check(self.OPEN))

    def test_a_marker_for_a_closed_issue_is_stale(self):
        self.chapter("> **Pending** metel-core#1480\n")
        findings = self.check(lambda n: {"state": "closed", "milestone": "v0.14.1"})
        self.assertEqual(1, len(findings), findings)
        self.assertIn("metel-core#1480", findings[0])
        self.assertIn("stale", findings[0])

    def test_a_marker_for_an_issue_with_no_milestone_is_a_finding(self):
        self.chapter("> **Pending** metel-core#1480\n")
        findings = self.check(lambda n: {"state": "open", "milestone": None})
        self.assertTrue(any("no milestone" in f for f in findings), findings)

    def test_a_marker_for_a_missing_issue_is_a_finding(self):
        self.chapter("> **Pending** metel-core#999999\n")
        findings = self.check(lambda n: {"missing": True})
        self.assertTrue(any("does not exist" in f for f in findings), findings)

    def test_an_unreachable_api_never_fails(self):
        self.chapter("> **Pending** metel-core#1480\n> **Pending** metel-core#1481\n")
        unresolved = []
        self.assertEqual([], self.check(lambda n: None, unresolved))
        self.assertEqual([1480, 1481], unresolved)

    def test_a_marker_without_an_issue_is_malformed(self):
        self.chapter("> **Pending** soon\n")
        findings = self.check(self.OPEN)
        self.assertTrue(any("must name its issue" in f for f in findings), findings)

    def test_a_marker_naming_another_repository_is_malformed(self):
        self.chapter("> **Pending** other-org/other-repo#5\n")
        self.assertTrue(any("must name its issue" in f for f in self.check(self.OPEN)))

    def test_the_repository_prefix_is_accepted(self):
        self.chapter("> **Pending** metel-lang/metel-core#1480\n")
        self.assertEqual([], self.check(self.OPEN))

    def test_without_a_resolver_only_the_syntax_is_checked(self):
        self.chapter("> **Pending** metel-core#1480\n")
        self.assertEqual([], self.check(None))

    def test_a_marker_in_a_code_fence_is_ignored(self):
        self.chapter("```\n> **Pending**\n```\n")
        self.assertEqual([], self.check(self.OPEN))

    def test_run_checks_includes_the_pending_markers(self):
        self.assertIn("pending_resolver", ca.run_checks.__code__.co_varnames)


class FrontmatterQuotingTests(GapRecordTests):
    def test_unescaped_inner_quote_is_a_finding(self):
        bad = VALID_GAP.replace('summary: "A one-line summary."', 'summary: "A \"quoted\" word, unescaped: "capability" here."')
        self.write_gap_corpus(gap_text=bad)
        self.assertTrue(any("unescaped" in f for f in self.findings()), self.findings())

    def test_escaped_inner_quote_passes(self):
        ok = VALID_GAP.replace('summary: "A one-line summary."', 'summary: "A \\"quoted\\" word."')
        self.write_gap_corpus(gap_text=ok)
        self.assertEqual([], self.findings())


class ClaimLengthLintTests(unittest.TestCase):
    """Warn-only lint for long requirement claims (metel-core#1234)."""

    def lint(self, claim):
        root = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, root, True)
        spec = root / "architecture" / "spec"
        spec.mkdir(parents=True)
        (spec / "x.md").write_text(
            "# X {#x}\n\n##### Requirement {#arch.x.requirement-1}\n\n" + claim + "\n\n| Field | Value |\n|---|---|\n| `status` | `implemented` |\n"
        )
        return [str(w) for w in ca.lint_claim_length(spec, root)]

    def test_short_claim_is_not_flagged(self):
        self.assertEqual([], self.lint("A short claim."))

    def test_long_claim_is_flagged_with_its_length(self):
        warnings = self.lint("word " * 80)
        self.assertEqual(1, len(warnings))
        self.assertIn("arch.x.requirement-1", warnings[0])
        self.assertIn("x.md:3", warnings[0])

    def test_claim_length_never_fails_the_check(self):
        self.assertNotIn("lint_claim_length", ca.run_checks.__code__.co_names)


class FixtureCitationTests(unittest.TestCase):
    """Skipped-fixture LIMIT-* citations (metel-core#1219), against a fake core checkout."""

    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, self.tmp, True)
        self.sources = self.tmp / "metel-interpreter" / "tests" / "integration" / "sources"
        self.sources.mkdir(parents=True)

    def write_fixture(self, name, skip, nested=True):
        text = f'[options]\nskip = "{skip}"\n' if nested else f'skip = "{skip}"\n'
        (self.sources / name).write_text(text)

    def limit(self, id_="LIMIT-RESOLUTION-001", disposition="known", discovered_by="a test", resolution="None yet."):
        return (
            Path(f"architecture/limitations/{id_.lower()}.md"),
            {"id": id_, "disposition": disposition, "discovered_by": discovered_by},
            [],
            resolution,
        )

    def check(self, records):
        return ca.check_skip_fixture_citations(self.tmp, records, self.tmp)

    def test_finds_top_level_and_nested_skip(self):
        self.write_fixture("a.toml", "LIMIT-RESOLUTION-001", nested=False)
        self.write_fixture("b.toml", "LIMIT-RESOLUTION-001", nested=True)
        found = ca.find_skipped_fixtures(self.tmp)
        self.assertEqual(2, len(found))

    def test_citing_an_active_record_is_clean_and_marks_it_evidenced(self):
        self.write_fixture("a.toml", "LIMIT-RESOLUTION-001 -- reproduces the gap")
        findings, warnings = self.check([self.limit()])
        self.assertEqual([], [str(f) for f in findings])
        self.assertEqual([], [str(w) for w in warnings])

    def test_citing_a_missing_record_is_a_finding(self):
        self.write_fixture("a.toml", "LIMIT-RESOLUTION-009 -- typo")
        findings, _ = self.check([self.limit()])
        self.assertTrue(any("does not exist" in str(f) for f in findings))

    def test_citing_an_inactive_record_is_a_finding(self):
        self.write_fixture("a.toml", "LIMIT-RESOLUTION-001 -- stale")
        findings, _ = self.check([self.limit(disposition="resolved")])
        self.assertTrue(any("resolved" in str(f) for f in findings))

    def test_no_limit_id_and_not_exempt_is_a_finding(self):
        self.write_fixture("a.toml", "metel-core#261 -- destructor invocation is not implemented")
        findings, _ = self.check([])
        self.assertTrue(any("cites no LIMIT-* record and is not marked exempt" in str(f) for f in findings))

    def test_exempt_with_no_limit_id_passes(self):
        self.write_fixture("a.toml", "exempt: RFC-0134 accepted, not yet implemented, metel-core#926")
        findings, _ = self.check([])
        self.assertEqual([], [str(f) for f in findings])

    def test_active_record_with_no_evidence_is_a_warning(self):
        findings, warnings = self.check([self.limit()])
        self.assertEqual([], [str(f) for f in findings])
        self.assertTrue(any("unevidenced" in str(w) for w in warnings))

    def test_active_record_with_a_named_reproduction_is_not_a_warning(self):
        _, warnings = self.check([self.limit(discovered_by="metel-core#1212 limitation analysis")])
        self.assertEqual([], [str(w) for w in warnings])

    def test_inactive_record_with_no_evidence_is_not_a_warning(self):
        _, warnings = self.check([self.limit(disposition="resolved", discovered_by="a test")])
        self.assertEqual([], [str(w) for w in warnings])

    def test_malformed_toml_is_skipped_not_a_crash(self):
        (self.sources / "bad.toml").write_text("not [ valid toml")
        findings, warnings = self.check([self.limit()])
        self.assertTrue(any("unevidenced" in str(w) for w in warnings))

    def test_missing_core_root_returns_no_fixtures(self):
        self.assertEqual([], ca.find_skipped_fixtures(self.tmp / "nonexistent"))

    # -- `skip = "pending: #N"` (metel-core#1514) --------------------------------------------------
    OPEN = staticmethod(lambda n: {"state": "open", "milestone": "v0.14.1"})

    def check_pending(self, resolver, unresolved=None):
        return ca.check_skip_fixture_citations(self.tmp, [], self.tmp, resolver, unresolved)

    def test_pending_skip_for_an_open_scheduled_issue_passes(self):
        self.write_fixture("a.toml", "pending: #1480")
        findings, _ = self.check_pending(self.OPEN)
        self.assertEqual([], [str(f) for f in findings])

    def test_pending_skip_for_a_closed_issue_fails_naming_the_issue(self):
        self.write_fixture("a.toml", "pending: #1480")
        findings, _ = self.check_pending(lambda n: {"state": "closed", "milestone": "v0.14.1"})
        self.assertEqual(1, len(findings), [str(f) for f in findings])
        self.assertIn("metel-core#1480", str(findings[0]))
        self.assertIn("stale", str(findings[0]))

    def test_pending_skip_without_a_milestone_fails(self):
        self.write_fixture("a.toml", "pending: #1480")
        findings, _ = self.check_pending(lambda n: {"state": "open", "milestone": None})
        self.assertTrue(any("no milestone" in str(f) for f in findings))

    def test_pending_skip_for_a_missing_issue_fails(self):
        self.write_fixture("a.toml", "pending: #999999")
        findings, _ = self.check_pending(lambda n: {"missing": True})
        self.assertTrue(any("does not exist" in str(f) for f in findings))

    def test_pending_skip_with_an_unreachable_api_never_fails(self):
        self.write_fixture("a.toml", "pending: metel-core#1480")
        unresolved = []
        findings, _ = self.check_pending(lambda n: None, unresolved)
        self.assertEqual([], [str(f) for f in findings])
        self.assertEqual([1480], unresolved)

    def test_pending_skip_without_a_resolver_is_accepted_syntactically(self):
        self.write_fixture("a.toml", "pending: #1480")
        findings, _ = self.check_pending(None)
        self.assertEqual([], [str(f) for f in findings])

    def test_a_pending_skip_does_not_need_a_limit_record(self):
        self.write_fixture("a.toml", "pending: #1480")
        findings, _ = self.check_pending(self.OPEN)
        self.assertFalse(any("cites no LIMIT-*" in str(f) for f in findings))


class ReleaseGateTests(unittest.TestCase):
    """`check_architecture.py --release-gate` (metel-core#1514): what blocks `/cut-release`."""

    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, self.tmp, True)
        self.spec = self.tmp / "docs" / "reference" / "spec"
        self.spec.mkdir(parents=True)
        self.sources = self.tmp / "core" / "metel-interpreter" / "tests" / "integration" / "sources"
        self.sources.mkdir(parents=True)

    def gate(self, resolver, milestone="v0.14.1", with_core=True):
        core = self.tmp / "core" if with_core else None
        refs = ca.pending_references(self.spec, self.tmp, core)
        return [str(f) for f in ca.release_gate_findings(refs, resolver, milestone)]

    def test_references_come_from_markers_and_fixtures(self):
        (self.spec / "types.md").write_text("> **Pending** metel-core#1\n```\n> **Pending** metel-core#2\n```\n")
        (self.sources / "a.toml").write_text('[options]\nskip = "pending: #3"\n')
        (self.sources / "b.toml").write_text('[options]\nskip = "LIMIT-X-001"\n')
        refs = ca.pending_references(self.spec, self.tmp, self.tmp / "core")
        self.assertEqual([1, 3], sorted(n for _, n in refs))
        self.assertEqual([1], [n for _, n in ca.pending_references(self.spec, self.tmp, None)])

    def test_an_issue_open_in_the_release_milestone_blocks(self):
        (self.spec / "types.md").write_text("> **Pending** metel-core#1480\n")
        findings = self.gate(lambda n: {"state": "open", "milestone": "v0.14.1"})
        self.assertEqual(1, len(findings), findings)
        self.assertIn("still open in v0.14.1", findings[0])
        self.assertIn("metel-core#1480", findings[0])

    def test_an_issue_in_a_later_milestone_does_not_block(self):
        (self.spec / "types.md").write_text("> **Pending** metel-core#1480\n")
        self.assertEqual([], self.gate(lambda n: {"state": "open", "milestone": "Ownership core"}))

    def test_a_marker_without_a_milestone_blocks(self):
        (self.spec / "types.md").write_text("> **Pending** metel-core#1480\n")
        self.assertTrue(any("no milestone" in f for f in self.gate(lambda n: {"state": "open", "milestone": None})))

    def test_a_closed_issue_blocks_as_a_stale_marker(self):
        (self.spec / "types.md").write_text("> **Pending** metel-core#1480\n")
        self.assertTrue(any("stale" in f for f in self.gate(lambda n: {"state": "closed", "milestone": "v0.14.1"})))

    def test_an_unverifiable_issue_blocks_unlike_the_everyday_check(self):
        (self.spec / "types.md").write_text("> **Pending** metel-core#1480\n")
        findings = self.gate(lambda n: None)
        self.assertTrue(any("could not be verified" in f for f in findings), findings)

    def test_a_pending_fixture_skip_blocks_like_a_marker(self):
        (self.sources / "a.toml").write_text('[options]\nskip = "pending: #77"\n')
        findings = self.gate(lambda n: {"state": "open", "milestone": "v0.14.1"})
        self.assertTrue(any("metel-core#77" in f and "a.toml" in f for f in findings), findings)

    def test_no_references_passes(self):
        self.assertEqual([], self.gate(lambda n: {"state": "open", "milestone": "v0.14.1"}))
