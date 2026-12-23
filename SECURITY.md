# Security Policy

## Supported versions

Security fixes are provided for the latest published release. Users should
follow the [migration instructions](README.md#upgrading-from-workspace-layout-presets-030-and-earlier) for versions through 0.3.0. For 0.4.0 and later, update with:

```sh
omarchy plugin update io.github.smariconde.workspace-layouts
```

## Reporting a vulnerability

Please do not disclose a vulnerability in a public issue. Use GitHub's
[private vulnerability reporting form](https://github.com/smariconde/omarchy-workspace-layout-presets/security/advisories/new).

Include the affected version, Omarchy and Hyprland versions, reproduction
steps, potential impact, and any suggested mitigation. Do not include real
credentials, private profile contents, browser data, or unrelated system logs.

You should receive an acknowledgement within seven days. A fix and disclosure
timeline will be coordinated according to severity and reproducibility.

## Security boundary

This plugin runs with the permissions of the current user, as all third-party
Omarchy plugins do. It does not require `sudo`, install hooks, network access,
or background services. Restore launches only locally installed `.desktop`
entries and refuses unsafe or unverified inputs.

## Supply chain

Installing the plugin clones this repository, so the tracked tree is the
installed tree. It carries no coding-assistant instruction files, no install
hooks, and no runtime dependency beyond the Python standard library, and
`tools/check_release_payload.py` fails the build if that changes.

The release workflow pins every third-party GitHub Action to a full
40-character commit SHA rather than a movable tag, runs with read-only
`contents` permission, and checks out without persisting credentials.
`tools/check_action_pins.py` fails the build if an unpinned reference appears.

