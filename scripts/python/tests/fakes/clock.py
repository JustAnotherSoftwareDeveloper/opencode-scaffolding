"""Deterministic in-memory Clock fake for unit and contract tests."""

from __future__ import annotations

from datetime import UTC, datetime, timedelta


class FakeClock:
    """Controllable clock implementing the lib.fs.Clock protocol."""

    def __init__(
        self,
        *,
        epoch_ms: int = 1_767_000_000_000,
    ) -> None:
        self._epoch_ms = epoch_ms

    def now_utc(self) -> datetime:
        return datetime.fromtimestamp(self._epoch_ms / 1000.0, tz=UTC)

    def now_epoch_ms(self) -> int:
        return self._epoch_ms

    def advance(self, *, milliseconds: int = 0, seconds: int = 0) -> None:
        delta = timedelta(seconds=seconds, milliseconds=milliseconds)
        self._epoch_ms += int(delta.total_seconds() * 1000)
