import asyncio
import logging

from app.bot.factory import create_bot, create_dispatcher
from app.core.logging import init_logger
from app.core.settings import settings
from app.jobs import create_scheduler


logger = logging.getLogger(__name__)


async def main() -> None:
    """Start the Telegram bot polling loop and optional reminder scheduler."""
    init_logger(settings.logger.level.value)
    bot = create_bot()
    dispatcher = create_dispatcher()
    scheduler = None

    if settings.scheduler.enabled:
        scheduler = create_scheduler(bot=bot)
        scheduler.start()
        logger.info(
            "Reminder scheduler started (every %s min, %sh before)",
            settings.scheduler.poll_interval_minutes,
            settings.scheduler.reminder_hours_before,
        )

    logger.info("Starting bot polling")
    try:
        await dispatcher.start_polling(bot)
    finally:
        if scheduler is not None:
            scheduler.shutdown(wait=False)
            logger.info("Reminder scheduler stopped")
        await bot.session.close()
        logger.info("Bot stopped")


if __name__ == "__main__":
    asyncio.run(main())
