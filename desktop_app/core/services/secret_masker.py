"""
SecretMasker — Phase 57

Utility for preventing accidental exposure of sensitive values in
diagnostics, log lines, and support bundles.

Design principles
─────────────────
  - Pure logic: no I/O, no side-effects, safe to call from any layer.
  - Conservative: it is better to over-redact than to under-redact.
  - Offline-first: no network calls; heuristic only.

What counts as sensitive
────────────────────────
  - URL credentials  (user:pass@host — the "userinfo" component per RFC 3986)
  - Dict/mapping keys whose names suggest secrets:
      ``password``, ``passwd``, ``secret``, ``token``, ``api_key``,
      ``apikey``, ``credential``, ``auth``, ``bearer``, ``private_key``
  - Free-text patterns commonly associated with secrets:
      ``Authorization: Bearer …``
      ``password=…`` (query-string or form style)
      ``token=…``
      ``api_key=…``

What is NOT redacted
────────────────────
  - URLs with no userinfo component (safe to keep scheme + host + path)
  - Numeric/boolean field values even if their key looks suspicious
    (e.g. ``password_length``: 16 is not a secret in the usual sense,
    but the value 16 is harmless; the heuristic only redacts strings)
"""

from __future__ import annotations

import re
from typing import Any, Dict

# ---------------------------------------------------------------------------
# Compiled patterns
# ---------------------------------------------------------------------------

# Pattern matching the "userinfo@" part of a URL:
#   scheme://user:pass@host/...
#   scheme://user@host/...
_URL_USERINFO_RE = re.compile(
    r"(?P<scheme>[a-zA-Z][a-zA-Z0-9+\-.]*://)(?P<userinfo>[^@/]+@)",
    re.ASCII,
)

# Pattern for dict keys that suggest the value is a secret.
# Case-insensitive; matches anywhere in the key string.
_SENSITIVE_KEY_RE = re.compile(
    r"password|passwd|secret|token|api[_\-]?key|apikey|"
    r"credential|auth(?:orization)?|bearer|private[_\-]?key",
    re.IGNORECASE,
)

# Patterns in free text that typically precede a secret value.
# Each pattern captures everything up to and including the separator,
# then a replacement is used to keep the prefix but hide the value.
_TEXT_PATTERNS: list[tuple[re.Pattern, str]] = [
    # "Authorization: Bearer <token>"
    (
        re.compile(r"(Authorization\s*:\s*Bearer\s+)\S+", re.IGNORECASE),
        r"\1[REDACTED]",
    ),
    # "password=<value>" (query string / form body / config)
    (
        re.compile(r"(password\s*=\s*)\S+", re.IGNORECASE),
        r"\1[REDACTED]",
    ),
    # "token=<value>"
    (
        re.compile(r"(token\s*=\s*)\S+", re.IGNORECASE),
        r"\1[REDACTED]",
    ),
    # "api_key=<value>" or "apikey=<value>"
    (
        re.compile(r"(api[_\-]?key\s*=\s*)\S+", re.IGNORECASE),
        r"\1[REDACTED]",
    ),
    # "secret=<value>"
    (
        re.compile(r"(secret\s*=\s*)\S+", re.IGNORECASE),
        r"\1[REDACTED]",
    ),
]

# Replacement token used in all cases
_REDACTED = "[REDACTED]"


# ---------------------------------------------------------------------------
# SecretMasker
# ---------------------------------------------------------------------------

class SecretMasker:
    """Collection of pure-function masking helpers.

    All methods are ``@staticmethod`` so the class does not need to be
    instantiated and can be used directly:  ``SecretMasker.mask_url(url)``.
    """

    # Public regex for tests and extensions
    SENSITIVE_KEY_PATTERN: re.Pattern = _SENSITIVE_KEY_RE

    @staticmethod
    def mask_url(url: str) -> str:
        """Remove the ``userinfo`` component from *url* if present.

        ``https://admin:secret@example.com/api``
        →  ``https://[REDACTED]@example.com/api``

        Parameters
        ----------
        url:
            A URL string.  Non-strings are returned unchanged.

        Returns
        -------
        str
            URL with ``user:pass`` (or ``user``) replaced by ``[REDACTED]``.
        """
        if not isinstance(url, str):
            return url
        return _URL_USERINFO_RE.sub(
            lambda m: f"{m.group('scheme')}{_REDACTED}@", url
        )

    @staticmethod
    def mask_dict(data: Dict[str, Any]) -> Dict[str, Any]:
        """Return a shallow copy of *data* with sensitive string values redacted.

        Keys matching :data:`_SENSITIVE_KEY_RE` have their string values
        replaced with ``"[REDACTED]"``.  Non-string values (ints, bools,
        None, nested dicts) are left untouched.

        Parameters
        ----------
        data:
            Any mapping.  Non-dict values are returned as-is.

        Returns
        -------
        dict
            New dict with the same keys; sensitive string values replaced.
        """
        if not isinstance(data, dict):
            return data  # type: ignore[return-value]
        result: Dict[str, Any] = {}
        for key, value in data.items():
            if (isinstance(key, str) and _SENSITIVE_KEY_RE.search(key)
                    and isinstance(value, str)):
                result[key] = _REDACTED
            else:
                result[key] = value
        return result

    @staticmethod
    def mask_text(text: str) -> str:
        """Replace known secret patterns in free-form *text* with ``[REDACTED]``.

        Patterns handled:
          - ``Authorization: Bearer <token>``
          - ``password=<value>``
          - ``token=<value>``
          - ``api_key=<value>``
          - ``secret=<value>``

        Parameters
        ----------
        text:
            Any string (log message, request body, etc.).

        Returns
        -------
        str
            Text with secrets replaced by ``[REDACTED]``.
        """
        if not isinstance(text, str):
            return text
        for pattern, replacement in _TEXT_PATTERNS:
            text = pattern.sub(replacement, text)
        return text
