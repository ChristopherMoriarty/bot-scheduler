from collections.abc import AsyncGenerator
from decimal import Decimal
from datetime import datetime
from unittest.mock import MagicMock
from zoneinfo import ZoneInfo

import pytest
import pytest_asyncio
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine

from app.core.constants import USER_NAME_MAX_LENGTH
from app.dependencies.services import (
    get_appointment_service,
    get_questionnaire_service,
    get_user_service,
)
from app.exceptions.user import InvalidUserValueError
from app.models import Base
from app.models.user import User
from app.services.questionnaire import QuestionnaireService
from app.services.users import UserService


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
async def test_user_get_or_create_and_needs_questionnaire(session: AsyncSession) -> None:
    user_service = get_user_service(session)

    created = await user_service.get_or_create_from_telegram(
        telegram_id=1001,
        username="valeria_client",
    )
    await session.commit()

    assert created.telegram_id == 1001
    assert user_service.needs_questionnaire(created) is True

    same = await user_service.get_or_create_from_telegram(telegram_id=1001)
    assert same.id == created.id

    created.name = "Оля"
    created.phone = "+380501112233"
    await session.commit()

    completed = await session.get(User, created.id)
    assert completed is not None
    assert user_service.needs_questionnaire(completed) is False


@pytest.mark.asyncio
async def test_questionnaire_lists_only_main_offers(session: AsyncSession) -> None:
    questionnaire_service = get_questionnaire_service(session)
    offer_service = questionnaire_service.offer_service

    assert await questionnaire_service.list_available_offers() == []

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

    offers = await questionnaire_service.list_available_offers()
    assert len(offers) == 1
    assert offers[0].name == "Манікюр"
    assert offers[0].is_extra is False

    extra_offers = await questionnaire_service.list_available_extra_offers()
    assert len(extra_offers) == 1
    assert extra_offers[0].name == "Дизайн"
    assert extra_offers[0].is_extra is True


def test_questionnaire_toggle_selection() -> None:
    questionnaire_service = QuestionnaireService(offer_service=MagicMock())

    assert questionnaire_service.toggle_selected_id([], 1) == [1]
    assert questionnaire_service.toggle_selected_id([1, 2], 1) == [2]
    assert questionnaire_service.toggle_selected_id([2], 3) == [2, 3]


def test_user_parse_name() -> None:
    user_service = UserService(repository=MagicMock())

    assert user_service.parse_name("  Оля  ") == "Оля"

    with pytest.raises(InvalidUserValueError):
        user_service.parse_name("   ")

    with pytest.raises(InvalidUserValueError):
        user_service.parse_name("x" * (USER_NAME_MAX_LENGTH + 1))


def test_user_parse_phone() -> None:
    user_service = UserService(repository=MagicMock())

    assert user_service.parse_phone("+380501112233") == "+380501112233"
    assert user_service.parse_phone("050 111 22 33") == "+380501112233"
    assert user_service.parse_phone("380501112233") == "+380501112233"

    with pytest.raises(InvalidUserValueError):
        user_service.parse_phone("12345")


@pytest.mark.asyncio
async def test_questionnaire_confirmation_and_booking(session: AsyncSession) -> None:
    questionnaire_service = get_questionnaire_service(session)
    user_service = get_user_service(session)
    appointment_service = get_appointment_service(session)
    offer_service = questionnaire_service.offer_service

    main = await offer_service.create_offer(
        name="Манікюр",
        price=Decimal("500"),
        duration_minutes=60,
        is_extra=False,
    )
    extra = await offer_service.create_offer(
        name="Дизайн",
        price=Decimal("100"),
        duration_minutes=15,
        is_extra=True,
    )
    user = await user_service.get_or_create_from_telegram(telegram_id=2002)
    await session.commit()

    slot_at = datetime(2026, 7, 24, 11, 0, tzinfo=ZoneInfo("Europe/Kyiv"))
    summary = await questionnaire_service.format_confirmation_summary(
        name="Оля",
        phone="+380501112233",
        slot_at=slot_at,
        duration_minutes=75,
        main_offer_ids=[main.id],
        extra_offer_ids=[extra.id],
        timezone="Europe/Kyiv",
    )
    assert "Оля" in summary
    assert "+380501112233" in summary
    assert "Манікюр" in summary
    assert "Дизайн" in summary
    assert "Все вірно?" in summary
    assert "пізніше в меню" in summary

    await user_service.update_profile(user, name="Оля", phone="+380501112233")
    appointment = await appointment_service.create_appointment(
        user_id=user.id,
        scheduled_at=slot_at,
        offers=[main, extra],
    )
    await session.commit()

    assert appointment.user_id == user.id
    assert appointment.scheduled_at.replace(tzinfo=None) == slot_at.replace(tzinfo=None)
    assert {offer.id for offer in appointment.offers} == {main.id, extra.id}
    assert user_service.needs_questionnaire(user) is False
