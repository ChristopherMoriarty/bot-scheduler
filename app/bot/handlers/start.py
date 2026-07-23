from aiogram import Router
from aiogram.filters import CommandStart
from aiogram.types import Message

from app.core.constants import START_GREETING


router = Router(name="start")


@router.message(CommandStart())
async def cmd_start(message: Message) -> None:
    """Reply with a greeting on /start."""
    await message.answer(START_GREETING)
