from logging import getLogger

from aiogram import Bot
from apscheduler.schedulers.asyncio import AsyncIOScheduler

from app.core.settings import settings
from app.database.session import db
from app.dependencies.services import (
    get_appointment_service,
    get_client_notify_service,
)


logger = getLogger(__name__)


async def send_appointment_reminders(bot: Bot) -> None:
    """Find due appointments and send client reminders."""
    async with db.get_session() as session:
        appointment_service = get_appointment_service(session)
        client_notify_service = get_client_notify_service(bot)
        due = await appointment_service.list_due_for_reminder(
            hours_before=settings.scheduler.reminder_hours_before,
        )
        if not due:
            return

        sent = 0
        for appointment in due:
            user = appointment.user
            if user is None:
                continue
            ok = await client_notify_service.notify_reminder(
                appointment=appointment,
                user=user,
            )
            if ok:
                await appointment_service.mark_reminder_sent(appointment)
                sent += 1

        await session.commit()
        logger.info(
            "Reminders processed: due=%s sent=%s",
            len(due),
            sent,
        )


def create_scheduler(*, bot: Bot) -> AsyncIOScheduler:
    """Create and configure the background AsyncIOScheduler."""
    scheduler = AsyncIOScheduler(timezone=settings.scheduler.timezone)
    scheduler.add_job(
        send_appointment_reminders,
        trigger="interval",
        minutes=settings.scheduler.poll_interval_minutes,
        kwargs={"bot": bot},
        id="appointment_reminders",
        replace_existing=True,
        max_instances=1,
        coalesce=True,
    )
    return scheduler
