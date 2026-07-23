from collections.abc import AsyncGenerator
from datetime import datetime, timedelta
from decimal import Decimal
from unittest.mock import AsyncMock
from zoneinfo import ZoneInfo

import pytest
import pytest_asyncio
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine

from app.dependencies.services import get_appointment_service, get_offer_service, get_user_service
from app.models import Base
from app.models.appointment import Appointment
from app.models.offer import Offer
from app.models.user import User
from app.services.notifications import ClientNotifyService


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
async def test_client_reminder_formats_and_sends() -> None:
    bot = AsyncMock()
    bot.send_message = AsyncMock()
    service = ClientNotifyService(
        bot=bot,
        timezone="Europe/Kyiv",
        buffer_minutes=0,
    )

    user = User(
        id=1,
        telegram_id=999,
        username="client",
        name="Оля",
        phone="+380501112233",
    )
    offer = Offer(
        id=1,
        name="Манікюр",
        price=Decimal("500"),
        duration_minutes=60,
        is_extra=False,
    )
    appointment = Appointment(
        id=7,
        user_id=1,
        scheduled_at=datetime(2026, 7, 25, 11, 0, tzinfo=TZ),
        offers=[offer],
    )

    text = service.format_reminder_message(appointment=appointment, user=user)
    assert "Нагадування про запис" in text
    assert "Оля" in text
    assert "25.07.2026 11:00" in text
    assert "Манікюр" in text

    assert await service.notify_reminder(appointment=appointment, user=user) is True
    bot.send_message.assert_awaited_once_with(999, text)


@pytest.mark.asyncio
async def test_client_reminder_skips_offline_users() -> None:
    bot = AsyncMock()
    bot.send_message = AsyncMock()
    service = ClientNotifyService(
        bot=bot,
        timezone="Europe/Kyiv",
        buffer_minutes=0,
    )
    user = User(id=1, telegram_id=-380501112233, name="Офлайн", phone="+380501112233")
    appointment = Appointment(
        id=1,
        user_id=1,
        scheduled_at=datetime(2026, 7, 25, 11, 0, tzinfo=TZ),
        offers=[],
    )
    assert await service.notify_reminder(appointment=appointment, user=user) is False
    bot.send_message.assert_not_awaited()


@pytest.mark.asyncio
async def test_list_due_for_reminder_and_mark_sent(session: AsyncSession) -> None:
    user_service = get_user_service(session)
    offer_service = get_offer_service(session)
    appointment_service = get_appointment_service(session)

    user = await user_service.get_or_create_from_telegram(telegram_id=501)
    await user_service.update_profile(user, name="Оля", phone="+380501112233")
    offline = await user_service.get_or_create_by_phone(
        name="Walk-in",
        phone="+380671112233",
    )
    offer = await offer_service.create_offer(
        name="Манікюр",
        price=Decimal("500"),
        duration_minutes=60,
    )

    now = datetime(2026, 7, 24, 12, 0, tzinfo=TZ)
    due = await appointment_service.create_appointment(
        user_id=user.id,
        scheduled_at=now + timedelta(hours=20),
        offers=[offer],
    )
    await appointment_service.create_appointment(
        user_id=user.id,
        scheduled_at=now + timedelta(hours=30),
        offers=[offer],
    )
    await appointment_service.create_appointment(
        user_id=offline.id,
        scheduled_at=now + timedelta(hours=10),
        offers=[offer],
    )
    await session.commit()

    found = await appointment_service.list_due_for_reminder(now=now, hours_before=24)
    assert [item.id for item in found] == [due.id]

    await appointment_service.mark_reminder_sent(due, sent_at=now)
    await session.commit()

    found_again = await appointment_service.list_due_for_reminder(
        now=now,
        hours_before=24,
    )
    assert found_again == []


@pytest.mark.asyncio
async def test_reschedule_clears_reminder_flag(session: AsyncSession) -> None:
    user_service = get_user_service(session)
    offer_service = get_offer_service(session)
    appointment_service = get_appointment_service(session)

    user = await user_service.get_or_create_from_telegram(telegram_id=502)
    await user_service.update_profile(user, name="Оля", phone="+380501112233")
    offer = await offer_service.create_offer(
        name="Манікюр",
        price=Decimal("500"),
        duration_minutes=60,
    )
    now = datetime(2026, 7, 24, 12, 0, tzinfo=TZ)
    appointment = await appointment_service.create_appointment(
        user_id=user.id,
        scheduled_at=now + timedelta(hours=20),
        offers=[offer],
    )
    await appointment_service.mark_reminder_sent(appointment, sent_at=now)
    await session.commit()

    updated = await appointment_service.reschedule(
        appointment_id=appointment.id,
        user_id=user.id,
        scheduled_at=now + timedelta(hours=40),
    )
    assert updated.reminder_sent_at is None
