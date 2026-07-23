from collections.abc import AsyncGenerator
from datetime import date, datetime
from decimal import Decimal
from zoneinfo import ZoneInfo

import pytest
import pytest_asyncio
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine

from app.dependencies.services import (
    get_appointment_service,
    get_offer_service,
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
async def test_list_schedule_days_and_details(session: AsyncSession) -> None:
    user_service = get_user_service(session)
    offer_service = get_offer_service(session)
    appointment_service = get_appointment_service(session)

    user = await user_service.get_or_create_from_telegram(telegram_id=701)
    await user_service.update_profile(user, name="Оля", phone="+380501112233")
    offer = await offer_service.create_offer(
        name="Манікюр",
        price=Decimal("500"),
        duration_minutes=60,
    )
    day = date(2026, 7, 24)
    await appointment_service.create_appointment(
        user_id=user.id,
        scheduled_at=datetime(2026, 7, 24, 11, 0, tzinfo=TZ),
        offers=[offer],
    )
    await session.commit()

    days, has_next = await appointment_service.list_schedule_days(
        page=0,
        page_size=7,
        horizon_days=14,
        from_day=day,
        workdays=[0, 1, 2, 3, 4, 5],
    )
    assert has_next is True
    assert days[0].day == day
    assert days[0].appointments_count == 1
    assert all(item.day.weekday() != 6 for item in days)
    assert appointment_service.format_appointments_count(1) == "1 запис"
    assert appointment_service.format_appointments_count(3) == "3 записи"
    assert appointment_service.format_appointments_count(5) == "5 записів"

    appointments = await appointment_service.list_for_day(day=day)
    assert len(appointments) == 1
    details = appointment_service.format_admin_details(appointments[0])
    assert "Оля" in details
    assert "Манікюр" in details
