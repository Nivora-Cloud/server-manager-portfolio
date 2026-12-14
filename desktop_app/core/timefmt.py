"""
desktop_app.core.timefmt — timestamp formatting honouring the timezone setting  (Faz 3)

A tiny helper so timestamps can be displayed in either the machine's local time
or UTC, driven by ``SettingsModel.timezone`` ("local" | "utc").  Connects the
previously-decorative Timezone setting to actual output.
"""

from __future__ import annotations

from datetime import datetime, timezone as _tz
from typing import Optional, Union

_DEFAULT_FMT = "%Y-%m-%d %H:%M"


def format_timestamp(
    value: Optional[Union[str, datetime]],
    tz_mode: str = "local",
    fmt: str = _DEFAULT_FMT,
) -> str:
    """Format *value* (ISO string or datetime) per *tz_mode* ("local"|"utc").

    Returns an empty string for falsy input and falls back to the raw string if
    parsing fails, so it is always safe to call from UI code.
    """
    if not value:
        return ""
    dt: Optional[datetime]
    if isinstance(value, datetime):
        dt = value
    else:
        try:
            dt = datetime.fromisoformat(str(value))
        except (ValueError, TypeError):
            return str(value)

    try:
        if (tz_mode or "local").lower() == "utc":
            # Interpret naive datetimes as local, then convert to UTC.
            if dt.tzinfo is None:
                dt = dt.astimezone()  # attach local tz
            dt = dt.astimezone(_tz.utc)
        else:
            if dt.tzinfo is not None:
                dt = dt.astimezone()  # to local
        return dt.strftime(fmt)
    except Exception:
        return str(value)
