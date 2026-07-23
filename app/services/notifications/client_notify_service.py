from html import escape
from logging import getLogger
from zoneinfo import ZoneInfo

from aiogram import Bot
from aiogram.exceptions import TelegramAPIError

from app.core.constants import (
    CLIENT_REMINDER_BODY,
    CLIENT_REMINDER_NAME_PART,
    CLIENT_REMINDER_TITLE,
)
from app.models.appointment import Appointment
from app.models.user import User
from app.services.offers.mappers import format_offer_line


logger = getLogger(__name__)


class ClientNotifyService:
    """Send reminder messages to clients about upcoming appointments."""

    def __init__(
        self,
        *,
        bot: Bot,
        timezone: str,
        buffer_minutes: int,
    ) -> None:
        self._bot = bot
        self._timezone = ZoneInfo(timezone)
        self._buffer_minutes = buffer_minutes

    def format_reminder_message(
        self,
        *,
        appointment: Appointment,
        user: User,
    ) -> str:
        """Build client reminder text for an upcoming appointment."""
        local = appointment.scheduled_at
        local = local.replace(tzinfo=self._timezone) if local.tzinfo is None else local.astimezone(self._timezone)
        offers_text = "\n".join(format_offer_line(offer) for offer in appointment.offers) or "—"
        duration = sum(offer.duration_minutes for offer in appointment.offers) + self._buffer_minutes
        name_part = CLIENT_REMINDER_NAME_PART.format(name=escape(user.name)) if user.name else ""
        body = CLIENT_REMINDER_BODY.format(
            name_part=name_part,
            slot=local.strftime("%d.%m.%Y %H:%M"),
            duration=duration,
            offers=offers_text,
        )
        return f"<b>{CLIENT_REMINDER_TITLE}</b>\n{body}"

    async def notify_reminder(
        self,
        *,
        appointment: Appointment,
        user: User,
    ) -> bool:
        """
        Send a reminder to the client.

        Returns True when the message was accepted by Telegram.
        Skips offline walk-in clients (negative telegram id).
        """
        if user.telegram_id <= 0:
            return False

        text = self.format_reminder_message(appointment=appointment, user=user)
        try:
            await self._bot.send_message(user.telegram_id, text)
        except TelegramAPIError:
            logger.exception(
                "Failed to remind user telegram_id=%s about appointment id=%s",
                user.telegram_id,
                appointment.id,
            )
            return False
        return True
