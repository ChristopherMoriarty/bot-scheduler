from aiogram import Router

from app.bot.handlers.admin_appointments import router as admin_appointments_router
from app.bot.handlers.admin_booking import router as admin_booking_router
from app.bot.handlers.admin_clients import router as admin_clients_router
from app.bot.handlers.admin_finance import router as admin_finance_router
from app.bot.handlers.admin_free_slots import router as admin_free_slots_router
from app.bot.handlers.admin_menu import router as admin_menu_router
from app.bot.handlers.admin_offers import router as admin_offers_router
from app.bot.handlers.admin_profile import router as admin_profile_router
from app.bot.handlers.admin_schedule import router as admin_schedule_router
from app.bot.handlers.fallback import router as fallback_router
from app.bot.handlers.menu import router as menu_router
from app.bot.handlers.my_appointments import router as my_appointments_router
from app.bot.handlers.questionnaire import router as questionnaire_router
from app.bot.handlers.start import router as start_router


def get_routers() -> list[Router]:
    """Return all bot routers in registration order."""
    return [
        start_router,
        # Admin menu/profile before client menu so shared labels like «Профіль»
        # are handled by admin handlers for admin users first.
        admin_profile_router,
        admin_schedule_router,
        admin_free_slots_router,
        admin_clients_router,
        admin_appointments_router,
        admin_booking_router,
        admin_offers_router,
        admin_finance_router,
        admin_menu_router,
        # Main reply-menu navigation must run before stateful flows so
        # Book / My appointments / Profile can interrupt any FSM step.
        menu_router,
        questionnaire_router,
        my_appointments_router,
        # Last: answer leftover inline clicks from abandoned flows.
        fallback_router,
    ]
