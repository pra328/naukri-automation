# Naukri Profile Automation

Refreshes the Naukri profile using Selenium and a manually authenticated browser
session. GitHub Actions does not store or submit your username, password, MFA
code, or CAPTCHA response.

## First-time setup

1. Install the dependencies with `python -m pip install -r requirements-github.txt`
   and ensure Chrome is installed.
2. From the repository root, run `python scripts/export-session.py`.
3. Sign in in the visible browser, complete any MFA/CAPTCHA, then return to the
   terminal and press Enter. The script confirms the profile page and writes
   `auth/session.json`.
4. Add the emitted base64 value as the repository Actions secret
   `SESSION_STATE_B64`. With GNU `base64` and GitHub CLI:

   ```sh
   base64 -w 0 auth/session.json | gh secret set SESSION_STATE_B64
   ```

   On Windows PowerShell:

   ```powershell
   [Convert]::ToBase64String([IO.File]::ReadAllBytes("auth/session.json")) |
     gh secret set SESSION_STATE_B64
   ```

5. Ensure the repository has `resume.pdf` at its root (or configure
   `RESUME_FILE_PATH` in the workflow), then run **Naukri profile refresh**
   from the Actions tab to test.

The `.gitignore` excludes `auth/` and `session.json`. Never commit or share
the session file or the printed base64 value: they grant access to your account.
Use a dedicated service/bot account with the least permissions the site allows.

## Refresh an expired session

When a run reports an expired/invalid session, sign in again locally with
`python scripts/export-session.py` and update the
`SESSION_STATE_B64` Actions secret using the command above. Session lifetime is
controlled by Naukri and may be shortened or revoked at any time; rotate the
secret whenever the session is re-exported or suspected to be exposed.

## Troubleshooting and limitations

- CAPTCHA, MFA, or device checks must be completed manually during export.
  Re-export if Naukri asks for sign-in again.
- Naukri may bind sessions to the source IP, browser, or user agent. A session
  created on your computer may be rejected by GitHub-hosted runners; use a
  self-hosted runner on a trusted network if permitted, or re-authenticate
  using a supported method.
- Cookies and browser storage are credentials. Do not print or upload them as
  workflow artifacts. The workflow masks the secret and removes the decoded
  file even when a step fails.
- GitHub Actions secrets are limited to 48 KB. The exporter checks the
  base64-encoded size; if it is too large, remove unnecessary site data or use
  an encrypted external secret manager rather than splitting the session
  across multiple secrets.
- Automated sign-in can be blocked by account policy or bot detection. Do not
  attempt to bypass challenges; re-export manually and follow the site's terms.
