# Contributing

Bug reports, documentation improvements, tests, and focused pull requests are
welcome.

## Before proposing a change

Open an issue before implementing a large feature or a change to the profile or
CLI contracts. Small fixes can go directly to a pull request.

Read these documents in order:

1. `README.md`
2. `docs/repository-guide.md`
3. `spec.md`
4. `docs/architecture.md`
5. `docs/development-plan.md`

## Scope and safety

Every contribution must preserve these rules:

- One preset represents one workspace, never a whole desktop session.
- Restore operates only in the active, empty workspace.
- Existing windows are never closed, moved, or reorganized.
- No autostart or automatic restore.
- Profiles never contain shell commands, PIDs, URLs, browser tabs, document
  paths, credentials, environment variables, or history.
- QML passes a fixed executable and separate arguments; profile data never
  becomes shell source.
- A blocked or partial restore must be reported without destructive rollback.
- The backend remains Python standard-library-only unless a dependency is
  discussed and accepted first.

Changes outside these boundaries require an explicit design decision before
implementation.

## What may ship in the repository

Installing the plugin clones this repository into the Omarchy plugin
directory, so every tracked file is delivered to end users. Files that
configure a coding assistant must therefore stay untracked: inside an
installed plugin they become an instruction channel in someone else's
environment, and the Omarchy Plugin Marketplace rejects payloads that carry
one.

`tools/check_release_payload.py` enforces this recursively over the tracked
tree and runs in the test suite and in CI. `.gitignore` already covers the
common names, so a local, untracked assistant configuration is fine. Put
contributor documentation in a neutrally named file instead: this document,
`docs/repository-guide.md`, or anything else under `docs/`.

## What the build may execute

The same reasoning applies to continuous integration. A workflow step written
as `uses: actions/checkout@v4` names a tag the upstream owner can move, so code
nobody reviewed can run against this repository on the next push. Every
`uses:` reference must name a full 40-character commit SHA and carry a trailing
comment naming the release it pins:

```yaml
- uses: actions/checkout@3d3c42e5aac5ba805825da76410c181273ba90b1 # v7.0.1
```

`tools/check_action_pins.py` enforces this and runs in the suite and in CI.
Update a pin deliberately — resolve the new release to its commit, change the
SHA and the comment together, and say in the pull request which release you
moved to. Adding a new action to the workflow is a change worth an issue
first: each one is third-party code with access to the build.

## Development workflow

Create a branch, keep the change focused, and add or update tests alongside the
implementation. Then run:

```sh
python -m unittest discover -v
omarchy plugin validate .
```

The suite already runs both supply-chain guards; run them alone when you are
only touching packaging or CI:

```sh
python tools/check_release_payload.py
python tools/check_action_pins.py
```

For QML or manifest changes, also run this when `qmllint` is available:

```sh
qmllint -I /usr/share/omarchy/shell BarWidget.qml Panel.qml qml/*.qml
```

Live desktop behavior should be tested in a disposable workspace. Do not use
real browser sessions, private documents, or credentials as fixtures or review
evidence.

## Pull requests

A pull request should:

- explain the user-visible behavior and motivation;
- identify any safety or compatibility impact;
- include tests or explain why none are needed;
- update `CHANGELOG.md` under **Unreleased** for user-visible changes;
- update the relevant specification or architecture document only when its
  contract actually changes;
- avoid unrelated refactors.

Do not bump the release version in ordinary pull requests. The maintainer does
that once when cutting a release.

## Reporting security issues

Do not open a public issue for a vulnerability. Follow [SECURITY.md](SECURITY.md).

