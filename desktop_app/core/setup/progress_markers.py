"""
desktop_app.core.setup.progress_markers — faz-win-47

Pure, dependency-free helpers that map a single ``docker compose`` log line to a
progress fraction (0..1) and detect failure lines. The Docker Kurulum screen
feeds every streamed line through these so the status card's progress bar and
red-error state stay in sync with the live build/up output.

The runner stays unchanged — it already streams raw lines; this module holds the
(regex → fraction) table so it is unit-testable without any UI or subprocess.
"""

from __future__ import annotations

import re
from typing import Optional

# Ordered low→high so the caller can take a monotonic max() across the stream.
# Each entry: (compiled pattern, progress fraction reached when it appears).
_MARKERS = [
    (re.compile(r"\bPulling\b", re.I),                    0.10),  # pulling base images
    (re.compile(r"\bBuilding\b|^\s*#\d+\s+\[", re.I),     0.25),  # build started (buildkit step)
    (re.compile(r"\bexporting layers\b", re.I),           0.55),  # build export
    (re.compile(r"\bnaming to\b", re.I),                  0.65),  # image tagged
    (re.compile(r"\bCreating\b|\bCreated\b", re.I),       0.75),  # container create
    (re.compile(r"\bStarting\b|\bStarted\b", re.I),       0.88),  # container start
    (re.compile(r"\bWaiting\b", re.I),                    0.92),  # awaiting health
    (re.compile(r"\bHealthy\b|\(healthy\)", re.I),        1.00),  # done / healthy
]

# Conservative failure markers — avoid matching benign "0 errors" / "exit code 0".
_ERROR = re.compile(r"\bERROR\b|exit code [1-9]|\bfailed to\b|\bcannot\b", re.I)

# Benign lines that contain an error-ish word but are NOT failures. faz-win-56:
# the idempotent ``docker network create traefik_proxy`` prints
# "Error response from daemon: network with name traefik_proxy already exists"
# when the shared proxy network is already present — that must not turn the bar
# red. Checked BEFORE _ERROR so it always wins.
_IGNORE = re.compile(r"already exists|up to date|nothing to do", re.I)


def match_fraction(line: Optional[str]) -> Optional[float]:
    """Return the progress fraction for *line*, or ``None`` if it has no marker.

    Returns the first marker that matches (markers are ordered low→high). The
    caller should accumulate with ``max()`` so out-of-order lines never move the
    bar backwards.
    """
    if not line:
        return None
    for pattern, fraction in _MARKERS:
        if pattern.search(line):
            return fraction
    return None


def is_error(line: Optional[str]) -> bool:
    """Return ``True`` if *line* looks like a build/up failure.

    Benign idempotent lines (``_IGNORE``) are never treated as failures even when
    they contain an error-ish word.
    """
    if not line:
        return False
    if _IGNORE.search(line):
        return False
    return bool(_ERROR.search(line))
