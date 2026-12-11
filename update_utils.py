"""Pure helpers used by the GitHub updater (kept independent of Qt for tests)."""

from __future__ import annotations

import re
import urllib.parse


ALLOWED_GITHUB_HOSTS = {
    "api.github.com",
    "github.com",
    "release-assets.githubusercontent.com",
    "objects.githubusercontent.com",
}


def parse_version(value: str):
    """Parse stable x.y.z / vx.y.z versions into a comparable tuple."""
    match = re.fullmatch(r"v?(\d+)\.(\d+)\.(\d+)", str(value).strip())
    if not match:
        raise ValueError(f"Unsupported version format: {value!r}")
    return tuple(int(part) for part in match.groups())


def extract_sha256(text: str):
    match = re.search(r"\b([a-fA-F0-9]{64})\b", str(text))
    return match.group(1).lower() if match else None


def validate_github_download_url(url: str) -> None:
    parsed = urllib.parse.urlparse(url)
    host = (parsed.hostname or "").lower()
    allowed = host in ALLOWED_GITHUB_HOSTS or host.endswith(".githubusercontent.com")
    if parsed.scheme != "https" or not allowed:
        raise ValueError("GitHub вернул небезопасную ссылку загрузки.")
