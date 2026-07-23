from collections.abc import AsyncGenerator
from decimal import Decimal

import pytest
import pytest_asyncio
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine

from app.dependencies.services import get_offer_service
from app.exceptions.offer import InvalidOfferValueError, OfferNotFoundError
from app.models import Base
from app.services.offers.parsers import parse_offer_duration, parse_offer_price


@pytest_asyncio.fixture
async def session() -> AsyncGenerator[AsyncSession, None]:
    engine = create_async_engine("sqlite+aiosqlite:///:memory:")
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)

    session_factory = async_sessionmaker(engine, expire_on_commit=False)
    async with session_factory() as db_session:
        yield db_session

    await engine.dispose()


@pytest.mark.parametrize(
    ("raw", "expected"),
    [
        ("500", Decimal(500)),
        ("500.50", Decimal("500.50")),
        ("500,50", Decimal("500.50")),
    ],
)
def test_parse_offer_price_valid(raw: str, expected: Decimal) -> None:
    assert parse_offer_price(raw) == expected


@pytest.mark.parametrize("raw", ["0", "-10", "abc"])
def test_parse_offer_price_invalid(raw: str) -> None:
    with pytest.raises(InvalidOfferValueError):
        parse_offer_price(raw)


@pytest.mark.parametrize(
    ("raw", "expected"),
    [
        ("60", 60),
        ("1", 1),
    ],
)
def test_parse_offer_duration_valid(raw: str, expected: int) -> None:
    assert parse_offer_duration(raw) == expected


@pytest.mark.parametrize("raw", ["0", "-5", "abc"])
def test_parse_offer_duration_invalid(raw: str) -> None:
    with pytest.raises(InvalidOfferValueError):
        parse_offer_duration(raw)


@pytest.mark.asyncio
async def test_offer_service_create_list_delete(session: AsyncSession) -> None:
    offer_service = get_offer_service(session)

    offer = await offer_service.create_offer(
        name="Манікюр",
        price=Decimal("500.00"),
        duration_minutes=60,
    )
    await session.commit()

    offers = await offer_service.list_offers()
    assert len(offers) == 1
    assert offers[0].id == offer.id
    assert offers[0].name == "Манікюр"
    assert offers[0].is_extra is False

    await offer_service.delete_offer(offer.id)
    await session.commit()
    assert await offer_service.list_offers() == []

    with pytest.raises(OfferNotFoundError):
        await offer_service.delete_offer(offer.id)


@pytest.mark.asyncio
async def test_offer_service_filters_extra(session: AsyncSession) -> None:
    offer_service = get_offer_service(session)

    await offer_service.create_offer(
        name="Манікюр",
        price=Decimal("500"),
        duration_minutes=60,
        is_extra=False,
    )
    await offer_service.create_offer(
        name="Дизайн",
        price=Decimal("100"),
        duration_minutes=15,
        is_extra=True,
    )
    await session.commit()

    main_offers = await offer_service.list_main_offers()
    extra_offers = await offer_service.list_extra_offers()

    assert [offer.name for offer in main_offers] == ["Манікюр"]
    assert [offer.name for offer in extra_offers] == ["Дизайн"]
