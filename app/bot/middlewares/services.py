from collections.abc import Awaitable, Callable
from typing import Any

from aiogram import BaseMiddleware, Bot
from aiogram.types import TelegramObject
from sqlalchemy.ext.asyncio import AsyncSession

from app.dependencies.services import (
    get_admin_notify_service,
    get_appointment_service,
    get_master_contact_service,
    get_offer_service,
    get_questionnaire_service,
    get_slot_service,
    get_user_service,
)


class ServicesMiddleware(BaseMiddleware):
    """Inject application services into handler data."""

    async def __call__(
        self,
        handler: Callable[[TelegramObject, dict[str, Any]], Awaitable[Any]],
        event: TelegramObject,
        data: dict[str, Any],
    ) -> Any:
        """Attach services built from the current DB session."""
        session: AsyncSession = data["session"]
        bot: Bot = data["bot"]
        data["offer_service"] = get_offer_service(session)
        data["user_service"] = get_user_service(session)
        data["questionnaire_service"] = get_questionnaire_service(session)
        data["slot_service"] = get_slot_service(session)
        data["appointment_service"] = get_appointment_service(session)
        data["master_contact_service"] = get_master_contact_service(session)
        data["admin_notify_service"] = get_admin_notify_service(bot)
        return await handler(event, data)
