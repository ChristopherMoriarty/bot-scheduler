from aiogram import Router

from app.bot.handlers.start import router as start_router


def get_routers() -> list[Router]:
    """Return all bot routers in registration order."""
    return [start_router]
