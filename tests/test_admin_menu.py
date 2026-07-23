from collections.abc import AsyncGenerator
from datetime import datetime
from decimal import Decimal
from zoneinfo import ZoneInfo

import pytest
import pytest_asyncio
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine

from app.dependencies.services import get_appointment_service, get_offer_service, get_user_service
from app.models import Base
from app.utils.admin_greeting import build_admin_menu_greeting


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


def test_admin_menu_greeting_includes_count() -> None:
    text = build_admin_menu_greeting(
        today_count=3,
        now=datetime(2026, 7, 24, 10, 0, tzinfo=TZ),
    )
    assert "Доброго ранку" in text
    assert "Сьогодні записів:" in text
    assert "<b>3</b>" in text


@pytest.mark.asyncio
async def test_count_for_day(session: AsyncSession) -> None:
    user_service = get_user_service(session)
    offer_service = get_offer_service(session)
    appointment_service = get_appointment_service(session)

    user = await user_service.get_or_create_from_telegram(telegram_id=501)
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
    await appointment_service.create_appointment(
        user_id=user.id,
        scheduled_at=datetime(2026, 7, 25, 11, 0, tzinfo=TZ),
        offers=[offer],
    )
    await session.commit()

    assert await appointment_service.count_for_day(day=datetime(2026, 7, 24, tzinfo=TZ).date()) == 1
    assert await appointment_service.count_for_day(day=datetime(2026, 7, 25, tzinfo=TZ).date()) == 1
    assert await appointment_service.count_for_day(day=datetime(2026, 7, 26, tzinfo=TZ).date()) == 0
