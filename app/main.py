import asyncio
import logging

from app.bot.factory import create_bot, create_dispatcher
from app.core.logging import init_logger
from app.core.settings import settings


logger = logging.getLogger(__name__)


async def main() -> None:
    """Start the Telegram bot polling loop."""
    init_logger(settings.logger.level.value)
    bot = create_bot()
    dispatcher = create_dispatcher()

    logger.info("Starting bot polling")
    try:
        await dispatcher.start_polling(bot)
    finally:
        await bot.session.close()
        logger.info("Bot stopped")


if __name__ == "__main__":
    asyncio.run(main())
