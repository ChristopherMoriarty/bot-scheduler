from datetime import datetime
from decimal import Decimal
from unittest.mock import AsyncMock
from zoneinfo import ZoneInfo

import pytest

from app.models.appointment import Appointment
from app.models.offer import Offer
from app.models.user import User
from app.services.notifications import AdminNotifyService, AppointmentNotifyKind


TZ = ZoneInfo("Europe/Kyiv")


@pytest.mark.asyncio
async def test_admin_notify_formats_and_sends() -> None:
    bot = AsyncMock()
    bot.send_message = AsyncMock()
    service = AdminNotifyService(
        bot=bot,
        admin_telegram_ids=[111, 222],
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
        scheduled_at=datetime(2026, 7, 24, 11, 0, tzinfo=TZ),
        offers=[offer],
    )

    text = service.format_appointment_message(
        kind=AppointmentNotifyKind.CREATED,
        appointment=appointment,
        user=user,
    )
    assert "Новий запис #7" in text
    assert "Оля" in text
    assert "+380501112233" in text
    assert "Манікюр" in text

    await service.notify_appointment(
        kind=AppointmentNotifyKind.TIME_CHANGED,
        appointment=appointment,
        user=user,
    )
    assert bot.send_message.await_count == 2
    assert bot.send_message.await_args_list[0].args[0] == 111
    assert "Змінено час" in bot.send_message.await_args_list[0].args[1]
