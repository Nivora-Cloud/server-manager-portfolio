"""desktop_app.core.sizefmt — human-readable byte-size formatting (faz-win-252)

Shared size helpers for the Docker Disk Cleanup screen (and anywhere else that
shows byte counts). The repo had no shared byte formatter — only a private
``_mb_to_gb`` inside ``vm_resources_dialog.py`` — so every size string was
hand-rolled. This module centralises it.

Two directions:

* :func:`human_bytes` — an integer byte count → a short human string
  (``"1.2 GB"``). Base-1000 (kB/MB/GB/TB) by default to MATCH what
  ``docker system df`` prints; pass ``binary=True`` for IEC (KiB/MiB/GiB).
* :func:`parse_size` — a Docker human size string (``"1.234GB"``, ``"0B"``,
  ``"56.7kB"``, or a ``ps -s`` field like ``"0B (virtual 1.23GB)"``) → an
  integer byte count, so the UI can SORT rows by real bytes instead of by the
  misleading lexicographic order of the display strings.

Pure functions, stdlib-only, never raise on bad input (return ``0`` / ``""``).
"""

from __future__ import annotations

import re

#: Base-1000 units, matching Docker's go-units ``HumanSize`` (what ``docker
#: system df`` / ``docker images`` display: kB, MB, GB, TB — not KiB/MiB).
_SI_UNITS = ("B", "kB", "MB", "GB", "TB", "PB")
#: Base-1024 (IEC) units for callers that want true binary sizes.
_IEC_UNITS = ("B", "KiB", "MiB", "GiB", "TiB", "PiB")

#: Multiplier for each unit token Docker may emit. Both the SI (kB) and the
#: colloquial/IEC (KB, KiB) spellings map to a base so :func:`parse_size` is
#: forgiving of whichever variant a docker version prints. Docker's HumanSize
#: uses base-1000, so we decode kB/MB/GB as powers of 1000 (the dominant case);
#: an explicit ``*iB`` suffix is decoded as base-1024.
_UNIT_TO_BYTES = {
    "b": 1,
    "kb": 1000, "mb": 1000 ** 2, "gb": 1000 ** 3, "tb": 1000 ** 4, "pb": 1000 ** 5,
    "kib": 1024, "mib": 1024 ** 2, "gib": 1024 ** 3, "tib": 1024 ** 4, "pib": 1024 ** 5,
}

#: The leading ``<number><unit>`` of a docker size string. Tolerates a space
#: (``"1.2 GB"``) and a bare number (bytes). Anchored at the start so a
#: ``ps -s`` value like ``"12.3MB (virtual 1.2GB)"`` yields the REAL (writable)
#: size, not the virtual one.
_SIZE_RE = re.compile(r"^\s*([0-9]+(?:\.[0-9]+)?)\s*([a-zA-Z]{0,3})")


def human_bytes(num_bytes, binary: bool = False, decimals: int = 1) -> str:
    """Return *num_bytes* as a short human string, e.g. ``"1.2 GB"``.

    Parameters
    ----------
    num_bytes:
        An integer/float byte count. ``None``/negative/non-numeric → ``"0 B"``.
    binary:
        ``False`` (default) → base-1000 SI units (kB/MB/GB), matching what
        ``docker system df`` prints. ``True`` → base-1024 IEC (KiB/MiB/GiB).
    decimals:
        Fraction digits for units above bytes (bytes are always integer).
    """
    try:
        n = float(num_bytes)
    except (TypeError, ValueError):
        return "0 B"
    if n < 0 or n != n:  # negative or NaN
        return "0 B"
    base = 1024 if binary else 1000
    units = _IEC_UNITS if binary else _SI_UNITS
    if n < base:
        return f"{int(n)} B"
    value = n
    for unit in units[1:]:
        value /= base
        if value < base:
            return f"{value:.{decimals}f} {unit}"
    # Larger than the biggest unit we name — clamp to the last (PB/PiB).
    return f"{value:.{decimals}f} {units[-1]}"


def parse_size(size_str) -> int:
    """Parse a Docker human size string into an integer byte count.

    Handles ``"1.234GB"``, ``"0B"``, ``"56.7 kB"``, ``"1.5MiB"``, a bare number
    (bytes), and the ``docker ps -s`` composite ``"12.3MB (virtual 1.2GB)"``
    (returns the leading/real size, not the virtual one). Returns ``0`` for
    empty/unparseable input — never raises. Base-1000 for kB/MB/GB (Docker's
    default), base-1024 for explicit ``*iB`` units.
    """
    if not size_str:
        return 0
    if isinstance(size_str, (int, float)):
        return max(0, int(size_str))
    m = _SIZE_RE.match(str(size_str))
    if not m:
        return 0
    try:
        value = float(m.group(1))
    except ValueError:
        return 0
    unit = (m.group(2) or "b").lower()
    mult = _UNIT_TO_BYTES.get(unit)
    if mult is None:
        # An unrecognised suffix (e.g. a stray letter) → treat the number as bytes.
        mult = 1
    return max(0, int(value * mult))
