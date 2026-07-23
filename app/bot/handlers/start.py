from aiogram import Router
from aiogram.filters import CommandStart
from aiogram.types import Message

from app.utils.greeting import build_start_greeting


router = Router(name="start")


@router.message(CommandStart())
async def cmd_start(message: Message) -> None:
    """Reply with a time-based Ukrainian greeting on /start."""
    await message.answer(build_start_greeting())
