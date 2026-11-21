#!/usr/bin/env python3
"""Refresh the Naukri profile using the saved session, without password login."""

import os
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from session_state import require_valid_session, restore_session  # noqa: E402
from utility import cleanup, refresh_profile, setup_driver  # noqa: E402


def main() -> None:
    repository_root = Path(__file__).resolve().parents[1]
    session_path = repository_root / "auth" / "session.json"
    resume_path = Path(
        os.environ.get(
            "RESUME_FILE_PATH",
            str(repository_root / "resume.pdf"),
        )
    ).expanduser()
    if not resume_path.is_file():
        raise FileNotFoundError(
            f"Resume file not found: {resume_path}. Set RESUME_FILE_PATH to a valid file."
        )

    driver = None
    try:
        driver = setup_driver()
        restore_session(driver, session_path)
        require_valid_session(driver)
        print("Naukri session validated; refreshing the profile.")
        refresh_profile(driver, str(resume_path))
    finally:
        if driver is not None:
            cleanup(driver)


if __name__ == "__main__":
    main()
