from enum import Enum
from html import escape
from logging import getLogger
from zoneinfo import ZoneInfo

from aiogram import Bot
from aiogram.exceptions import TelegramAPIError

from app.core.constants import (
    ADMIN_APPOINTMENT_CREATED_TITLE,
    ADMIN_APPOINTMENT_NOTIFY_BODY,
    ADMIN_APPOINTMENT_OFFERS_AND_TIME_CHANGED_TITLE,
    ADMIN_APPOINTMENT_OFFERS_CHANGED_TITLE,
    ADMIN_APPOINTMENT_TELEGRAM_ID_ONLY,
    ADMIN_APPOINTMENT_TELEGRAM_WITH_USERNAME,
    ADMIN_APPOINTMENT_TIME_CHANGED_TITLE,
    ADMIN_APPOINTMENT_UNKNOWN,
)
from app.models.appointment import Appointment
from app.models.user import User
from app.services.offers.mappers import format_offer_line


logger = getLogger(__name__)


class AppointmentNotifyKind(str, Enum):
    """Kind of appointment change for admin alerts."""

    CREATED = "created"
    TIME_CHANGED = "time_changed"
    OFFERS_CHANGED = "offers_changed"
    OFFERS_AND_TIME_CHANGED = "offers_and_time_changed"


_TITLE_BY_KIND = {
    AppointmentNotifyKind.CREATED: ADMIN_APPOINTMENT_CREATED_TITLE,
    AppointmentNotifyKind.TIME_CHANGED: ADMIN_APPOINTMENT_TIME_CHANGED_TITLE,
    AppointmentNotifyKind.OFFERS_CHANGED: ADMIN_APPOINTMENT_OFFERS_CHANGED_TITLE,
    AppointmentNotifyKind.OFFERS_AND_TIME_CHANGED: (ADMIN_APPOINTMENT_OFFERS_AND_TIME_CHANGED_TITLE),
}


class AdminNotifyService:
    """Send appointment event messages to configured admins."""

    def __init__(
        self,
        *,
        bot: Bot,
        admin_telegram_ids: list[int],
        timezone: str,
        buffer_minutes: int,
    ) -> None:
        self._bot = bot
        self._admin_telegram_ids = admin_telegram_ids
        self._timezone = ZoneInfo(timezone)
        self._buffer_minutes = buffer_minutes

    def format_appointment_message(
        self,
        *,
        kind: AppointmentNotifyKind,
        appointment: Appointment,
        user: User,
    ) -> str:
        """Build admin notification text for an appointment event."""
        title = _TITLE_BY_KIND[kind].format(appointment_id=appointment.id)
        local = appointment.scheduled_at
        local = local.replace(tzinfo=self._timezone) if local.tzinfo is None else local.astimezone(self._timezone)

        offers_text = "\n".join(format_offer_line(offer) for offer in appointment.offers) or ADMIN_APPOINTMENT_UNKNOWN
        duration = sum(offer.duration_minutes for offer in appointment.offers) + self._buffer_minutes
        if user.username:
            telegram = ADMIN_APPOINTMENT_TELEGRAM_WITH_USERNAME.format(
                telegram_id=user.telegram_id,
                username=escape(user.username),
            )
        else:
            telegram = ADMIN_APPOINTMENT_TELEGRAM_ID_ONLY.format(
                telegram_id=user.telegram_id,
            )

        body = ADMIN_APPOINTMENT_NOTIFY_BODY.format(
            name=escape(user.name or ADMIN_APPOINTMENT_UNKNOWN),
            phone=escape(user.phone or ADMIN_APPOINTMENT_UNKNOWN),
            notes=escape(user.notes or ADMIN_APPOINTMENT_UNKNOWN),
            telegram=telegram,
            slot=local.strftime("%d.%m.%Y %H:%M"),
            duration=duration,
            offers=offers_text,
        )
        return f"<b>{title}</b>\n{body}"

    async def notify_appointment(
        self,
        *,
        kind: AppointmentNotifyKind,
        appointment: Appointment,
        user: User,
    ) -> None:
        """Notify all admins about an appointment create/change event."""
        if not self._admin_telegram_ids:
            return

        text = self.format_appointment_message(
            kind=kind,
            appointment=appointment,
            user=user,
        )
        for admin_id in self._admin_telegram_ids:
            try:
                await self._bot.send_message(admin_id, text)
            except TelegramAPIError:
                logger.exception(
                    "Failed to notify admin telegram_id=%s about appointment id=%s",
                    admin_id,
                    appointment.id,
                )
