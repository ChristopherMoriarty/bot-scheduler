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
async def test_finance_overview_past_only_and_by_periods(session: AsyncSession) -> None:
    user_service = get_user_service(session)
    offer_service = get_offer_service(session)
    appointment_service = get_appointment_service(session)

    user = await user_service.get_or_create_from_telegram(telegram_id=9201)
    manicure = await offer_service.create_offer(
        name="Манікюр",
        price=Decimal("500"),
        duration_minutes=60,
    )
    design = await offer_service.create_offer(
        name="Дизайн",
        price=Decimal("150"),
        duration_minutes=15,
        is_extra=True,
    )

    await appointment_service.create_appointment(
        user_id=user.id,
        scheduled_at=datetime(2025, 11, 10, 11, 0, tzinfo=TZ),
        offers=[manicure],
    )
    await appointment_service.create_appointment(
        user_id=user.id,
        scheduled_at=datetime(2026, 2, 5, 12, 0, tzinfo=TZ),
        offers=[manicure, design],
    )
    await appointment_service.create_appointment(
        user_id=user.id,
        scheduled_at=datetime(2026, 7, 24, 15, 0, tzinfo=TZ),
        offers=[manicure],
    )
    await session.commit()

    now = datetime(2026, 7, 20, 12, 0, tzinfo=TZ)
    total, years = await appointment_service.get_finance_overview(now=now)
    assert total == Decimal("1150")
    assert [item.year for item in years] == [2026, 2025]
    assert years[0].total == Decimal("650")
    assert years[1].total == Decimal("500")

    year_total, months = await appointment_service.list_finance_months(
        year=2026,
        now=now,
    )
    assert year_total == Decimal("650")
    assert [(item.month, item.total) for item in months] == [(2, Decimal("650"))]

    month_total = await appointment_service.get_finance_month_total(
        year=2026,
        month=2,
        now=now,
    )
    assert month_total == Decimal("650")
    assert appointment_service.format_money(Decimal("650.00")) == "650"
    assert appointment_service.format_finance_month_name(2) == "Лютий"
