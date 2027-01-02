#!/usr/bin/env python3
"""Regression tests for RFC lifecycle checks."""

import argparse
import subprocess
import tempfile
import unittest
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import rfc


class RepoMarkdownFilesTests(unittest.TestCase):
    """A nested checkout (`.claude/worktrees/...`) is somebody's working copy, not corpus."""

    def listed(self, root):
        old = rfc.REPO_ROOT
        rfc.REPO_ROOT = root
        try:
            return sorted(str(f.relative_to(root)) for f in rfc.repo_markdown_files())
        finally:
            rfc.REPO_ROOT = old

    def test_outside_git_it_skips_markdown_under_dot_directories(self):
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            (root / "rfcs").mkdir()
            (root / "rfcs" / "a.md").write_text("x")
            (root / "top.md").write_text("x")
            nested = root / ".claude" / "worktrees" / "w" / "rfcs"
            nested.mkdir(parents=True)
            (nested / "b.md").write_text("x")
            self.assertEqual(self.listed(root), ["rfcs/a.md", "top.md"])

    def test_in_git_it_lists_tracked_and_untracked_but_not_ignored_or_nested_repos(self):
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            git = lambda cwd, *a: subprocess.run(["git", *a], cwd=cwd, check=True, capture_output=True)
            git(root, "init", "-q", ".")
            (root / ".gitignore").write_text("ignored.md\n")
            (root / "tracked.md").write_text("x")
            git(root, "add", "tracked.md")
            (root / "untracked.md").write_text("x")
            (root / "ignored.md").write_text("x")
            gone = root / "gone.md"
            gone.write_text("x")
            git(root, "add", "gone.md")
            gone.unlink()
            nested = root / "wt" / "inner"
            nested.mkdir(parents=True)
            git(nested, "init", "-q", ".")
            (nested / "inner.md").write_text("x")
            self.assertEqual(self.listed(root), ["tracked.md", "untracked.md"])


class ScheduledDraftTests(unittest.TestCase):
    def test_open_milestoned_tracker_rejects_draft(self):
        trackers = [{
            "rfc_id": "rfc-0139",
            "number": 831,
            "title": "RFC-0139: Garbage-Collected Allocators — design settlement",
            "milestone": "v0.20.0",
            "url": "https://github.com/metel-lang/metel-core/issues/831",
        }]

        problems = rfc.scheduled_draft_problems({"rfc-0139": "draft"}, trackers)

        self.assertEqual(len(problems), 1)
        self.assertIn("still a draft", problems[0])
        self.assertIn("v0.20.0", problems[0])

    def test_only_a_release_or_its_stage_requires_review(self):
        def flagged(milestone):
            return len(rfc.scheduled_draft_problems({"rfc-0139": "draft"}, [{
                "rfc_id": "rfc-0139", "number": 831, "title": "RFC-0139", "milestone": milestone, "url": "",
            }]))

        self.assertEqual(1, flagged("[v0.17.0] Linear types"))
        self.assertEqual(0, flagged("Linear records"))
        self.assertEqual(0, flagged("Backlog"))

    def test_tracker_allows_under_review_or_later(self):
        tracker = [{
            "rfc_id": "rfc-0139",
            "number": 831,
            "title": "RFC-0139: Garbage-Collected Allocators — design settlement",
            "milestone": "v0.20.0",
            "url": "https://github.com/metel-lang/metel-core/issues/831",
        }]

        for stage in ("under-review", "accepted", "integrated", "implemented"):
            with self.subTest(stage=stage):
                self.assertEqual(
                    rfc.scheduled_draft_problems({"rfc-0139": stage}, tracker), []
                )

    def test_only_title_prefix_is_an_explicit_tracker(self):
        self.assertIsNotNone(rfc.RFC_TRACKER_TITLE_RE.match("RFC-76: settle brands"))
        self.assertIsNotNone(rfc.RFC_TRACKER_TITLE_RE.match("rfc-0067a: references"))
        self.assertIsNone(
            rfc.RFC_TRACKER_TITLE_RE.match(
                "Reject fields until lifetime anchors (RFC-0067) are implemented"
            )
        )


class MilestoneReportTests(unittest.TestCase):
    def test_report_orders_releases_and_marks_design_settlement(self):
        milestones = [
            {
                "title": "v0.17.0",
                "description": "Ownership completion.",
                "open_issues": 3,
                "closed_issues": 1,
                "html_url": "https://example.test/milestones/17",
            },
            {
                "title": "v0.14.0",
                "description": "Record finalization.",
                "open_issues": 2,
                "closed_issues": 2,
                "html_url": "https://example.test/milestones/14",
            },
        ]
        trackers = [{
            "rfc_id": "rfc-0122",
            "number": 847,
            "title": "RFC-0122: Borrow Checking — review",
            "milestone": "v0.17.0",
            "url": "https://example.test/issues/847",
            "labels": ["needs-design", "rfc-tracking"],
        }]

        report = rfc.build_milestone_report(milestones, trackers)

        self.assertLess(report.index("## v0.14.0"), report.index("## v0.17.0"))
        self.assertIn("Progress: 2/4 closed", report)
        self.assertIn("RFC-0122 #847", report)
        self.assertIn("design settlement", report)

    def test_theme_milestones_sort_by_horizon_after_the_numbered_release(self):
        milestones = [
            {"title": "Compiler MVP", "number": 37, "description": "Horizon: later. x"},
            {"title": "Borrow checking", "number": 29, "description": "Horizon: later. y"},
            {"title": "Website, docs and project", "number": 38, "description": "Horizon: parallel."},
            {"title": "Ownership core", "number": 43, "description": "Horizon: next."},
            {"title": "v0.14.1", "number": 46, "description": "Horizon: now."},
            {"title": "No horizon yet", "number": 1, "description": ""},
        ]

        ordered = [m["title"] for m in sorted(milestones, key=rfc.milestone_sort_key)]

        self.assertEqual(
            ordered,
            [
                "v0.14.1",
                "Ownership core",
                "Website, docs and project",
                "Borrow checking",
                "Compiler MVP",
                "No horizon yet",
            ],
        )


class ImplementedCoverageGateTests(unittest.TestCase):
    """`--to implemented` must accept spec-anchored coverage (ADR-0050 §5), not
    only `options.rfc` / prose citations (ADR-0049 §1)."""

    SPEC_ID = "spec.declarations.aspects.implementing-an-aspect.legality-13"

    def _rfc_file(self, tmp, coverage_block):
        p = Path(tmp) / "rfc-9999-example.md"
        p.write_text(
            "---\n"
            "id: rfc-9999\n"
            "title: \"Example\"\n"
            "status: integrated\n"
            f"{coverage_block}"
            "---\n\n"
            "## 1. The One Rule\n\nBody.\n"
        )
        return p

    def _fixture(self, tests_dir, body):
        (Path(tests_dir) / "f.toml").write_text(body)
        (Path(tests_dir) / "f.mtl").write_text("fun main() {}\n")

    def test_spec_anchored_section_counts_as_covered(self):
        with tempfile.TemporaryDirectory() as tmp, tempfile.TemporaryDirectory() as tests:
            rfc_path = self._rfc_file(
                tmp, f'coverage:\n  "1": {{ spec: "{self.SPEC_ID}" }}\n'
            )
            self._fixture(tests, f'[options]\nspec = ["{self.SPEC_ID}"]\n')
            self.assertEqual(
                rfc.uncovered_sections_for_implemented(
                    "rfc-9999", Path(tests), rfc_path
                ),
                set(),
            )

    def test_spec_link_without_a_citing_fixture_is_uncovered(self):
        with tempfile.TemporaryDirectory() as tmp, tempfile.TemporaryDirectory() as tests:
            rfc_path = self._rfc_file(
                tmp, f'coverage:\n  "1": {{ spec: "{self.SPEC_ID}" }}\n'
            )
            self._fixture(tests, "[options]\n")  # no spec = citation
            self.assertEqual(
                rfc.uncovered_sections_for_implemented(
                    "rfc-9999", Path(tests), rfc_path
                ),
                {"1"},
            )

    def test_a_skipped_fixture_does_not_cover_a_section(self):
        for skip in ('[options]\nskip = "pending: #1"\n', 'skip = "pending: #1"\n[options]\n'):
            with tempfile.TemporaryDirectory() as tmp, tempfile.TemporaryDirectory() as tests:
                rfc_path = self._rfc_file(
                    tmp, f'coverage:\n  "1": {{ spec: "{self.SPEC_ID}" }}\n'
                )
                self._fixture(tests, f'{skip}spec = ["{self.SPEC_ID}"]\nrfc = ["rfc-9999§1"]\n')
                (Path(tests) / "f.mtl").write_text("// RFC-9999§1\nfun main() {}\n")
                self.assertEqual(
                    rfc.uncovered_sections_for_implemented("rfc-9999", Path(tests), rfc_path),
                    {"1"},
                )

    def test_typed_exemption_still_counts(self):
        with tempfile.TemporaryDirectory() as tmp, tempfile.TemporaryDirectory() as tests:
            rfc_path = self._rfc_file(
                tmp,
                'coverage:\n  "1": { kind: untestable, reason: "no observable behavior" }\n',
            )
            self.assertEqual(
                rfc.uncovered_sections_for_implemented(
                    "rfc-9999", Path(tests), rfc_path
                ),
                set(),
            )


class PlannedMarkerTests(unittest.TestCase):
    """metel-core#985: stale `Planned for vX.Y.Z` callouts."""

    def test_regex_matches_only_the_planned_callout(self):
        self.assertEqual(
            rfc.PLANNED_MARKER_RE.match(
                "> **Planned for v0.16.0 (RFC-0122): shared XOR exclusive.**"
            ).group("ver"),
            "0.16.0",
        )
        self.assertIsNone(
            rfc.PLANNED_MARKER_RE.match("> **Changed in v0.13.0 (RFC-0111): ...**")
        )
        self.assertIsNone(
            rfc.PLANNED_MARKER_RE.match("> **Availability:** Since v0.13.0.")
        )

    def test_semver_orders_numerically(self):
        self.assertLess(rfc._semver("0.9.0"), rfc._semver("0.13.0"))
        self.assertLess(rfc._semver("0.13.0"), rfc._semver("0.16.0"))

    def _patch(self, tmp, dev="0.13.0", tests_dir=None):
        root = Path(tmp)
        (root / "reference" / "spec").mkdir(parents=True, exist_ok=True)
        self._orig = (rfc.REPO_ROOT, rfc.SPEC_DIR, rfc.ERROR_CODES_PATH,
                      rfc.current_dev_version, rfc.metel_core_tests_dir)
        rfc.REPO_ROOT = root
        rfc.SPEC_DIR = root / "reference" / "spec"
        rfc.ERROR_CODES_PATH = root / "reference" / "error-codes.md"
        rfc.current_dev_version = lambda: dev
        rfc.metel_core_tests_dir = lambda: tests_dir
        self.addCleanup(self._restore)

    def _restore(self):
        (rfc.REPO_ROOT, rfc.SPEC_DIR, rfc.ERROR_CODES_PATH,
         rfc.current_dev_version, rfc.metel_core_tests_dir) = self._orig

    def test_version_older_than_dev_is_flagged(self):
        with tempfile.TemporaryDirectory() as tmp:
            self._patch(tmp)
            (Path(tmp) / "reference" / "spec" / "types.md").write_text(
                "## References\n\n"
                "> **Planned for v0.11.0 (RFC-9999): a bygone feature.**\n"
            )
            (Path(tmp) / "reference" / "error-codes.md").write_text("# Errors\n")
            problems = rfc.planned_marker_problems()
            self.assertEqual(len(problems), 1)
            self.assertIn("v0.11.0", problems[0])
            self.assertIn("older than the in-progress v0.13.0", problems[0])

    def test_current_and_future_versions_not_flagged_by_version_check(self):
        with tempfile.TemporaryDirectory() as tmp:
            self._patch(tmp)
            (Path(tmp) / "reference" / "spec" / "types.md").write_text(
                "## A\n\n> **Planned for v0.13.0 (RFC-9999): landing now.**\n"
                "## B\n\n> **Planned for v0.16.0 (RFC-9999): later.**\n"
            )
            (Path(tmp) / "reference" / "error-codes.md").write_text("# Errors\n")
            self.assertEqual(rfc.planned_marker_problems(), [])

    def test_error_code_proof_flags_a_firing_code(self):
        with tempfile.TemporaryDirectory() as tmp, tempfile.TemporaryDirectory() as tests:
            self._patch(tmp, tests_dir=Path(tests))
            (Path(tmp) / "reference" / "spec" / "x.md").write_text("## X\n")
            (Path(tmp) / "reference" / "error-codes.md").write_text(
                "# Errors\n\n"
                "### T9999 — Example\n\n"
                "> **Planned for v0.99.0 (RFC-9999): not really.**\n\n"
                "Body.\n"
            )
            (Path(tests) / "f.toml").write_text('[expect]\ncode = "T9999"\n')
            problems = rfc.planned_marker_problems()
            self.assertTrue(
                any("T9999 is marked `Planned for`" in p for p in problems), problems
            )

    def test_styleguide_is_exempt(self):
        with tempfile.TemporaryDirectory() as tmp:
            self._patch(tmp)
            (Path(tmp) / "reference" / "spec" / "STYLEGUIDE.md").write_text(
                "## Planned\n\n> **Planned for v0.9.0 (RFC-9999): the example.**\n"
            )
            (Path(tmp) / "reference" / "error-codes.md").write_text("# Errors\n")
            self.assertEqual(rfc.planned_marker_problems(), [])


class SpecRuleReviewStalenessTests(unittest.TestCase):
    """metel-core#1192: a Formal Rule's own `last_reviewed` checkpoint against
    its citing fixture(s), same model as metel-core#1191 for the Architecture
    Spec."""

    SPEC_ID = "spec.example.legality-1"

    def setUp(self):
        self._orig_repo_root = rfc.REPO_ROOT
        self.addCleanup(self._restore)

    def _restore(self):
        rfc.REPO_ROOT = self._orig_repo_root

    def init_git(self, core):
        subprocess.run(["git", "-C", str(core), "init", "-q"], check=True, capture_output=True)
        subprocess.run(["git", "-C", str(core), "config", "user.email", "test@example.com"], check=True, capture_output=True)
        subprocess.run(["git", "-C", str(core), "config", "user.name", "test"], check=True, capture_output=True)

    def commit(self, core, message="commit"):
        subprocess.run(["git", "-C", str(core), "add", "-A"], check=True, capture_output=True)
        subprocess.run(["git", "-C", str(core), "commit", "-q", "-m", message], check=True, capture_output=True)
        return self.head(core)

    def head(self, core):
        return subprocess.check_output(["git", "-C", str(core), "rev-parse", "HEAD"], text=True).strip()

    def make_core(self, root, fixture_body, mtl_body="fun main() {}\n"):
        rfc.REPO_ROOT = Path(root)  # so spec_path.relative_to(REPO_ROOT) resolves
        core = Path(root) / "core"
        toml = core / "metel-interpreter/tests/integration/sources/example.toml"
        toml.parent.mkdir(parents=True)
        toml.write_text(fixture_body)
        toml.with_suffix(".mtl").write_text(mtl_body)
        self.init_git(core)
        self.commit(core, "initial")
        return core, toml

    PROSE = "Some rule prose.\n\n"

    def block(self, last_reviewed="", text=None):
        if text is None:
            text = rfc.spec_rule_text_hash(self.PROSE)
        suffix = f" text={text}" if text else ""
        marker = f"<!-- rfc.py:last_reviewed {last_reviewed}{suffix} -->\n" if last_reviewed else ""
        return self.PROSE + marker

    def test_a_marker_without_a_text_hash_is_an_error(self):
        with tempfile.TemporaryDirectory() as tmp:
            core, toml = self.make_core(tmp, '[options]\nspec = ["spec.example.legality-1"]\n')
            level, message = rfc.spec_review_finding(
                core, self.SPEC_ID, Path(tmp) / "x.md", self.block(self.head(core), text=""), [toml]
            )
            self.assertEqual("error", level)
            self.assertIn("no `text=` hash", message)
            self.assertIn(rfc.spec_rule_text_hash(self.PROSE), message)

    def test_a_rule_edited_after_its_review_is_an_error(self):
        with tempfile.TemporaryDirectory() as tmp:
            core, toml = self.make_core(tmp, '[options]\nspec = ["spec.example.legality-1"]\n')
            block = self.block(self.head(core)).replace("Some rule prose.", "The opposite rule.")
            level, message = rfc.spec_review_finding(core, self.SPEC_ID, Path(tmp) / "x.md", block, [toml])
            self.assertEqual("error", level)
            self.assertIn("rule text changed", message)

    def test_generated_regions_comments_and_markers_do_not_change_the_hash(self):
        base = rfc.spec_rule_text_hash("Some rule\nprose.\n")
        noisy = (
            "> **Pending** metel-core#1 not yet.\n\nSome rule   prose.\n"
            "<!-- rfc.py:last_reviewed abcdef1 text=000000000000 -->\n"
            "<!-- rfc.py:fixtures:start -->\n<details>x</details>\n<!-- rfc.py:fixtures:end -->\n"
            "<!-- rfc.py:exemption:rendered:start -->\n<span>y</span>\n<!-- rfc.py:exemption:rendered:end -->\n"
        )
        self.assertEqual(base, rfc.spec_rule_text_hash(noisy))
        self.assertNotEqual(base, rfc.spec_rule_text_hash("Other rule prose."))
        # A block body may end inside its fixtures list, before the region's end marker.
        unclosed = "Some rule prose.\n<!-- rfc.py:fixtures:start -->\n<details>a fixture</details>\n"
        self.assertEqual(base, rfc.spec_rule_text_hash(unclosed))

    def test_no_citing_fixture_is_not_flagged(self):
        with tempfile.TemporaryDirectory() as tmp:
            core, _ = self.make_core(tmp, '[options]\nspec = ["spec.example.legality-1"]\n')
            self.assertIsNone(
                rfc.spec_review_staleness(
                    core, self.SPEC_ID, Path("x.md"), self.block(), []
                )
            )

    def test_missing_last_reviewed_with_a_citing_fixture_is_a_finding(self):
        with tempfile.TemporaryDirectory() as tmp:
            core, toml = self.make_core(tmp, '[options]\nspec = ["spec.example.legality-1"]\n')
            problem = rfc.spec_review_staleness(
                core, self.SPEC_ID, Path(tmp) / "x.md", self.block(), [toml]
            )
            self.assertIsNotNone(problem)
            self.assertIn("no `last_reviewed` marker", problem)

    def test_reviewed_at_the_latest_touch_is_not_a_finding(self):
        with tempfile.TemporaryDirectory() as tmp:
            core, toml = self.make_core(tmp, '[options]\nspec = ["spec.example.legality-1"]\n')
            sha = self.head(core)
            problem = rfc.spec_review_staleness(
                core, self.SPEC_ID, Path(tmp) / "x.md", self.block(sha), [toml]
            )
            self.assertIsNone(problem)

    def test_fixture_touched_after_last_reviewed_is_a_finding(self):
        with tempfile.TemporaryDirectory() as tmp:
            core, toml = self.make_core(tmp, '[options]\nspec = ["spec.example.legality-1"]\n')
            old_sha = self.head(core)
            toml.with_suffix(".mtl").write_text("fun main() {\n    1;\n}\n")
            new_sha = self.commit(core, "change the fixture's .mtl")
            problem = rfc.spec_review_staleness(
                core, self.SPEC_ID, Path(tmp) / "x.md", self.block(old_sha), [toml]
            )
            self.assertIsNotNone(problem)
            self.assertIn(new_sha[:12], problem)
            self.assertIn(old_sha[:12], problem)

    def test_sidecar_only_change_is_also_caught(self):
        with tempfile.TemporaryDirectory() as tmp:
            core, toml = self.make_core(tmp, '[options]\nspec = ["spec.example.legality-1"]\n')
            old_sha = self.head(core)
            toml.write_text('[options]\nspec = ["spec.example.legality-1"]\nerror = ["T9999"]\n')
            new_sha = self.commit(core, "change the sidecar only")
            problem = rfc.spec_review_staleness(
                core, self.SPEC_ID, Path(tmp) / "x.md", self.block(old_sha), [toml]
            )
            self.assertIsNotNone(problem)
            self.assertIn(new_sha[:12], problem)

    def test_unresolvable_last_reviewed_sha_is_a_finding(self):
        with tempfile.TemporaryDirectory() as tmp:
            core, toml = self.make_core(tmp, '[options]\nspec = ["spec.example.legality-1"]\n')
            problem = rfc.spec_review_staleness(
                core, self.SPEC_ID, Path(tmp) / "x.md", self.block("deadbeefcafe"), [toml]
            )
            self.assertIsNotNone(problem)
            self.assertIn("is not a commit reachable", problem)

    def test_a_missing_marker_is_an_error_level_finding(self):
        with tempfile.TemporaryDirectory() as tmp:
            core, toml = self.make_core(tmp, '[options]\nspec = ["spec.example.legality-1"]\n')
            level, message = rfc.spec_review_finding(
                core, self.SPEC_ID, Path(tmp) / "x.md", self.block(), [toml]
            )
            self.assertEqual("error", level)
            self.assertIn("no `last_reviewed` marker", message)

    def test_a_fixture_moved_after_the_review_is_a_warning_level_finding(self):
        with tempfile.TemporaryDirectory() as tmp:
            core, toml = self.make_core(tmp, '[options]\nspec = ["spec.example.legality-1"]\n')
            reviewed = self.head(core)
            toml.with_suffix(".mtl").write_text("fun main() { let x := 1; }\n")
            self.commit(core, "move the cited fixture")
            level, message = rfc.spec_review_finding(
                core, self.SPEC_ID, Path(tmp) / "x.md", self.block(reviewed), [toml]
            )
            self.assertEqual("warning", level)
            self.assertIn("touched by", message)

    def test_an_unreachable_review_commit_is_a_warning_level_finding(self):
        with tempfile.TemporaryDirectory() as tmp:
            core, toml = self.make_core(tmp, '[options]\nspec = ["spec.example.legality-1"]\n')
            level, message = rfc.spec_review_finding(
                core, self.SPEC_ID, Path(tmp) / "x.md", self.block("deadbeefcafe"), [toml]
            )
            self.assertEqual("warning", level)
            self.assertIn("not a commit reachable", message)

    def test_apply_strict_keeps_warnings_advisory_by_default(self):
        self.assertEqual((["hard"], ["soft"]), rfc.apply_strict(["hard"], ["soft"], False))

    def test_apply_strict_turns_warnings_into_problems(self):
        self.assertEqual((["hard", "soft"], []), rfc.apply_strict(["hard"], ["soft"], True))


class SpecBlockBodiesTests(unittest.TestCase):
    def test_splits_the_spec_corpus_into_per_block_text(self):
        with tempfile.TemporaryDirectory() as tmp:
            spec_dir = Path(tmp)
            (spec_dir / "example.md").write_text(
                "##### Legality Rule {#spec.example.legality-1}\n\n"
                "First rule's prose.\n\n"
                "##### Dynamic Semantics {#spec.example.dynamics-1}\n\n"
                "Second rule's prose.\n"
            )
            orig_spec_dir = rfc.SPEC_DIR
            rfc.SPEC_DIR = spec_dir
            try:
                blocks = rfc.spec_block_bodies()
            finally:
                rfc.SPEC_DIR = orig_spec_dir
            self.assertIn("First rule's prose.", blocks["spec.example.legality-1"][1])
            self.assertNotIn("Second rule's prose.", blocks["spec.example.legality-1"][1])
            self.assertIn("Second rule's prose.", blocks["spec.example.dynamics-1"][1])


class SidecarTomlTests(unittest.TestCase):
    """Fixture sidecars are real TOML: arrays may span lines, carry comments
    and trailing commas, and hold strings that contain commas."""

    MULTILINE = (
        "[options]\n"
        "spec = [\n"
        '    "spec.types.generics.open-rows.legality-1",   # first\n'
        '    "spec.types.generics.open-rows.legality-2",\n'
        "]\n"
        "rfc = [ \"rfc-0121\" ,\n"
        '        "rfc-0123§1" ]\n'
        "error = [\n"
        '    "T0033",\n'
        "]\n"
        'spec_title = "  A title, with a comma  "\n'
        "\n"
        "[expect]\n"
        'status = "typecheck_error"\n'
        'code = "T0033"\n'
        "line = 7\n"
    )

    def test_multiline_arrays_are_read(self):
        self.assertEqual(
            rfc._sidecar_spec_ids(self.MULTILINE),
            [
                "spec.types.generics.open-rows.legality-1",
                "spec.types.generics.open-rows.legality-2",
            ],
        )
        self.assertEqual(
            rfc.sidecar_options_list(self.MULTILINE, "rfc"), ["rfc-0121", "rfc-0123§1"]
        )
        self.assertEqual(rfc.sidecar_options_list(self.MULTILINE, "error"), ["T0033"])

    def test_scalars_and_expect(self):
        self.assertEqual(rfc._sidecar_spec_title(self.MULTILINE), "A title, with a comma")
        expect = rfc._sidecar_expect(self.MULTILINE)
        self.assertEqual(expect["status"], "typecheck_error")
        self.assertEqual(expect["code"], "T0033")
        self.assertEqual(expect["line"], "7")

    def test_default_status_and_missing_keys(self):
        self.assertEqual(rfc._sidecar_expect("")["status"], "success")
        self.assertEqual(rfc.sidecar_options_list("[options]\n", "spec"), [])
        self.assertEqual(rfc.sidecar_options_list("not = [valid", "spec"), [])

    def test_scanners_see_multiline_sidecars(self):
        with tempfile.TemporaryDirectory() as tmp:
            tests_dir = Path(tmp)
            (tests_dir / "a.toml").write_text(self.MULTILINE)
            cited = rfc.scan_spec_citations(tests_dir)
            self.assertEqual(
                sorted(cited), [
                    "spec.types.generics.open-rows.legality-1",
                    "spec.types.generics.open-rows.legality-2",
                ]
            )
            sidecar, _ = rfc.scan_fixture_citations(tests_dir)
            self.assertIn("rfc-0121", sidecar)
            self.assertEqual(list(rfc.scan_error_code_citations(tests_dir)), ["T0033"])
            self.assertEqual(list(rfc.scan_error_code_expectations(tests_dir)), ["T0033"])
            self.assertEqual(rfc.uncited_own_error_code_fixtures(tests_dir), [])


class SkippedFixtureTests(unittest.TestCase):
    """A fixture the harness skips is not evidence: its rule is pending, not tested."""

    SPEC_ID = "spec.types.generics.open-rows.legality-1"

    def corpus(self, **skips):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        tests_dir = Path(tmp.name) / "metel-interpreter" / "tests"
        tests_dir.mkdir(parents=True)
        for name, skip in skips.items():
            (tests_dir / f"{name}.mtl").write_text("fun main() {}\n")
            (tests_dir / f"{name}.toml").write_text(
                "[options]\n"
                + (f'skip = "{skip}"\n' if skip else "")
                + f'spec = ["{self.SPEC_ID}"]\nerror = ["T0033"]\n'
                + '[expect]\nstatus = "typecheck_error"\ncode = "T0033"\n'
            )
        return tests_dir

    def pending(self, tests_dir):
        return rfc.pending_spec_citations(tests_dir, rfc.scan_spec_citations(tests_dir))

    def test_only_running_fixtures_are_citations(self):
        tests_dir = self.corpus(runs=None, waits="pending: #1")
        names = lambda cited, key: sorted(p.stem for p in cited[key])
        for scan, key in (
            (rfc.scan_spec_citations, self.SPEC_ID),
            (rfc.scan_error_code_citations, "T0033"),
        ):
            self.assertEqual(names(scan(tests_dir), key), ["runs"])
            self.assertEqual(names(scan(tests_dir, skipped=True), key), ["waits"])
            self.assertEqual(names(scan(tests_dir, skipped=None), key), ["runs", "waits"])
        self.assertEqual(names(rfc.scan_error_code_expectations(tests_dir), "T0033"), ["runs"])
        self.assertEqual(self.pending(tests_dir), {})

    def test_a_rule_with_only_skipped_fixtures_is_pending_until_implemented(self):
        tests_dir = self.corpus(waits="pending: #1")
        self.assertEqual(rfc.scan_spec_citations(tests_dir), {})
        for stage, uncovered, pending in (("integrated", set(), {"1"}), ("implemented", {"1"}, set())):
            entry = rfc.per_rfc_coverage(
                {"rfc-9999": {"1"}}, {}, {"rfc-9999": {"1": self.SPEC_ID}}, {"rfc-9999": stage},
                {}, {}, {}, self.pending(tests_dir),
            )["rfc-9999"]
            self.assertEqual((entry[1], entry[5]), (uncovered, pending), stage)

    def test_skipped_fixtures_are_listed_apart(self):
        tests_dir = self.corpus(runs=None, waits="pending: #1", waits_too="pending: #2")
        text = rfc.fixtures_block_text(list(tests_dir.glob("*.toml")), tests_dir.parent.parent)
        self.assertEqual(text.count("<details class=\"spec-fixture\""), 3)
        self.assertLess(text.index("<em>Tested by</em>"), text.index("Not run yet (2)"))
        self.assertEqual(rfc.fixtures_block_text([], tests_dir), "")


class BucketTests(unittest.TestCase):
    def problems(self, frontmatter):
        import contextlib
        import io
        from unittest import mock

        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "rfcs" / "rfc-0001-x.md"
            path.parent.mkdir(parents=True)
            path.write_text(f"---\nid: rfc-0001\n{frontmatter}---\n\n## Summary\n")
            with mock.patch.multiple(
                rfc,
                REPO_ROOT=Path(tmp),
                INDEX_PATH=Path(tmp) / "no-index.md",
                find_rfc_files=lambda: [path],
                fetch_open_milestoned_rfc_trackers=lambda **kw: ([], None),
                status_citation_problems=lambda stages: [],
                retired_host_references=lambda: [],
                registry_drift_problem=lambda: None,
                spec_exemption_problems=lambda: [],
                planned_marker_problems=lambda: [],
                coverage_check_problems=lambda warnings=None: ([], []),
            ), contextlib.redirect_stdout(io.StringIO()):
                return rfc.cmd_check(argparse.Namespace(strict=False))

    def test_open_rfcs_need_a_known_bucket(self):
        self.assertIn("bucket is ''", self.problems("status: draft\n")[0])
        self.assertIn("bucket is 'big'", self.problems("status: draft\nbucket: big\n")[0])
        self.assertEqual([], self.problems("status: draft\nbucket: core\n"))
        self.assertIn("bucket", self.problems("status: under-review\ntracking: x\n")[0])
        self.assertEqual([], self.problems("status: refused\n"))

    def test_a_draft_may_have_a_tracker_but_no_implementation_tracker(self):
        base = "status: draft\nbucket: core\n"
        self.assertEqual([], self.problems(base + "tracking: x\n"))
        self.assertIn("impl_tracking", self.problems(base + "impl_tracking: x\n")[0])


class FlatLayoutTests(unittest.TestCase):
    """2027-01-02: every RFC sits in rfcs/ and its status is its frontmatter `status:` field."""

    def test_the_status_is_required_and_must_be_a_status(self):
        self.assertIn("is not a status", BucketTests().problems("bucket: core\n")[0])
        self.assertIn("is not a status", BucketTests().problems("status: postponed\nbucket: core\n")[0])

    def test_a_transition_edits_the_frontmatter_and_does_not_move_the_file(self):
        from unittest import mock

        with tempfile.TemporaryDirectory() as tmp:
            rfcs = Path(tmp) / "rfcs"
            rfcs.mkdir()
            path = rfcs / "rfc-0001-x.md"
            path.write_text("---\nid: rfc-0001\ntitle: \"X\"\nstatus: draft\n---\n\n## Summary\n")
            with mock.patch.multiple(rfc, REPO_ROOT=Path(tmp), RFCS_DIR=rfcs, INDEX_PATH=Path(tmp) / "no-index.md"):
                rfc.do_transition("rfc-0001", "under-review", "Reviewed.", {"tracking": "x"})
            self.assertEqual(["rfc-0001-x.md"], sorted(p.name for p in rfcs.iterdir()))
            self.assertEqual("under-review", rfc.parse_file(path)[0]["status"])

    def test_a_path_through_a_retired_status_folder_is_a_path_reference(self):
        self.assertTrue(rfc.PATH_REF_RE.search("rfcs/4-implemented/rfc-0071-ownership.md"))
        self.assertTrue(rfc.PATH_REF_RE.search("rfcs/rfc-0071-ownership.md"))
        self.assertIsNone(rfc.PATH_REF_RE.search("rfcs/rfc-NNNN-slug.md"))


class StatusMentionTests(unittest.TestCase):
    """2027-01-02: a document does not state another RFC's status."""

    def found(self, text, own=None):
        return [snippet for _, snippet in rfc.status_mention_findings(text, own)]

    def test_status_statements_are_found(self):
        for text in (
            "See RFC-0074 (Shared Ownership, draft).",
            "Resolved by RFC-0151 (`4-implemented`): tuples.",
            "`Ord` is proposed in RFC-0062, which is still `0-draft`; `Hash` has none.",
            "It waits until RFC-0109 is accepted.",
            "RFC-0055 is now superseded.",
            "This follows the integrated RFC-0071.",
        ):
            self.assertTrue(self.found(text), text)

    def test_dated_events_relations_self_and_code_are_allowed(self):
        for text in (
            "RFC-0274 was accepted 2026-12-30.",
            "RFC-0148 (superseded by RFC-0146) is history.",
            "RFC-0159 is superseded by RFC-0067.",
            "RFC-0034 superseded RFC-0002 Q2, which superseded RFC-0155.",
            "RFC-0144 (Patterns, `superseded` by RFC-0302) is history.",
            "RFC-0049's framing at the time this RFC was integrated.",
            "RFC-0074 (Shared Ownership) adds `Rc`.",
            "```\nRFC-0074 (draft)\n```",
            "---\nstatus: draft\n---\nText.",
            "> **Status — accepted.** RFC-0001 is accepted.",
            "Not `RFC-0074 (Shared Ownership, draft)`, as an example.",
            'It asked "what happens if RFC-0100 is refused?" and answered.',
        ):
            self.assertEqual([], self.found(text), text)
        self.assertEqual([], self.found("RFC-0001 (this RFC, draft) says so.", own="rfc-0001"))


class RfcLineTests(unittest.TestCase):
    """2027-01-02: every RFC design issue carries `RFC: <url of the RFC file on main>`."""

    def problems(self, body):
        tracker = {"rfc_id": "rfc-0283", "number": 2415, "url": "https://x/2415", "body": body}
        paths = {"rfc-0283": Path("rfcs/rfc-0283-panic-unwinding.md")}
        return rfc.rfc_line_problems([tracker], paths)

    def test_the_line_names_the_rfc_file_on_main(self):
        url = "https://github.com/metel-lang/metel-docs/blob/main/rfcs/rfc-0283-panic-unwinding.md"
        self.assertEqual([], self.problems(f"RFC: {url}\n\nDesign review."))
        self.assertIn("has no `RFC:` line", self.problems("Design review of RFC-0283.")[0])
        self.assertIn("it has `RFC: https://x`", self.problems("RFC: https://x\n")[0])

    def test_an_issue_for_an_unknown_rfc_is_not_reported(self):
        tracker = {"rfc_id": "rfc-9999", "number": 1, "url": "u", "body": ""}
        self.assertEqual([], rfc.rfc_line_problems([tracker], {}))


class CheckWiringTests(unittest.TestCase):
    """metel-core#1510: how `cmd_check` treats a freshness signal, with everything slow or
    corpus-dependent stubbed out."""

    def run_check(self, strict, hard=()):
        import contextlib
        import io
        from unittest import mock

        out = io.StringIO()
        with tempfile.TemporaryDirectory() as tmp, mock.patch.multiple(
            rfc,
            REPO_ROOT=Path(tmp),
            INDEX_PATH=Path(tmp) / "no-index.md",
            find_rfc_files=lambda: [],
            fetch_open_milestoned_rfc_trackers=lambda **kw: ([{"rfc_id": "rfc-9999"}], None),
            scheduled_draft_problems=lambda stages, trackers: ["tracker is stale"],
            status_citation_problems=lambda stages: [],
            retired_host_references=lambda: list(hard),
            registry_drift_problem=lambda: None,
            spec_exemption_problems=lambda: [],
            planned_marker_problems=lambda: [],
            coverage_check_problems=lambda warnings=None: (
                ([] if warnings is None else warnings.append("review is due") or []),
                [],
            ),
        ), contextlib.redirect_stdout(out):
            problems = rfc.cmd_check(argparse.Namespace(strict=strict))
        return problems, out.getvalue()

    def test_freshness_signals_are_warnings_by_default(self):
        problems, output = self.run_check(strict=False)
        self.assertEqual([], problems)
        self.assertIn("warning: tracker is stale", output)
        self.assertIn("warning: review is due", output)
        self.assertIn("2 warning(s)", output)

    def test_freshness_signals_fail_under_strict(self):
        problems, output = self.run_check(strict=True)
        self.assertEqual(["tracker is stale", "review is due"], problems)
        self.assertNotIn("warning:", output)
        self.assertIn("2 problem(s)", output)

    def test_a_hard_problem_fails_in_both_modes(self):
        for strict in (False, True):
            problems, _ = self.run_check(strict, hard=["retired host cited"])
            self.assertIn("retired host cited", problems)


class IntegrationGapTests(unittest.TestCase):
    """Coverage after integration: blocked rules are pending, the baseline only
    shrinks, and deferred parts are parsed and checked."""

    def test_a_section_linked_to_a_blocked_rule_is_pending_once_integrated(self):
        for stage, uncovered, pending in (("integrated", set(), {"1"}), ("implemented", {"1"}, set())):
            entry = rfc.per_rfc_coverage(
                {"rfc-9999": {"1"}}, {}, {"rfc-9999": {"1": "spec.x.legality-1"}},
                {"rfc-9999": stage}, {}, {}, {}, {}, frozenset({"spec.x.legality-1"}),
            )["rfc-9999"]
            self.assertEqual((entry[1], entry[5]), (uncovered, pending), stage)

    def test_baseline_growth_is_reported_and_shrinking_is_not(self):
        old = {"rfc": {"rfc-0001": ["1"]}, "spec": ["spec.a.legality-1"]}
        cov = {"rfc-0001": ({"1", "2"}, {"1", "2"}, None, set(), set(), set())}
        growth = rfc.coverage_baseline_growth(old, cov, ["spec.a.legality-1", "spec.b.legality-1"])
        self.assertEqual(growth, ["rfc-0001 sections 2", "spec blocks spec.b.legality-1"])
        shrunk = {"rfc-0001": ({"1"}, set(), None, set(), set(), set())}
        self.assertEqual(rfc.coverage_baseline_growth(old, shrunk, []), [])
        self.assertEqual(rfc.coverage_baseline_growth(None, cov, ["spec.b.legality-1"]), [])

    def test_deferred_parts_are_parsed_beside_the_spec_link(self):
        fm = (
            'coverage:\n'
            '  "3": { spec: "spec.x.legality-1", deferred: [{ ref: "rfc-0290", what: "cells" }, '
            '{ ref: "metel-core#2439", what: "indexing `a[i]` and `&[T]`" }] }\n'
            '  "4": { spec: "spec.x.legality-2" }\n'
        )
        self.assertEqual(
            rfc.parse_coverage_spec_links(fm), {"3": "spec.x.legality-1", "4": "spec.x.legality-2"}
        )
        self.assertEqual(
            rfc.parse_coverage_deferred(fm),
            {"3": [("rfc-0290", "cells"), ("metel-core#2439", "indexing `a[i]` and `&[T]`")]},
        )

    def test_a_transition_puts_the_new_stage_first_in_the_index_entry(self):
        with tempfile.TemporaryDirectory() as tmp:
            index = Path(tmp) / "INDEX.md"
            index.write_text("- **RFC-0122** *(accepted 2026-12-22 for v0.18.0)* — Borrow Checking\n")
            self.assertTrue(rfc.update_index_status(
                "rfc-0122", "integrated", "2026-12-23",
                "https://github.com/metel-lang/metel-core/issues/847", index,
            ))
            self.assertEqual(
                index.read_text(),
                "- **RFC-0122** *(integrated 2026-12-23, implementation metel-core#847; "
                "accepted 2026-12-22 for v0.18.0)* — Borrow Checking\n",
            )
            self.assertFalse(rfc.update_index_status("rfc-0001", "accepted", "2026-12-23", "", index))

    def test_an_index_entry_without_a_parenthetical_gets_one(self):
        with tempfile.TemporaryDirectory() as tmp:
            index = Path(tmp) / "INDEX.md"
            index.write_text("- **RFC-0071** — Ownership and Move Semantics\n")
            self.assertTrue(rfc.update_index_status(
                "rfc-0071", "under-review", "2026-12-23",
                "https://github.com/metel-lang/metel-core/issues/5", index,
            ))
            self.assertEqual(
                index.read_text(),
                "- **RFC-0071** *(under review 2026-12-23, tracking metel-core#5)* — Ownership and Move Semantics\n",
            )

    def test_a_deferred_list_must_consist_of_whole_items(self):
        whole = '{ ref: "rfc-0124", what: "slices" }, { ref: "rfc-0277", what: "str" }'
        self.assertTrue(rfc.COVERAGE_DEFERRED_LIST_RE.fullmatch(whole))
        for broken in (
            '{ ref: "rfc-0124", what: "slices" }, { what: "other", ref: "rfc-9999" }',
            '{ ref: "rfc-0124", what: "slices" } { ref: "rfc-0277", what: "str" }',
        ):
            self.assertIsNone(rfc.COVERAGE_DEFERRED_LIST_RE.fullmatch(broken), broken)

    def test_only_lines_under_coverage_are_entries(self):
        fm = 'title: x\n"a": { not coverage }\ncoverage:\n  "1": { spec: "s" }\nstatus: draft\n'
        self.assertEqual([line for _n, line in rfc.coverage_block_lines(fm)], ['  "1": { spec: "s" }'])

    def test_a_yaml_comment_after_an_entry_is_not_part_of_it(self):
        line = '  "5": { kind: elsewhere, reason: "see metel-core#949, #2156", ref: "rfc-0147" }  # moved'
        self.assertTrue(rfc.COVERAGE_FM_ENTRY_RE.fullmatch(rfc.coverage_entry_text(line)))
        plain = '  "5": { kind: elsewhere, reason: "see metel-core#949, #2156", ref: "rfc-0147" }'
        self.assertTrue(rfc.COVERAGE_FM_ENTRY_RE.fullmatch(rfc.coverage_entry_text(plain)))

    def test_a_lettered_rfc_id_is_an_rfc_ref(self):
        self.assertTrue(rfc.RFC_REF_ID_RE.fullmatch("rfc-0067a"))
        self.assertIsNone(rfc.RFC_REF_ID_RE.fullmatch("later"))

    def test_baseline_entries_added_over_the_base(self):
        old = {"rfc": {"rfc-0001": ["1"]}, "spec": ["spec.a"]}
        new = {"rfc": {"rfc-0001": ["1", "2"], "rfc-0002": ["3"]}, "spec": ["spec.a", "spec.b"]}
        self.assertEqual(rfc.baseline_added_entries(old, new), ["rfc-0001 §2", "rfc-0002 §3", "spec.b"])
        self.assertEqual(rfc.baseline_added_entries(new, old), [])


class ReviewTextHashTests(unittest.TestCase):
    def test_a_space_inside_a_code_span_is_meaningful(self):
        self.assertNotEqual(rfc.spec_rule_text_hash('Write `"a b"`.'), rfc.spec_rule_text_hash('Write `"a  b"`.'))
        self.assertEqual(rfc.spec_rule_text_hash("Write  it\nnow."), rfc.spec_rule_text_hash("Write it now."))

    def test_a_rewrapped_tracking_marker_does_not_change_the_hash(self):
        one = "> **Pending** metel-core#1 not yet built.\n\nRule."
        two = "> **Pending** metel-core#1 not yet\n> built.\n\nRule."
        self.assertEqual(rfc.spec_rule_text_hash(one), rfc.spec_rule_text_hash(two))

    def test_an_unclosed_region_other_than_fixtures_hides_nothing(self):
        self.assertNotEqual(
            rfc.spec_rule_text_hash("Rule.\n<!-- rfc.py:origins:start -->\nMore rule."),
            rfc.spec_rule_text_hash("Rule.\n<!-- rfc.py:origins:start -->\nOther rule."),
        )


if __name__ == "__main__":
    unittest.main()


class SpecAnchorLinkTests(unittest.TestCase):
    """A prose link into a rule must land on that rule's heading (the lost dyn-aspect rules of metel-docs#988)."""

    def _pages(self, pages):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        root = Path(tmp.name)
        files = []
        for name, text in pages.items():
            p = root / name
            p.parent.mkdir(parents=True, exist_ok=True)
            p.write_text(text)
            files.append(p)
        return files

    RULE = "##### Legality Rule {#spec.a.b.legality-1}\n\nText.\n"

    def test_a_link_to_a_rule_on_its_own_page_passes(self):
        files = self._pages({"a.md": "[words](#spec.a.b.legality-1)\n\n" + self.RULE})
        self.assertEqual(rfc.spec_anchor_link_problems(files), [])

    def test_a_link_to_a_rule_on_another_page_resolves_the_path(self):
        files = self._pages({"x/a.md": self.RULE, "y/c.md": "[words](../x/a.md#spec.a.b.legality-1)\n"})
        self.assertEqual(rfc.spec_anchor_link_problems(files), [])

    def test_a_link_to_a_rule_that_no_page_declares_is_a_problem(self):
        files = self._pages({"a.md": "[words](#spec.a.b.legality-2)\n\n" + self.RULE})
        problems = rfc.spec_anchor_link_problems(files)
        self.assertEqual(len(problems), 1)
        self.assertIn("not declared anywhere", problems[0])

    def test_a_link_naming_the_wrong_page_is_a_problem(self):
        files = self._pages({"a.md": self.RULE, "c.md": "[words](#spec.a.b.legality-1)\n"})
        problems = rfc.spec_anchor_link_problems(files)
        self.assertEqual(len(problems), 1)
        self.assertIn("declared in another file", problems[0])

    def test_a_link_inside_a_code_fence_is_an_example_and_is_skipped(self):
        files = self._pages({"c.md": "```markdown\n[words](#spec.a.b.legality-9)\n```\n"})
        self.assertEqual(rfc.spec_anchor_link_problems(files), [])

    def test_a_route_without_an_extension_resolves(self):
        files = self._pages({"x/a.md": self.RULE, "c.md": "[words](x/a#spec.a.b.legality-1)\n"})
        self.assertEqual(rfc.spec_anchor_link_problems(files), [])
