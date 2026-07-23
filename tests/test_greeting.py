from datetime import datetime
from zoneinfo import ZoneInfo

import pytest

from app.utils.greeting import (
    DAY_PERIOD_GREETING,
    NEW_USER_GREETING_BODY,
    RETURNING_USER_GREETING_BODY,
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
def test_build_new_user_greeting_by_hour(hour: int, period: DayPeriod) -> None:
    now = datetime(2026, 7, 23, hour, 0, tzinfo=KYIV)
    greeting = build_start_greeting(is_new_user=True, now=now)

    assert greeting == f"{DAY_PERIOD_GREETING[period]}, {NEW_USER_GREETING_BODY}"


@pytest.mark.parametrize(
    ("hour", "period"),
    [
        (8, DayPeriod.MORNING),
        (14, DayPeriod.DAY),
        (19, DayPeriod.EVENING),
        (1, DayPeriod.NIGHT),
    ],
)
def test_build_returning_user_greeting_by_hour(hour: int, period: DayPeriod) -> None:
    now = datetime(2026, 7, 23, hour, 0, tzinfo=KYIV)
    greeting = build_start_greeting(is_new_user=False, now=now)

    assert greeting == f"{DAY_PERIOD_GREETING[period]}, {RETURNING_USER_GREETING_BODY}"


def test_build_greeting_with_name() -> None:
    now = datetime(2026, 7, 23, 14, 0, tzinfo=KYIV)
    greeting = build_start_greeting(is_new_user=False, name="Оля", now=now)

    assert greeting == (f"{DAY_PERIOD_GREETING[DayPeriod.DAY]}, Оля! {RETURNING_USER_GREETING_BODY}")


def test_build_greeting_ignores_blank_name() -> None:
    now = datetime(2026, 7, 23, 14, 0, tzinfo=KYIV)
    greeting = build_start_greeting(is_new_user=True, name="   ", now=now)

    assert greeting == f"{DAY_PERIOD_GREETING[DayPeriod.DAY]}, {NEW_USER_GREETING_BODY}"


def test_build_start_greeting_naive_datetime_uses_scheduler_timezone() -> None:
    now = datetime(2026, 7, 23, 8, 0)
    greeting = build_start_greeting(is_new_user=True, now=now)

    assert greeting.startswith(DAY_PERIOD_GREETING[DayPeriod.MORNING])
