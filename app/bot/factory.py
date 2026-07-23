from aiogram import Bot, Dispatcher
from aiogram.client.default import DefaultBotProperties
from aiogram.enums import ParseMode
from aiogram.fsm.storage.memory import MemoryStorage

from app.bot.handlers import get_routers
from app.bot.middlewares.db import DbSessionMiddleware
from app.bot.middlewares.services import ServicesMiddleware
from app.core.settings import settings


def _resolve_parse_mode(value: str) -> ParseMode | None:
    normalized = value.strip().upper()
    if normalized in {"", "NONE"}:
        return None
    return ParseMode(normalized)


def create_bot() -> Bot:
    """Create Telegram bot instance from settings."""
    parse_mode = _resolve_parse_mode(settings.bot.parse_mode)
    default = DefaultBotProperties(parse_mode=parse_mode) if parse_mode else None
    return Bot(token=settings.bot.token, default=default)


def create_dispatcher() -> Dispatcher:
    """Create dispatcher with FSM storage, middleware and routers."""
    dispatcher = Dispatcher(storage=MemoryStorage())
    dispatcher.update.middleware(DbSessionMiddleware())
    dispatcher.update.middleware(ServicesMiddleware())
    dispatcher.include_routers(*get_routers())
    return dispatcher
