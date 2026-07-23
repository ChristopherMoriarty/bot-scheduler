from aiogram import Router
from aiogram.types import CallbackQuery

from app.core.constants import STALE_CALLBACK_ALERT


router = Router(name="fallback")


@router.callback_query()
async def stale_callback(callback: CallbackQuery) -> None:
    """Acknowledge orphaned inline buttons after the FSM flow was left."""
    await callback.answer(STALE_CALLBACK_ALERT, show_alert=True)
