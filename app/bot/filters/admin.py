from aiogram.filters import BaseFilter
from aiogram.types import CallbackQuery, Message

from app.core.settings import settings


class IsAdmin(BaseFilter):
    """Allow only configured admin Telegram users."""

    async def __call__(self, event: Message | CallbackQuery) -> bool:
        """Return True when the event author is a configured admin."""
        user = event.from_user
        if user is None:
            return False
        return user.id in settings.admin.telegram_ids
