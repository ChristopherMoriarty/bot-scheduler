from aiogram import Bot
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.settings import settings
from app.dependencies.repositories import (
    get_appointment_repository,
    get_master_contact_repository,
    get_offer_repository,
    get_user_repository,
)
from app.services.appointments import AppointmentService
from app.services.contacts import MasterContactService
from app.services.notifications import AdminNotifyService, ClientNotifyService
from app.services.offers import OfferService
from app.services.questionnaire import QuestionnaireService
from app.services.slots import SlotService
from app.services.users import UserService


def get_offer_service(session: AsyncSession) -> OfferService:
    """Build OfferService bound to the given session."""
    return OfferService(repository=get_offer_repository(session))


def get_user_service(session: AsyncSession) -> UserService:
    """Build UserService bound to the given session."""
    return UserService(repository=get_user_repository(session))


def get_questionnaire_service(session: AsyncSession) -> QuestionnaireService:
    """Build QuestionnaireService bound to the given session."""
    return QuestionnaireService(offer_service=get_offer_service(session))


def get_slot_service(session: AsyncSession) -> SlotService:
    """Build SlotService bound to the given session."""
    return SlotService(
        appointment_repository=get_appointment_repository(session),
        offer_service=get_offer_service(session),
        schedule=settings.schedule,
        timezone=settings.scheduler.timezone,
    )


def get_appointment_service(session: AsyncSession) -> AppointmentService:
    """Build AppointmentService bound to the given session."""
    return AppointmentService(
        repository=get_appointment_repository(session),
        offer_service=get_offer_service(session),
        slot_service=get_slot_service(session),
        buffer_minutes=settings.schedule.buffer_minutes,
        timezone=settings.scheduler.timezone,
    )


def get_master_contact_service(session: AsyncSession) -> MasterContactService:
    """Build MasterContactService bound to the given session."""
    return MasterContactService(repository=get_master_contact_repository(session))


def get_admin_notify_service(bot: Bot) -> AdminNotifyService:
    """Build AdminNotifyService bound to the given bot."""
    return AdminNotifyService(
        bot=bot,
        admin_telegram_ids=settings.admin.telegram_ids,
        timezone=settings.scheduler.timezone,
        buffer_minutes=settings.schedule.buffer_minutes,
    )


def get_client_notify_service(bot: Bot) -> ClientNotifyService:
    """Build ClientNotifyService bound to the given bot."""
    return ClientNotifyService(
        bot=bot,
        timezone=settings.scheduler.timezone,
        buffer_minutes=settings.schedule.buffer_minutes,
    )
