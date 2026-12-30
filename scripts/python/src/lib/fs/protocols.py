"""Injectable clock protocol and system clock adapter for deterministic scripts."""

from __future__ import annotations

import time
from datetime import UTC, datetime
from typing import Protocol


class Clock(Protocol):
    """Protocol providing timezone-aware UTC timestamps and millisecond epochs."""

    def now_utc(self) -> datetime:
        """Return the current timezone-aware UTC datetime."""
        ...

    def now_epoch_ms(self) -> int:
        """Return the current UTC Unix timestamp in whole milliseconds."""
        ...


class SystemClock:
    """Production clock implementation backed by wall-clock UTC time."""

    def now_utc(self) -> datetime:
        """Return the current timezone-aware UTC datetime."""
        return datetime.now(UTC)

    def now_epoch_ms(self) -> int:
        """Return the current UTC Unix timestamp in whole milliseconds."""
        return time.time_ns() // 1_000_000
