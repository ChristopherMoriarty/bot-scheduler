from collections.abc import AsyncGenerator
from datetime import date, datetime
from decimal import Decimal
from zoneinfo import ZoneInfo

import pytest
import pytest_asyncio
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine

from app.core.constants import ADMIN_MENU_APPOINTMENTS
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


def test_admin_menu_appointments_label() -> None:
    assert ADMIN_MENU_APPOINTMENTS == "📝 Записи"


@pytest.mark.asyncio
async def test_get_or_create_walk_in_without_phone(session: AsyncSession) -> None:
    user_service = get_user_service(session)

    user = await user_service.get_or_create_walk_in(
        name="Оля",
        phone=None,
        notes="Instagram @olya_nails",
    )
    await session.commit()

    assert user.name == "Оля"
    assert user.phone is None
    assert user.notes == "Instagram @olya_nails"
    assert user.telegram_id < 0


@pytest.mark.asyncio
async def test_parse_optional_phone_and_notes(session: AsyncSession) -> None:
    user_service = get_user_service(session)
    assert user_service.parse_optional_phone("-") is None
    assert user_service.parse_optional_phone("+380501112233") == "+380501112233"
    assert user_service.parse_optional_notes("-") is None
    assert user_service.parse_optional_notes("TG @client") == "TG @client"
    user_service = get_user_service(session)

    user = await user_service.get_or_create_by_phone(
        name="Оля",
        phone="+380501112233",
    )
    await session.commit()

    assert user.name == "Оля"
    assert user.phone == "+380501112233"
    assert user.telegram_id == -380501112233

    same = await user_service.get_or_create_by_phone(
        name="Олександра",
        phone="+380501112233",
    )
    assert same.id == user.id
    assert same.name == "Олександра"


@pytest.mark.asyncio
async def test_get_or_create_by_phone_reuses_telegram_user(
    session: AsyncSession,
) -> None:
    user_service = get_user_service(session)
    existing = await user_service.get_or_create_from_telegram(telegram_id=9001)
    await user_service.update_profile(
        existing,
        name="Марія",
        phone="+380671112233",
    )
    await session.commit()

    found = await user_service.get_or_create_by_phone(
        name="Марія К.",
        phone="+380671112233",
    )
    assert found.id == existing.id
    assert found.telegram_id == 9001
    assert found.name == "Марія К."


@pytest.mark.asyncio
async def test_admin_booking_creates_appointment(session: AsyncSession) -> None:
    user_service = get_user_service(session)
    offer_service = get_offer_service(session)
    appointment_service = get_appointment_service(session)

    offer = await offer_service.create_offer(
        name="Манікюр",
        price=Decimal("500"),
        duration_minutes=60,
    )
    user = await user_service.get_or_create_by_phone(
        name="Катя",
        phone="+380931112233",
    )
    appointment = await appointment_service.create_appointment(
        user_id=user.id,
        scheduled_at=datetime(2026, 7, 24, 11, 0, tzinfo=TZ),
        offers=[offer],
    )
    await session.commit()

    assert appointment.user_id == user.id
    listed = await appointment_service.list_for_day(day=appointment.scheduled_at.date())
    assert len(listed) == 1
    assert listed[0].user.name == "Катя"

    await appointment_service.delete_appointment(appointment_id=appointment.id)
    await session.commit()
    assert await appointment_service.list_for_day(day=date(2026, 7, 24)) == []


@pytest.mark.asyncio
async def test_list_schedule_days_only_with_appointments(session: AsyncSession) -> None:
    user_service = get_user_service(session)
    offer_service = get_offer_service(session)
    appointment_service = get_appointment_service(session)

    user = await user_service.get_or_create_from_telegram(telegram_id=9101)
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

    days, _ = await appointment_service.list_schedule_days(
        page=0,
        page_size=7,
        horizon_days=14,
        from_day=day,
        workdays=[0, 1, 2, 3, 4, 5],
        only_with_appointments=True,
    )
    assert days
    assert all(item.appointments_count > 0 for item in days)
    assert days[0].day == day
