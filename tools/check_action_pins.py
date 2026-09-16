#!/usr/bin/env python3
"""Refuse workflow steps that call a third-party action through a mutable tag.

``actions/checkout@v4`` does not name code; it names a label the upstream owner
can move. Whoever controls that tag can point it at different JavaScript after
a reviewer has read the workflow, and the next push runs the new code with this
repository's checkout and token. A 40-character commit SHA names one immutable
tree, so a review of the workflow stays true.

Every ``uses:`` reference must therefore be one of:

* ``owner/repo@<40 hex characters>`` with a trailing ``# vX.Y.Z`` comment that
  records which reviewed release the pin corresponds to;
* a local action such as ``./.github/actions/setup``, which is reviewed as part
  of this repository;
* ``docker://image@sha256:<digest>``.

The version comment is not decoration: without it nobody can tell which release
a pin is frozen at, and the pin silently rots instead of being updated on
purpose.

Run it directly, or let ``tests/test_action_pins.py`` run it with the suite::

    python tools/check_action_pins.py

Exit status is 0 when every reference is pinned and 1 when one is not.
"""

from __future__ import annotations

import re
import sys
from pathlib import Path


ROOT = Path(__file__).resolve().parent.parent
WORKFLOW_DIRECTORY = ROOT / ".github" / "workflows"

#: A ``uses:`` line, with the optional ``# v1.2.3`` comment that follows it.
USES_LINE = re.compile(
    r"""^\s*(?:-\s+)?uses:\s*
        (?P<quote>['"]?)(?P<reference>[^'"\s#]+)(?P=quote)
        \s*(?:\#\s*(?P<comment>\S.*?))?\s*$""",
    re.VERBOSE,
)

#: A full-length git object name. Short SHAs are ambiguous and are rejected.
COMMIT_SHA = re.compile(r"^[0-9a-f]{40}$")

#: A container digest, the immutable equivalent for ``docker://`` references.
IMAGE_DIGEST = re.compile(r"^sha256:[0-9a-f]{64}$")

#: What a pin's trailing comment has to look like to identify a release.
VERSION_COMMENT = re.compile(r"^v?\d+(\.\d+)*")


def workflow_paths() -> list[Path]:
    """Return every workflow file GitHub Actions would execute, sorted."""
    if not WORKFLOW_DIRECTORY.is_dir():
        return []
    return sorted(
        path
        for path in WORKFLOW_DIRECTORY.iterdir()
        if path.is_file() and path.suffix in {".yml", ".yaml"}
    )


def action_references(text: str) -> list[tuple[int, str, str | None]]:
    """Return ``(line number, reference, trailing comment)`` for each ``uses:``."""
    references = []
    for number, line in enumerate(text.splitlines(), start=1):
        match = USES_LINE.match(line)
        if match:
            references.append((number, match["reference"], match["comment"]))
    return references


def reference_problem(reference: str, comment: str | None) -> str | None:
    """Return why ``reference`` may not be used, or ``None`` when it is fine."""
    if reference.startswith(("./", "../")):
        return None

    if reference.startswith("docker://"):
        _, _, digest = reference.partition("@")
        if not IMAGE_DIGEST.match(digest):
            return "container image is not pinned to a sha256 digest"
        return None

    name, separator, version = reference.partition("@")
    if not separator:
        return "no version is given at all"
    if not COMMIT_SHA.match(version):
        kind = "a short or malformed SHA" if re.fullmatch(r"[0-9a-fA-F]{7,39}", version) else "a mutable tag or branch"
        return f"{kind}; pin {name} to a full 40-character commit SHA"
    if comment is None or not VERSION_COMMENT.match(comment):
        return "pinned, but no trailing '# vX.Y.Z' comment records which release the SHA is"
    return None


def offending_references(text: str) -> list[tuple[int, str, str]]:
    """Return ``(line number, reference, reason)`` for each unacceptable ``uses:``."""
    offenders = []
    for number, reference, comment in action_references(text):
        problem = reference_problem(reference, comment)
        if problem:
            offenders.append((number, reference, problem))
    return offenders


def main() -> int:
    findings = []
    for path in workflow_paths():
        text = path.read_text(encoding="utf-8")
        for number, reference, problem in offending_references(text):
            findings.append(f"  {path.relative_to(ROOT).as_posix()}:{number}: {reference} — {problem}")

    if not findings:
        return 0

    print("Workflow actions must be pinned to reviewed commit SHAs:", file=sys.stderr)
    for finding in findings:
        print(finding, file=sys.stderr)
    print(
        "\nA tag can be moved to different executable code after a reviewer has\n"
        "read the workflow. Resolve the release you intend to use to its commit,\n"
        "for example:\n"
        "\n"
        "    gh api repos/actions/checkout/tags --jq '.[] | \"\\(.name) \\(.commit.sha)\"'\n"
        "\n"
        "then write 'uses: actions/checkout@<40-char sha> # v7.0.1'.",
        file=sys.stderr,
    )
    return 1


if __name__ == "__main__":
    raise SystemExit(main())
