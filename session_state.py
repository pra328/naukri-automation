"""Export and restore the Naukri browser session for Selenium automation."""

import json
import os
from pathlib import Path
from urllib.parse import urlparse

from selenium.common.exceptions import TimeoutException
from selenium.webdriver.common.by import By
from selenium.webdriver.remote.webdriver import WebDriver
from selenium.webdriver.support.ui import WebDriverWait

NAUKRI_ORIGIN = "https://www.naukri.com"
PROFILE_URL = f"{NAUKRI_ORIGIN}/mnjuser/profile"
PROFILE_MARKER = (
    "//input[@type='file']"
    " | //button[contains(translate(normalize-space(.), "
    "'ABCDEFGHIJKLMNOPQRSTUVWXYZ', 'abcdefghijklmnopqrstuvwxyz'), 'upload resume')]"
    " | //span[contains(translate(normalize-space(.), "
    "'ABCDEFGHIJKLMNOPQRSTUVWXYZ', 'abcdefghijklmnopqrstuvwxyz'), 'upload resume')]"
    " | //a[contains(translate(normalize-space(.), "
    "'ABCDEFGHIJKLMNOPQRSTUVWXYZ', 'abcdefghijklmnopqrstuvwxyz'), 'upload resume')]"
    " | //button[contains(translate(normalize-space(.), "
    "'ABCDEFGHIJKLMNOPQRSTUVWXYZ', 'abcdefghijklmnopqrstuvwxyz'), 'edit profile')]"
    " | //span[contains(translate(normalize-space(.), "
    "'ABCDEFGHIJKLMNOPQRSTUVWXYZ', 'abcdefghijklmnopqrstuvwxyz'), 'edit profile')]"
)


def _is_naukri_domain(domain: str) -> bool:
    host = domain.lstrip(".").lower()
    return host == "naukri.com" or host.endswith(".naukri.com")


def export_session(driver: WebDriver, output_path: Path) -> None:
    """Write Naukri cookies and the current origin's web storage to disk."""
    origin = driver.execute_script("return window.location.origin")
    parsed_origin = urlparse(origin)
    if parsed_origin.scheme != "https" or not _is_naukri_domain(parsed_origin.hostname or ""):
        raise RuntimeError("Open an authenticated Naukri page before exporting the session.")

    cookies = driver.execute_cdp_cmd("Storage.getCookies", {}).get("cookies", [])
    session = {
        "version": 1,
        "origin": origin,
        "cookies": [
            cookie
            for cookie in cookies
            if _is_naukri_domain(str(cookie.get("domain", "")))
        ],
        "localStorage": driver.execute_script(
            "return Object.fromEntries("
            "Array.from({length: localStorage.length}, (_, i) => "
            "[localStorage.key(i), localStorage.getItem(localStorage.key(i))]))"
        ),
        "sessionStorage": driver.execute_script(
            "return Object.fromEntries("
            "Array.from({length: sessionStorage.length}, (_, i) => "
            "[sessionStorage.key(i), sessionStorage.getItem(sessionStorage.key(i))]))"
        ),
    }

    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text(json.dumps(session, separators=(",", ":")), encoding="utf-8")
    if os.name != "nt":
        output_path.chmod(0o600)


def restore_session(driver: WebDriver, session_path: Path) -> str:
    """Restore a previously exported Naukri session into a fresh browser."""
    if not session_path.is_file():
        raise FileNotFoundError(
            f"Session file not found: {session_path}. Decode SESSION_STATE_B64 first."
        )

    try:
        session = json.loads(session_path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as error:
        raise RuntimeError("The saved Naukri session file is unreadable or invalid.") from error

    origin = session.get("origin")
    parsed_origin = urlparse(origin) if isinstance(origin, str) else None
    if (
        session.get("version") != 1
        or parsed_origin is None
        or parsed_origin.scheme != "https"
        or not _is_naukri_domain(parsed_origin.hostname or "")
        or not isinstance(session.get("cookies"), list)
        or not isinstance(session.get("localStorage"), dict)
        or not isinstance(session.get("sessionStorage"), dict)
    ):
        raise RuntimeError("The saved Naukri session file has an unsupported format.")

    driver.get(origin)
    driver.delete_all_cookies()
    for saved_cookie in session["cookies"]:
        domain = str(saved_cookie.get("domain", ""))
        if not _is_naukri_domain(domain):
            continue

        cookie = {
            key: saved_cookie[key]
            for key in ("name", "value", "path", "domain", "secure", "httpOnly", "sameSite")
            if key in saved_cookie
        }
        expiry = saved_cookie.get("expires")
        if not saved_cookie.get("session") and isinstance(expiry, (int, float)) and expiry > 0:
            cookie["expiry"] = int(expiry)
        if "name" not in cookie or "value" not in cookie:
            raise RuntimeError("The saved Naukri session contains an invalid cookie.")
        driver.add_cookie(cookie)

    driver.execute_script(
        """
        for (const storage of [localStorage, sessionStorage]) {
            storage.clear();
        }
        for (const [key, value] of Object.entries(arguments[0])) {
            localStorage.setItem(key, value);
        }
        for (const [key, value] of Object.entries(arguments[1])) {
            sessionStorage.setItem(key, value);
        }
        """,
        session["localStorage"],
        session["sessionStorage"],
    )
    return origin


def require_valid_session(driver: WebDriver) -> None:
    """Require the Naukri profile and its resume control before automation."""
    driver.get(PROFILE_URL)
    current_url = driver.current_url.lower()
    if (
        "naukri.com" not in current_url
        or "login" in current_url
        or "mnjuser/profile" not in current_url
    ):
        raise RuntimeError(
            "The saved Naukri session is expired or invalid. "
            "Re-run scripts/export-session.py and update SESSION_STATE_B64."
        )

    login_fields = driver.find_elements(By.CSS_SELECTOR, "input#usernameField, input#passwordField")
    if any(field.is_displayed() for field in login_fields):
        raise RuntimeError(
            "Naukri requires a new sign-in. "
            "Re-run scripts/export-session.py and update SESSION_STATE_B64."
        )

    try:
        WebDriverWait(driver, 15).until(
            lambda browser: browser.find_elements(By.XPATH, PROFILE_MARKER)
        )
    except TimeoutException as error:
        raise RuntimeError(
            "Could not verify the authenticated Naukri profile (profile controls not found). "
            "The session may be expired or the profile page may have changed."
        ) from error
