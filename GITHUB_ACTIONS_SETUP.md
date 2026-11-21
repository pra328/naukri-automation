# GitHub Actions session setup

The session-based workflow is
`.github/workflows/naukri-session-automation.yml`. It runs daily at 06:00 IST,
on relevant pushes, and can also be started manually.

For initial setup, session export, updating the `SESSION_STATE_B64` secret,
session expiry, and troubleshooting, see the
[Naukri Profile Automation README](./README.md).

The workflow has read-only repository permissions, does not use password
secrets, and removes `auth/session.json` at the end of every job. Treat the
exported session as a credential and keep the repository private.
