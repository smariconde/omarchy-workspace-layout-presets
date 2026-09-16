# Omarchy Plugin Marketplace submission

Use this draft only after the release has been committed, tagged, pushed, and
published as a GitHub Release. The repository owner must personally confirm
every checklist statement before opening the issue.

## Re-verifying a new commit

A marketplace review pins one commit, not a branch name, so every blocker it
raises is answered by publishing a new default-branch HEAD and naming that SHA
explicitly in the verification form.

Two blockers have been raised and closed so far:

1. **Commit `c59ce43` — agent instruction files in the installable root.**
   `AGENTS.md` and `CLAUDE.md` were agent-control instruction channels inside
   the installed plugin scope. Both were untracked in `v0.2.0`; their content
   moved to `docs/repository-guide.md` and `CONTRIBUTING.md`, and
   `tools/check_release_payload.py` fails the suite and CI if any assistant
   instruction file reappears anywhere in the tracked tree.
2. **Commit `54f097b` — mutable action tags in CI.**
   `.github/workflows/tests.yml` ran `actions/checkout@v4` and
   `actions/setup-python@v5` on push and pull request. A moved tag could
   substitute different executable workflow code after review. Both are now
   pinned to full 40-character commit SHAs of reviewed releases
   (`actions/checkout` `3d3c42e5aac5ba805825da76410c181273ba90b1`, v7.0.1;
   `actions/setup-python` `5fda3b95a4ea91299a34e894583c3862153e4b97`, v7.0.0),
   the job keeps read-only `contents` permission and checks out with
   `persist-credentials: false`, and `tools/check_action_pins.py` fails the
   suite and CI if any workflow reference stops naming an immutable commit.

Both fixes ship in `v0.2.1`. After pushing the release, use the marketplace
verification form to request validation and the security baseline for the exact
new default-branch HEAD, stating its commit SHA.

## Listing metadata

- **Category:** `Productivity`
- **Tags:** `hyprland`, `quickshell`, `workspaces`
- **Suggested missing tag:** none

## Issue title

```text
[Plugin]: Workspace Layout Presets
```

## Issue body

```markdown
### Repository URL

https://github.com/smariconde/omarchy-workspace-layout-presets

### Category

Productivity

### Tags

hyprland, quickshell, workspaces

### Suggest a missing tag

_No response_

### Maintainer notes

A deliberately small and safety-focused workspace preset widget. It saves one
active Dwindle workspace and restores it only into an empty active workspace.
It has no autostart, automatic restore, shell command profiles, network access,
install hooks, privileges, or third-party runtime dependencies.

Tested live on Omarchy 4.0.2 with Quickshell 0.3.1 and Hyprland 0.56.2. The
repository includes 155 automated tests, a documented security boundary, and
a read-only preview plus fresh compatibility checks before every restore.

Two supply-chain guards run in the suite and in CI and keep the state a review
sees from drifting: the installable tree carries no coding-assistant
instruction files, and every GitHub Action in the workflow is pinned to a full
commit SHA rather than a movable tag.

### Submission checklist

- [ ] The repository is public and contains installation and removal instructions.
- [ ] I have documented the plugin license and any external dependencies.
- [ ] I confirm that I own or have permission to submit this plugin and its preview assets.
- [ ] The plugin does not overwrite user configuration without explicit consent.
- [ ] I understand that approval is for listing and is not a security review.
```

After confirming the statements, change each box to `[x]` and open the official
submission form:

<https://github.com/omacom/omarchy-plugin-marketplace/issues/new?template=submit-plugin.yml>
