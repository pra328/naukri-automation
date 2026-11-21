#!/usr/bin/env python3
"""Open Naukri for a manual sign-in and export its session for GitHub Actions."""

import base64
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from session_state import export_session, require_valid_session  # noqa: E402
from utility import cleanup, setup_manual_driver  # noqa: E402


def main() -> None:
    output_path = Path(__file__).resolve().parents[1] / "auth" / "session.json"
    driver = None
    try:
        driver = setup_manual_driver()
        driver.get("https://www.naukri.com/nlogin/login")
        print("Sign in to Naukri in the visible browser and complete any MFA or CAPTCHA.")
        input("When your profile is open, press Enter here to verify and export the session...")

        require_valid_session(driver)
        export_session(driver, output_path)
        encoded = base64.b64encode(output_path.read_bytes()).decode("ascii")
        if len(encoded) > 48 * 1024:
            raise RuntimeError(
                "The encoded session exceeds GitHub's 48 KB secret limit. "
                "Reduce stored site data or use an encrypted external secret store."
            )

        print(f"Session saved to {output_path}. Treat it like a password.")
        print("Set this value as the GitHub Actions secret SESSION_STATE_B64:")
        print(encoded)
    finally:
        if driver is not None:
            cleanup(driver)


if __name__ == "__main__":
    main()
