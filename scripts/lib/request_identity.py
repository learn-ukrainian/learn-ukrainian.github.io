"""Canonical HTTP User-Agent identity for Learn Ukrainian scripts (#8999).

Every script that sends outgoing HTTP requests identifies the project honestly
and provides the public GitHub issue tracker as contact — never a browser
impersonation token and never a personal email or address.
"""

from __future__ import annotations

PROJECT_NAME = "LearnUkrainian"
PROJECT_CONTACT_URL = "https://github.com/learn-ukrainian/learn-ukrainian.github.io/issues"

# Browser-impersonation tokens forbidden in outgoing User-Agent headers.
BROWSER_USER_AGENT_TOKENS: tuple[str, ...] = (
    "mozilla/",
    "chrome/",
    "chromium/",
    "safari/",
    "firefox/",
    "edg/",
    "applewebkit/",
    "gecko/",
    "trident/",
    "msie ",
    "opr/",
)

# HTTP status codes indicating a foreign host refused automated access.
ACCESS_REFUSED_STATUS_CODES: frozenset[int] = frozenset({401, 403})


class AccessRefusedError(RuntimeError):
    """Raised when a remote site refuses our honest project User-Agent."""

    def __init__(self, url: str, status_code: int, detail: str = "") -> None:
        self.url = url
        self.status_code = status_code
        self.detail = detail
        suffix = f" ({detail})" if detail else ""
        super().__init__(
            f"Access refused (HTTP {status_code}) by {url}{suffix}; "
            "stopping without browser-name fallback."
        )


def contains_browser_token(user_agent: str) -> str | None:
    """Return the first forbidden browser token found in ``user_agent``, or None."""
    lower = user_agent.lower()
    for token in BROWSER_USER_AGENT_TOKENS:
        if token in lower:
            return token
    return None


def build_user_agent(
    product: str = PROJECT_NAME,
    version: str = "1.0",
    *details: str,
    plus_contact: bool = True,
) -> str:
    """Build an honest RFC 9110 User-Agent header with the public project contact URL.

    Raises ValueError if the resulting header contains a browser impersonation
    token, CR/LF characters, empty product/version, or an ``@`` address.
    """
    product_clean = product.strip()
    version_clean = version.strip()
    if not product_clean or not version_clean:
        raise ValueError("User-Agent product and version must be non-empty")
    parts = [detail.strip() for detail in details if detail and detail.strip()]
    contact = f"+{PROJECT_CONTACT_URL}" if plus_contact else PROJECT_CONTACT_URL
    comment = "; ".join([*parts, contact])
    header = f"{product_clean}/{version_clean} ({comment})"
    if "\r" in header or "\n" in header:
        raise ValueError("User-Agent header must not contain CR/LF")
    browser_token = contains_browser_token(header)
    if browser_token is not None:
        raise ValueError(f"User-Agent must not contain browser token {browser_token!r}")
    if "@" in header:
        raise ValueError("User-Agent must not contain a personal email or address")
    return header


DEFAULT_USER_AGENT: str = build_user_agent()
