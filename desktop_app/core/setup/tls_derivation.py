"""
desktop_app.core.setup.tls_derivation — faz-win-132

Single source of truth for mapping a firma's ``server_type`` to the Traefik TLS
mode used by every deploy. Replaces the old manual local/cloud toggle on the
Kurulum/Bakım screen (faz-win-80): the firma record now decides.

  server_type == "cloud" → ("acme",  firma.acme_email)   # Let's Encrypt
  otherwise              → ("local", "")                  # self-signed default
"""

from __future__ import annotations

from typing import Tuple


def tls_mode_for(company) -> Tuple[str, str]:
    """Return ``(tls_mode, acme_email)`` for *company* (faz-win-132).

    ``tls_mode`` is Traefik's ``"acme"`` (cloud / Let's Encrypt) or ``"local"``
    (self-signed default cert). ``acme_email`` is the firma's Let's Encrypt
    e-mail, stripped, and only meaningful for ``"acme"``. A ``None`` company
    (nothing selected) is treated as local. The caller is responsible for
    aborting when the mode is ``"acme"`` but the e-mail is blank (a UI concern).
    """
    server_type = (getattr(company, "server_type", "local") or "local").strip().lower()
    if server_type == "cloud":
        return "acme", (getattr(company, "acme_email", "") or "").strip()
    return "local", ""
