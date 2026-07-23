from collections.abc import AsyncGenerator
from datetime import datetime
from decimal import Decimal
from zoneinfo import ZoneInfo

import pytest
import pytest_asyncio
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine

from app.dependencies.services import (
    get_appointment_service,
    get_offer_service,
    get_slot_service,
    get_user_service,
)
from app.models import Base


TZ = ZoneInfo("Europe/Kyiv")


@pytest_asyncio.fixture
async def session() -> AsyncGenerator[AsyncSession, None]:
    engine = create_async_engine("sqlite+aiosqlite:///:memory:")
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)

    session_factory = async_sessionmaker(engine, expire_on_commit=False)
    async with session_factory() as db_session:
        yield db_session

    await engine.dispose()


@pytest.mark.asyncio
async def test_change_offers_fit_keeps_slot(session: AsyncSession) -> None:
    user_service = get_user_service(session)
    offer_service = get_offer_service(session)
    appointment_service = get_appointment_service(session)
    slot_service = get_slot_service(session)

    user = await user_service.get_or_create_from_telegram(telegram_id=3011)
    manicure = await offer_service.create_offer(
        name="Манікюр",
        price=Decimal("500"),
        duration_minutes=60,
        is_extra=False,
    )
    design = await offer_service.create_offer(
        name="Дизайн",
        price=Decimal("100"),
        duration_minutes=15,
        is_extra=True,
    )
    slot_at = datetime(2026, 7, 24, 11, 0, tzinfo=TZ)
    appointment = await appointment_service.create_appointment(
        user_id=user.id,
        scheduled_at=slot_at,
        offers=[manicure],
    )
    await session.commit()

    fits = await slot_service.is_slot_available(
        slot_at=slot_at,
        offer_ids=[manicure.id, design.id],
        exclude_appointment_id=appointment.id,
        now=datetime(2026, 7, 23, 9, 0, tzinfo=TZ),
    )
    assert fits is True

    updated = await appointment_service.update_offers(
        appointment_id=appointment.id,
        user_id=user.id,
        offers=[manicure, design],
    )
    await session.commit()
    assert {offer.id for offer in updated.offers} == {manicure.id, design.id}
    assert updated.scheduled_at.replace(tzinfo=None) == slot_at.replace(tzinfo=None)


@pytest.mark.asyncio
async def test_change_offers_conflict_requires_reschedule(session: AsyncSession) -> None:
    user_service = get_user_service(session)
    offer_service = get_offer_service(session)
    appointment_service = get_appointment_service(session)
    slot_service = get_slot_service(session)

    user = await user_service.get_or_create_from_telegram(telegram_id=301)
    other = await user_service.get_or_create_from_telegram(telegram_id=302)
    manicure = await offer_service.create_offer(
        name="Манікюр",
        price=Decimal("500"),
        duration_minutes=60,
        is_extra=False,
    )
    long_extra = await offer_service.create_offer(
        name="Довгий догляд",
        price=Decimal("300"),
        duration_minutes=90,
        is_extra=True,
    )

    first_slot = datetime(2026, 7, 24, 11, 0, tzinfo=TZ)
    blocking_slot = datetime(2026, 7, 24, 12, 30, tzinfo=TZ)
    appointment = await appointment_service.create_appointment(
        user_id=user.id,
        scheduled_at=first_slot,
        offers=[manicure],
    )
    await appointment_service.create_appointment(
        user_id=other.id,
        scheduled_at=blocking_slot,
        offers=[manicure],
    )
    await session.commit()

    # 60+90=150 min from 11:00 overlaps blocking 12:30
    fits = await slot_service.is_slot_available(
        slot_at=first_slot,
        offer_ids=[manicure.id, long_extra.id],
        exclude_appointment_id=appointment.id,
        now=datetime(2026, 7, 23, 9, 0, tzinfo=TZ),
    )
    assert fits is False

    free_slots = await slot_service.list_slots_for_day(
        day=first_slot.date(),
        offer_ids=[manicure.id, long_extra.id],
        exclude_appointment_id=appointment.id,
        now=datetime(2026, 7, 23, 9, 0, tzinfo=TZ),
    )
    assert free_slots
    assert first_slot not in free_slots
