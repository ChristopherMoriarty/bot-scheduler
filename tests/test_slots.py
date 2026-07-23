from datetime import date, datetime, time, timedelta
from decimal import Decimal
from unittest.mock import AsyncMock, MagicMock
from zoneinfo import ZoneInfo

import pytest

from app.core.settings import ScheduleSettings
from app.models.appointment import Appointment
from app.models.offer import Offer
from app.services.slots import SlotService, TimeInterval


TZ = ZoneInfo("Europe/Kyiv")
SCHEDULE = ScheduleSettings(
    day_start=time(10, 0),
    day_end=time(20, 0),
    slot_step_minutes=15,
    buffer_minutes=0,
    lead_time_minutes=60,
    horizon_days=14,
    workdays=[0, 1, 2, 3, 4, 5],
)


def _make_slot_service(
    *,
    appointments: list[Appointment] | None = None,
    offer_duration: int = 60,
) -> SlotService:
    appointment_repository = MagicMock()
    appointment_repository.list_between = AsyncMock(return_value=appointments or [])

    offer = Offer(name="Манікюр", price=Decimal("500"), duration_minutes=offer_duration)
    offer_service = MagicMock()
    offer_service.get_offer = AsyncMock(return_value=offer)

    return SlotService(
        appointment_repository=appointment_repository,
        offer_service=offer_service,
        schedule=SCHEDULE,
        timezone="Europe/Kyiv",
    )


def test_time_interval_overlaps() -> None:
    first = TimeInterval(
        start=datetime(2026, 7, 23, 10, 0, tzinfo=TZ),
        end=datetime(2026, 7, 23, 11, 0, tzinfo=TZ),
    )
    overlapping = TimeInterval(
        start=datetime(2026, 7, 23, 10, 30, tzinfo=TZ),
        end=datetime(2026, 7, 23, 11, 30, tzinfo=TZ),
    )
    adjacent = TimeInterval(
        start=datetime(2026, 7, 23, 11, 0, tzinfo=TZ),
        end=datetime(2026, 7, 23, 12, 0, tzinfo=TZ),
    )

    assert first.overlaps(overlapping) is True
    assert first.overlaps(adjacent) is False


@pytest.mark.asyncio
async def test_slots_respect_day_bounds_and_step() -> None:
    service = _make_slot_service(offer_duration=60)
    day = date(2026, 7, 24)
    now = datetime(2026, 7, 23, 9, 0, tzinfo=TZ)

    slots = await service.list_slots_for_day(day=day, offer_ids=[1], now=now)

    assert slots[0] == datetime(2026, 7, 24, 10, 0, tzinfo=TZ)
    assert slots[-1] == datetime(2026, 7, 24, 19, 0, tzinfo=TZ)
    assert all((slots[index] - slots[index - 1]) == timedelta(minutes=15) for index in range(1, len(slots)))
    assert all(slot + timedelta(minutes=60) <= datetime(2026, 7, 24, 20, 0, tzinfo=TZ) for slot in slots)


@pytest.mark.asyncio
async def test_busy_appointment_blocks_overlapping_slots() -> None:
    busy = Appointment(scheduled_at=datetime(2026, 7, 24, 12, 0, tzinfo=TZ))
    busy.offers = [
        Offer(name="Манікюр", price=Decimal("500"), duration_minutes=60),
    ]
    service = _make_slot_service(appointments=[busy], offer_duration=60)
    day = date(2026, 7, 24)
    now = datetime(2026, 7, 23, 9, 0, tzinfo=TZ)

    slots = await service.list_slots_for_day(day=day, offer_ids=[1], now=now)

    blocked = {
        datetime(2026, 7, 24, 11, 15, tzinfo=TZ),
        datetime(2026, 7, 24, 11, 30, tzinfo=TZ),
        datetime(2026, 7, 24, 11, 45, tzinfo=TZ),
        datetime(2026, 7, 24, 12, 0, tzinfo=TZ),
    }
    assert blocked.isdisjoint(slots)
    assert datetime(2026, 7, 24, 11, 0, tzinfo=TZ) in slots
    assert datetime(2026, 7, 24, 13, 0, tzinfo=TZ) in slots


@pytest.mark.asyncio
async def test_lead_time_hides_too_soon_slots() -> None:
    service = _make_slot_service(offer_duration=60)
    day = date(2026, 7, 24)
    now = datetime(2026, 7, 24, 10, 30, tzinfo=TZ)

    slots = await service.list_slots_for_day(day=day, offer_ids=[1], now=now)

    assert datetime(2026, 7, 24, 10, 0, tzinfo=TZ) not in slots
    assert datetime(2026, 7, 24, 11, 15, tzinfo=TZ) not in slots
    assert datetime(2026, 7, 24, 11, 30, tzinfo=TZ) in slots


@pytest.mark.asyncio
async def test_admin_free_days_horizon_and_pagination() -> None:
    busy = Appointment(scheduled_at=datetime(2026, 7, 24, 12, 0, tzinfo=TZ))
    busy.offers = [
        Offer(name="Манікюр", price=Decimal("500"), duration_minutes=60),
    ]
    service = _make_slot_service(appointments=[busy])
    now = datetime(2026, 7, 23, 9, 0, tzinfo=TZ)

    days, has_next = await service.list_admin_free_days(
        page=0,
        page_size=7,
        horizon_days=60,
        now=now,
    )
    assert has_next is True
    assert len(days) == 7
    assert all(item.day.weekday() != 6 for item in days)
    assert days[0].day == date(2026, 7, 23)

    friday = next(item for item in days if item.day == date(2026, 7, 24))
    assert datetime(2026, 7, 24, 12, 0, tzinfo=TZ) not in friday.slot_starts
    assert datetime(2026, 7, 24, 10, 0, tzinfo=TZ) in friday.slot_starts

    slots = await service.list_admin_free_slots_for_day(
        day=date(2026, 7, 24),
        horizon_days=60,
        now=now,
    )
    assert slots == list(friday.slot_starts)

    last_page, last_has_next = await service.list_admin_free_days(
        page=7,
        page_size=7,
        horizon_days=60,
        now=now,
    )
    assert last_has_next is False
    assert last_page
    assert last_page[-1].day <= date(2026, 7, 23) + timedelta(days=59)
