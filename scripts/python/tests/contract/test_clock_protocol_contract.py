"""Contract tests ensuring FakeClock and SystemClock satisfy lib.fs.Clock."""

from __future__ import annotations

from datetime import UTC, datetime, timedelta
from typing import TYPE_CHECKING

import pytest

from lib.fs import SystemClock
from tests.fakes.clock import FakeClock

if TYPE_CHECKING:
    from collections.abc import Callable

    from lib.fs import Clock

pytestmark = pytest.mark.contract


@pytest.mark.parametrize(
    "factory",
    [
        pytest.param(SystemClock, id="system-clock"),
        pytest.param(FakeClock, id="fake-clock"),
    ],
)
def test_clock_provides_utc_aware_datetime_and_aligned_epoch_ms(
    factory: Callable[[], Clock],
) -> None:
    clock: Clock = factory()

    dt_value = clock.now_utc()
    epoch_ms = clock.now_epoch_ms()

    assert isinstance(dt_value, datetime)
    assert dt_value.tzinfo == UTC
    assert dt_value.utcoffset() == timedelta(0)
    assert isinstance(epoch_ms, int)
    assert not isinstance(epoch_ms, bool)
    assert abs(epoch_ms - int(dt_value.timestamp() * 1000)) < 5_000


@pytest.mark.parametrize(
    "factory",
    [
        pytest.param(SystemClock, id="system-clock"),
        pytest.param(FakeClock, id="fake-clock"),
    ],
)
def test_clock_readings_are_monotonic(
    factory: Callable[[], Clock],
) -> None:
    clock: Clock = factory()

    first_dt = clock.now_utc()
    first_ms = clock.now_epoch_ms()
    second_dt = clock.now_utc()
    second_ms = clock.now_epoch_ms()

    assert first_dt <= second_dt
    assert first_ms <= second_ms


def test_fake_clock_exact_alignment_and_advance_semantics() -> None:
    base_ms = 1_767_000_000_123
    clock = FakeClock(epoch_ms=base_ms)

    assert clock.now_epoch_ms() == base_ms
    assert clock.now_utc() == datetime.fromtimestamp(base_ms / 1000.0, tz=UTC)

    clock.advance(seconds=12, milliseconds=345)

    expected_ms = base_ms + 12_345
    assert clock.now_epoch_ms() == expected_ms
    assert clock.now_utc() == datetime.fromtimestamp(expected_ms / 1000.0, tz=UTC)
