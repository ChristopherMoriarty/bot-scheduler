from datetime import datetime
from zoneinfo import ZoneInfo

import pytest

from app.utils.greeting import (
    DAY_PERIOD_GREETING,
    START_GREETING_BODY,
    DayPeriod,
    build_start_greeting,
    resolve_day_period,
)

KYIV = ZoneInfo("Europe/Kyiv")


@pytest.mark.parametrize(
    ("hour", "expected"),
    [
        (5, DayPeriod.MORNING),
        (8, DayPeriod.MORNING),
        (11, DayPeriod.MORNING),
        (12, DayPeriod.DAY),
        (14, DayPeriod.DAY),
        (16, DayPeriod.DAY),
        (17, DayPeriod.EVENING),
        (19, DayPeriod.EVENING),
        (22, DayPeriod.EVENING),
        (23, DayPeriod.NIGHT),
        (0, DayPeriod.NIGHT),
        (1, DayPeriod.NIGHT),
        (4, DayPeriod.NIGHT),
    ],
)
def test_resolve_day_period(hour: int, expected: DayPeriod) -> None:
    assert resolve_day_period(hour) == expected


@pytest.mark.parametrize(
    ("hour", "period"),
    [
        (8, DayPeriod.MORNING),
        (14, DayPeriod.DAY),
        (19, DayPeriod.EVENING),
        (1, DayPeriod.NIGHT),
    ],
)
def test_build_start_greeting_by_hour(hour: int, period: DayPeriod) -> None:
    now = datetime(2026, 7, 23, hour, 0, tzinfo=KYIV)
    greeting = build_start_greeting(now=now)

    assert greeting == f"{DAY_PERIOD_GREETING[period]}, {START_GREETING_BODY}"
    assert greeting.startswith(DAY_PERIOD_GREETING[period])
    assert START_GREETING_BODY in greeting


def test_build_start_greeting_naive_datetime_uses_scheduler_timezone() -> None:
    now = datetime(2026, 7, 23, 8, 0)
    greeting = build_start_greeting(now=now)

    assert greeting.startswith(DAY_PERIOD_GREETING[DayPeriod.MORNING])
