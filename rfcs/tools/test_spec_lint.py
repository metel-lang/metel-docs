import json
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import spec_lint


def rules(text):
    return sorted({f.rule for f in spec_lint.lint_text(text, "x.md")})


def findings(text, rule):
    return [f for f in spec_lint.lint_text(text, "x.md") if f.rule == rule]


class InternalNumbers(unittest.TestCase):
    def test_flags_rfc_issue_and_record_numbers_in_prose(self):
        text = "A field is private (RFC-0032), see metel-core#1234 and GAP-TYPES-005 and ADR-0049.\n"
        self.assertEqual([f.detail for f in findings(text, "internal-number")],
                         ["RFC-0032", "metel-core#1234", "GAP-TYPES-005", "ADR-0049"])

    def test_tracking_markers_may_cite_a_record(self):
        for marker in ("> **Gap** GAP-TYPES-005", "> **Limitation** metel-core#12", "> **Pending** metel-core#1234",
                       "> **Planned for v0.17.0 (RFC-0123).** text"):
            self.assertEqual(findings(marker + "\n", "internal-number"), [], marker)

    def test_an_exemptions_own_ref_is_exempt_but_its_reason_is_not(self):
        ref = '<!-- rfc.py:exemption kind="blocked" ref="metel-core#261" reason="Not built." -->\n'
        span = '<span class="rigor-backlink">_Exempt from fixture coverage — blocked on metel-core#261: Not built._</span>\n'
        self.assertEqual(findings(ref + "\n" + span, "internal-number"), [])
        reason = '<!-- rfc.py:exemption kind="blocked" ref="metel-core#261" reason="Waits for #261." -->\n'
        self.assertEqual(len(findings(reason, "internal-number")), 1)

    def test_a_marker_inside_a_rule_block_is_exempt(self):
        rule = "##### Legality Rule {#spec.x.y.legality-1}\n\n> **Gap** GAP-X-001\n\nA rule.\n"
        self.assertEqual(findings(rule, "internal-number"), [])

    def test_a_marker_block_continuation_is_exempt_but_a_plain_quote_is_not(self):
        marker = "> **Pending** metel-core#1\n> continues with metel-core#2\n"
        self.assertEqual(findings(marker, "internal-number"), [])
        self.assertEqual(len(findings("> a note about RFC-0123\n", "internal-number")), 1)

    def test_code_and_generated_blocks_are_not_scanned(self):
        text = ("```metel\n// RFC-0123\n```\n<!-- rfc.py:origins:start -->\n_Referenced by: [rfc-0123](x.md)_\n"
                "<!-- rfc.py:origins:end -->\n")
        self.assertEqual(findings(text, "internal-number"), [])


class ProvenanceMarkers(unittest.TestCase):
    def test_availability_since_and_changed_in_are_flagged(self):
        for line in ("> **Availability:** Since v0.8.0.", "> **Since v0.16.0 (RFC-0219).**",
                     "> **Changed in v0.11.0: x.**", "text **Since v0.3.0** inline", "> **Since:** arrays in v0.8.0.",
                     "> **Available in v0.14.0.** x", "A bare export (since v0.11.0, bare) works.",
                     "Since v0.12.1 (metel-core#664), it also loads."):
            self.assertEqual(len(findings(line + "\n", "provenance-marker")), 1, line)

    def test_planned_markers_and_ordinary_words_are_not_flagged(self):
        for line in ("> **Planned for v0.17.0.** x", "Since the value is moved, it is gone.",
                     "The changed in behaviour"):
            self.assertEqual(findings(line + "\n", "provenance-marker"), [], line)


class Length(unittest.TestCase):
    def test_a_long_paragraph_is_flagged_and_a_long_list_is_not(self):
        long = " ".join(["word"] * 121)
        self.assertEqual(len(findings(long + "\n", "long-paragraph")), 1)
        bullets = "\n".join(f"- {' '.join(['word'] * 50)}" for _ in range(5))
        self.assertEqual(findings(bullets + "\n", "long-paragraph"), [])

    def test_a_long_quote_is_flagged(self):
        quote = "> " + " ".join(["word"] * 61)
        self.assertEqual(len(findings(quote + "\n", "long-quote")), 1)
        self.assertEqual(findings("> " + " ".join(["word"] * 60) + "\n", "long-quote"), [])


class RuleLinks(unittest.TestCase):
    RULE = ("##### Legality Rule {#spec.a.b.legality-1}\n\nA thing is an error (T0001).\n\n"
            "<!-- rfc.py:last_reviewed abc -->\n")

    def test_normative_prose_needs_a_rule_link(self):
        bare = "A private field is an error to read.\n"
        self.assertEqual(len(findings(bare, "unlinked-normative")), 1)
        linked = "A private field is [an error](#spec.a.b.legality-1) to read.\n"
        self.assertEqual(findings(linked, "unlinked-normative"), [])

    def test_a_rule_block_itself_is_not_scanned_for_normative_prose(self):
        self.assertEqual(findings("## S\n\n[r](#spec.a.b.legality-1)\n\n" + self.RULE, "unlinked-normative"), [])

    def test_a_section_with_rules_must_link_one_from_its_prose(self):
        self.assertEqual(len(findings("## Section\n\nSome prose.\n\n" + self.RULE, "section-links-no-rule")), 1)
        linked = "## Section\n\nSome [prose](#spec.a.b.legality-1).\n\n" + self.RULE
        self.assertEqual(findings(linked, "section-links-no-rule"), [])


class LimitInProse(unittest.TestCase):
    def test_a_limit_stated_in_prose_is_flagged(self):
        for line in ("Named records are planned, not implemented.", "This is not yet supported.",
                     "There is no way to do this in this release.", "RFC-0214 (under review) proposes one.",
                     "Stage note: the ban applies.", "That arrives once the effect system lands."):
            self.assertEqual(len(findings(line + "\n", "limit-in-prose")), 1, line)

    def test_markers_and_the_paragraph_a_pending_marker_follows_are_exempt(self):
        for text in ("> **Gap** GAP-X-001\n", "> **Limitation** LIMIT-X-001: not yet built.\n",
                     "> **Planned for v0.17.0.** not yet.\n",
                     "The new form is not yet implemented.\n\n> **Pending** metel-core#1\n",
                     "> **Pending** metel-core#1\n> not yet supported here.\n"):
            self.assertEqual(findings(text, "limit-in-prose"), [], text)

    def test_other_prose_next_to_a_marker_is_still_flagged(self):
        text = "Not yet supported A.\n\n> **Pending** metel-core#1\n\nAnother form is not yet supported.\n"
        self.assertEqual([f.line for f in findings(text, "limit-in-prose")], [5])

    def test_html_generated_and_code_lines_are_not_flagged(self):
        text = ("```\nnot yet\n```\n<!-- rfc.py:exemption kind=\"blocked\" reason=\"not implemented yet\" -->\n"
                "<span class=\"rigor-backlink\">_Exempt: not implemented._</span>\n")
        self.assertEqual(findings(text, "limit-in-prose"), [])


class Hierarchy(unittest.TestCase):
    """How the spec is put together: short pages, short sections, shallow headings (`section-size`,
    `page-size`, `heading-depth`)."""

    @staticmethod
    def rules(n):
        return "".join(f"##### Legality Rule {{#spec.x.s.legality-{i}}}\n\nA rule.\n\n<!-- rfc.py:last_reviewed abc -->\n\n" for i in range(n))

    def test_a_section_over_the_line_limit_is_flagged_and_its_subsections_are_counted_apart(self):
        long_section = "## Big\n\n" + "\n".join(f"line {i}" for i in range(spec_lint.MAX_SECTION_LINES + 5)) + "\n"
        self.assertEqual(len(findings(long_section, "section-size")), 1)
        split = "## Big\n\n" + "\n".join(f"line {i}" for i in range(200)) + "\n\n### Sub\n\n" + "\n".join(f"line {i}" for i in range(200)) + "\n"
        self.assertEqual(findings(split, "section-size"), [])

    def test_a_section_with_too_many_rules_is_flagged(self):
        self.assertEqual(len(findings("## S\n\n" + self.rules(spec_lint.MAX_SECTION_RULES + 1), "section-size")), 1)
        self.assertEqual(findings("## S\n\n" + self.rules(spec_lint.MAX_SECTION_RULES), "section-size"), [])

    def test_blank_lines_and_generated_blocks_are_not_counted(self):
        body = "\n\n".join(f"line {i}" for i in range(spec_lint.MAX_SECTION_LINES - 10))
        generated = "<!-- rfc.py:fixtures:start -->\n" + "x\n" * 400 + "<!-- rfc.py:fixtures:end -->\n"
        self.assertEqual(findings("## S\n\n" + body + "\n" + generated, "section-size"), [])

    def test_a_page_over_the_limit_is_flagged(self):
        page = "# P\n\n" + "".join(f"## S{i}\n\n" + "text\n" * 20 + "\n" for i in range(spec_lint.MAX_PAGE_LINES // 20))
        self.assertEqual(len(findings(page, "page-size")), 1)
        self.assertEqual(findings("# P\n\n## S\n\ntext\n", "page-size"), [])

    def test_a_fifth_heading_level_is_flagged_but_a_rule_block_is_not(self):
        self.assertEqual(len(findings("# P\n\n##### Deep\n\ntext\n", "heading-depth")), 1)
        self.assertEqual(findings("# P\n\n" + self.rules(1), "heading-depth"), [])
        self.assertEqual(findings("# P\n\n##### Dynamic Semantics Rule {#spec.x.s.dynamics-1}\n\ntext\n", "heading-depth"), [])


class Allows(unittest.TestCase):
    ALLOW = '<!-- spec-lint: allow {rule} reason="{reason}" -->\n'

    def allow(self, rule="limit-in-prose", reason="the phrase is a design fact here"):
        return self.ALLOW.format(rule=rule, reason=reason)

    def test_an_allow_before_a_paragraph_suppresses_that_rule_in_it(self):
        text = self.allow() + "This is not yet supported.\n"
        self.assertEqual(spec_lint.lint_text(text, "x.md"), [])

    def test_an_allow_covers_only_the_next_block(self):
        text = self.allow() + "First not yet.\n\nSecond not yet.\n"
        self.assertEqual([f.line for f in findings(text, "limit-in-prose")], [4])

    def test_an_allow_covers_only_its_own_rule(self):
        text = self.allow() + "RFC-0123 is not yet supported.\n"
        self.assertEqual(rules(text), ["internal-number"])

    RULE = ("##### Legality Rule {#spec.a.b.legality-1}\n\nThis is not yet a thing.\n\n"
            "<!-- rfc.py:last_reviewed abc -->\n")

    def test_an_allow_before_a_rule_heading_covers_the_whole_rule_block(self):
        self.assertEqual(spec_lint.lint_text(self.allow() + "\n" + self.RULE, "x.md"), [])
        self.assertEqual(rules(self.RULE), ["limit-in-prose"])

    def test_an_allow_after_a_rules_last_reviewed_line_covers_that_rule_block(self):
        self.assertEqual(spec_lint.lint_text(self.RULE + "\n" + self.allow() + "\nOther text.\n", "x.md"), [])
        # ...but not the rule above it, nor the prose after.
        other = "##### Legality Rule {#spec.a.b.legality-2}\n\nA clean rule.\n\n<!-- rfc.py:last_reviewed abc -->\n"
        text = self.RULE + "\n" + other + "\n" + self.allow() + "\n"
        self.assertEqual(sorted(f.rule for f in spec_lint.lint_text(text, "x.md")), ["allow-invalid", "limit-in-prose"])

    def test_an_allow_that_covers_nothing_is_a_finding(self):
        self.assertEqual(rules(self.allow() + "A clean paragraph.\n"), ["allow-invalid"])

    def test_a_malformed_unknown_or_unexplained_allow_is_a_finding(self):
        for text in ('<!-- spec-lint: allow limit-in-prose -->\nnot yet.\n',
                     self.allow(rule="no-such-rule") + "text\n",
                     self.allow(reason="x") + "not yet supported.\n",
                     self.allow() ):
            self.assertIn("allow-invalid", rules(text), text)

    def test_allows_are_listed_with_their_reason(self):
        text = self.allow(reason="listed reason") + "This is not yet supported.\n"
        allows = spec_lint.lint_text_with_allows(text, "x.md")[1]
        self.assertEqual([(a.rule, a.reason) for a in allows], [("limit-in-prose", "listed reason")])


class Baseline(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)
        (self.root / "reference" / "spec").mkdir(parents=True)
        self.baseline = self.root / "baseline.json"

    def tearDown(self):
        self.tmp.cleanup()

    def write_spec(self, text):
        (self.root / "reference" / "spec" / "types.md").write_text(text)

    def test_a_count_above_the_baseline_is_a_problem_and_below_it_a_warning(self):
        self.write_spec("one RFC-0001 here\n")
        problems, warnings = spec_lint.check_problems(self.root, self.baseline)
        self.assertEqual(len(problems), 1)
        self.assertIn("internal-number", problems[0])
        self.baseline.write_text(json.dumps({"reference/spec/types.md": {"internal-number": 1}}))
        self.assertEqual(spec_lint.check_problems(self.root, self.baseline), ([], []))
        self.write_spec("clean\n")
        problems, warnings = spec_lint.check_problems(self.root, self.baseline)
        self.assertEqual(problems, [])
        self.assertEqual(len(warnings), 1)

    def test_the_repository_spec_has_no_unbaselined_finding(self):
        problems, _ = spec_lint.check_problems()
        self.assertEqual(problems, [])




class PendingSkipNumberTests(unittest.TestCase):
    def rules(self, text):
        return [f.rule for f in spec_lint.lint_text(text, "x.md")]

    def test_the_issue_of_a_pending_skip_is_a_tracking_reference(self):
        line = '<!-- doc-example: skip reason="pending: metel-core#847 not built" -->\n'
        self.assertNotIn("internal-number", self.rules(line))

    def test_case_and_space_do_not_matter_but_the_marker_must_be_a_skip(self):
        self.assertNotIn("internal-number", self.rules('<!-- doc-example: skip reason=" Pending: metel-core#847 x" -->\n'))
        self.assertIn("internal-number", self.rules('<!-- doc-example: expect-fail reason="pending: metel-core#847" -->\n'))

    def test_a_number_elsewhere_in_the_reason_is_still_found(self):
        line = '<!-- doc-example: skip reason="pending: metel-core#847 see RFC-0122" -->\n'
        self.assertIn("internal-number", self.rules(line))

class GrammarUnpendingTests(unittest.TestCase):
    GRAMMAR = {"Type": "Name | Ref", "Ref": '"&" Type'}

    def lint(self, text):
        return [f.rule for f in spec_lint.lint_text(text, "x.md", self.GRAMMAR)]

    def test_a_production_the_grammar_has_is_fine(self):
        self.assertEqual(self.lint("```text\nType → Name\n     | Ref\n```\n"), [])

    def test_a_new_production_needs_a_pending_marker(self):
        page = "```text\nRef → \"&\" Anchor? Type\n```\n"
        self.assertEqual(self.lint(page), ["grammar-unpending"])
        self.assertEqual(self.lint("> **Pending** metel-core#1 the parser lags.\n\n" + page), [])

    def test_productions_outside_code_blocks_are_ignored(self):
        self.assertEqual(self.lint("Ref → anything, said in prose.\n"), [])

    def test_a_pending_marker_inside_a_code_sample_excuses_nothing(self):
        page = "```text\nRef → Bad\n> **Pending** metel-core#1 x\n```\n"
        self.assertEqual(self.lint(page), ["grammar-unpending"])

    def test_each_occurrence_is_compared_and_alternatives_need_no_indent(self):
        twice = "```text\nType → Name | Ref\n```\n\n```text\nType → Name | Ref\n```\n"
        self.assertEqual(self.lint(twice), [])
        self.assertEqual(self.lint("```text\nType → Name\n| Ref\n| Bad\n```\n"), ["grammar-unpending"])

    def test_only_grammar_fences_are_read(self):
        self.assertEqual(self.lint("```output\nRef → whatever the program printed\n```\n"), [])
        self.assertEqual(self.lint("~~~text\nRef → Bad\n~~~\n"), ["grammar-unpending"])


if __name__ == "__main__":
    unittest.main()
