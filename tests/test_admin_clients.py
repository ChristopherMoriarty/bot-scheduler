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
async def test_list_clients_with_appointment_counts(session: AsyncSession) -> None:
    user_service = get_user_service(session)
    offer_service = get_offer_service(session)
    appointment_service = get_appointment_service(session)

    first = await user_service.get_or_create_from_telegram(telegram_id=801)
    await user_service.update_profile(first, name="Анна", phone="+380501112233")
    second = await user_service.get_or_create_from_telegram(telegram_id=802)
    await user_service.update_profile(second, name="Богдан", phone="+380671112233")
    await user_service.get_or_create_from_telegram(telegram_id=803)  # incomplete

    offer = await offer_service.create_offer(
        name="Манікюр",
        price=Decimal("500"),
        duration_minutes=60,
    )
    await appointment_service.create_appointment(
        user_id=first.id,
        scheduled_at=datetime(2026, 7, 24, 11, 0, tzinfo=TZ),
        offers=[offer],
    )
    await appointment_service.create_appointment(
        user_id=first.id,
        scheduled_at=datetime(2026, 7, 25, 11, 0, tzinfo=TZ),
        offers=[offer],
    )
    await session.commit()

    clients, has_next = await user_service.list_clients(page=0, page_size=10)
    assert has_next is False
    assert len(clients) == 2
    assert clients[0].user.name == "Анна"
    assert clients[0].appointments_count == 2
    assert clients[1].user.name == "Богдан"
    assert clients[1].appointments_count == 0
    assert "2 записи" in user_service.format_client_button(clients[0])


@pytest.mark.asyncio
async def test_format_admin_client_details(session: AsyncSession) -> None:
    user_service = get_user_service(session)
    offer_service = get_offer_service(session)
    appointment_service = get_appointment_service(session)

    user = await user_service.get_or_create_from_telegram(
        telegram_id=810,
        username="anna_nails",
    )
    await user_service.update_profile(user, name="Анна", phone="+380501112233")
    offer = await offer_service.create_offer(
        name="Манікюр",
        price=Decimal("500"),
        duration_minutes=60,
    )
    await appointment_service.create_appointment(
        user_id=user.id,
        scheduled_at=datetime(2026, 5, 10, 11, 0, tzinfo=TZ),
        offers=[offer],
    )
    await appointment_service.create_appointment(
        user_id=user.id,
        scheduled_at=datetime(2026, 8, 1, 12, 0, tzinfo=TZ),
        offers=[offer],
    )
    await session.commit()

    appointments = await appointment_service.list_for_user(user_id=user.id)
    text = appointment_service.format_admin_client_details(
        user,
        appointments,
        now=datetime(2026, 7, 20, 12, 0, tzinfo=TZ),
    )
    assert "Анна" in text
    assert "+380501112233" in text
    assert "@anna_nails" in text
    assert "2 записи" in text
    assert "10.05.2026" in text
    assert "01.08.2026" in text
    assert "500 грн" in text


@pytest.mark.asyncio
async def test_delete_user_cascades_appointments(session: AsyncSession) -> None:
    user_service = get_user_service(session)
    offer_service = get_offer_service(session)
    appointment_service = get_appointment_service(session)

    user = await user_service.get_or_create_from_telegram(telegram_id=820)
    await user_service.update_profile(user, name="Катя", phone="+380931112233")
    offer = await offer_service.create_offer(
        name="Манікюр",
        price=Decimal("500"),
        duration_minutes=60,
    )
    await appointment_service.create_appointment(
        user_id=user.id,
        scheduled_at=datetime(2026, 7, 24, 11, 0, tzinfo=TZ),
        offers=[offer],
    )
    await session.commit()

    await user_service.delete_user(user_id=user.id)
    await session.commit()

    clients, _ = await user_service.list_clients(page=0, page_size=10)
    assert clients == []
    assert await appointment_service.list_for_user(user_id=user.id) == []


@pytest.mark.asyncio
async def test_delete_user_blocks_protected_admin(session: AsyncSession) -> None:
    from app.exceptions.user import UserDeleteForbiddenError

    user_service = get_user_service(session)
    user = await user_service.get_or_create_from_telegram(telegram_id=7270218778)
    await user_service.update_profile(user, name="Admin", phone="+380501112233")
    await session.commit()

    with pytest.raises(UserDeleteForbiddenError):
        await user_service.delete_user(
            user_id=user.id,
            protected_telegram_ids=[7270218778],
        )
