import importlib.util
import subprocess
import sys
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parent.parent
GUARD = ROOT / "tools" / "check_action_pins.py"
WORKFLOW = ROOT / ".github" / "workflows" / "tests.yml"


def load_guard():
    """Import the guard from its path; ``tools`` is a script directory, not a package."""
    specification = importlib.util.spec_from_file_location("check_action_pins", GUARD)
    module = importlib.util.module_from_spec(specification)
    specification.loader.exec_module(module)
    return module


guard = load_guard()


class ActionPinTests(unittest.TestCase):
    def test_every_workflow_in_this_repository_pins_its_actions(self) -> None:
        findings = []
        for path in guard.workflow_paths():
            text = path.read_text(encoding="utf-8")
            findings.extend(
                f"{path.name}:{number}: {reference} — {problem}"
                for number, reference, problem in guard.offending_references(text)
            )

        self.assertEqual(findings, [], "a moved tag could substitute different workflow code after review")

    def test_at_least_one_workflow_reference_exists_to_check(self) -> None:
        references = [
            reference
            for path in guard.workflow_paths()
            for _, reference, _ in guard.action_references(path.read_text(encoding="utf-8"))
        ]

        self.assertTrue(references, "the guard must not pass by finding nothing to inspect")

    def test_the_guard_rejects_mutable_and_ambiguous_references(self) -> None:
        unacceptable = {
            "actions/checkout@v4": "a tag the upstream owner can move",
            "actions/setup-python@v5": "a tag the upstream owner can move",
            "actions/cache@main": "a branch",
            "octo/act@3d3c42e": "a short SHA",
            "octo/act": "no version at all",
            "docker://alpine:3.19": "a floating image tag",
        }

        for reference, reason in unacceptable.items():
            with self.subTest(reference=reference):
                self.assertIsNotNone(guard.reference_problem(reference, None), reason)

    def test_the_guard_accepts_pins_local_actions_and_digests(self) -> None:
        acceptable = [
            ("actions/checkout@" + "3d3c42e5aac5ba805825da76410c181273ba90b1", "v7.0.1"),
            ("./.github/actions/setup", None),
            ("docker://alpine@sha256:" + "a" * 64, None),
        ]

        for reference, comment in acceptable:
            with self.subTest(reference=reference):
                self.assertIsNone(guard.reference_problem(reference, comment))

    def test_a_pin_without_a_release_comment_is_rejected(self) -> None:
        sha = "3d3c42e5aac5ba805825da76410c181273ba90b1"

        self.assertIsNotNone(guard.reference_problem(f"actions/checkout@{sha}", None))
        self.assertIsNotNone(guard.reference_problem(f"actions/checkout@{sha}", "pinned"))
        self.assertIsNone(guard.reference_problem(f"actions/checkout@{sha}", "v7.0.1"))

    def test_the_guard_reads_uses_lines_in_both_step_shapes(self) -> None:
        text = "\n".join(
            [
                "    steps:",
                "      - uses: octo/act@aaa # v1",
                "      - name: named step",
                '        uses: "octo/other@bbb"',
            ]
        )

        self.assertEqual(
            guard.action_references(text),
            [(2, "octo/act@aaa", "v1"), (4, "octo/other@bbb", None)],
        )

    def test_the_guard_reports_a_failure_exit_code_to_continuous_integration(self) -> None:
        completed = subprocess.run([sys.executable, str(GUARD)], cwd=ROOT, capture_output=True, text=True)

        self.assertEqual(completed.returncode, 0, completed.stderr)

    def test_continuous_integration_runs_both_payload_guards(self) -> None:
        workflow = WORKFLOW.read_text(encoding="utf-8")

        self.assertIn("python tools/check_action_pins.py", workflow)
        self.assertIn("python tools/check_release_payload.py", workflow)

    def test_the_checkout_step_does_not_leave_a_token_in_the_worktree(self) -> None:
        workflow = WORKFLOW.read_text(encoding="utf-8")

        self.assertIn("persist-credentials: false", workflow)

    def test_the_workflow_grants_read_only_permissions(self) -> None:
        workflow = WORKFLOW.read_text(encoding="utf-8")

        self.assertIn("permissions:\n  contents: read\n", workflow)


if __name__ == "__main__":
    unittest.main()
