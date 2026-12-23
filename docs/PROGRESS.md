# Project progress

## 2026-12-23 / Early Alpha 4

Published the [junction fix](https://github.com/pranavshantagiri/CDESK/releases/tag/v0.3.0-alpha.4) and verified [Scoop upgrade and shell reconnect](https://github.com/pranavshantagiri/CDESK/actions/runs/51261824987) using a staged manifest. All 136 Python and 17 Rust tests passed locally. The [portable shutdown report](https://github.com/pranavshantagiri/CDESK/issues/10) and authenticated gateway checks are still open. This branch change updates documentation only.

## 2026-12-23 / Early Alpha 3

[Early Alpha 3 for Windows](https://github.com/pranavshantagiri/CDESK/releases/tag/v0.3.0-alpha.3) is published. It includes the compact Home, optional motion, gateway setup, agent tabs, Git isolation and recording. The release candidate passed 135 client tests, 16 Rust tests and the [hosted Windows checks](https://github.com/pranavshantagiri/CDESK/actions/runs/51154076907). Local portable shutdown failures remain under [#10](https://github.com/pranavshantagiri/CDESK/issues/10). Gateway tests used a loopback fixture. Main source is unchanged.

## 2026-12-22 / Development previews

Updated the public Home, provider and model screenshots with sample data. Linked development setup and panel controls. The development branch passed 129 client tests and a loopback OpenCode check. Main application code and the published ZIP are unchanged.

## 2026-12-22 / Public README

The project landing page now distinguishes Early Alpha 2 from the development branch, illustrates embedded model selection using synthetic data and links to the installer milestone. Checked the published F8, F2 and F3 bindings against the release tag and preserved the [main source instructions](MAIN.md). This is a documentation-only change.

See the [development log](https://github.com/pranavshantagiri/CDESK/blob/codex/early-alpha/docs/PROGRESS.md) for feature tests, releases and optimization checkpoints.
