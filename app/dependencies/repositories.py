from sqlalchemy.ext.asyncio import AsyncSession

from app.repositories.appointment_repository import AppointmentRepository
from app.repositories.master_contact_repository import MasterContactRepository
from app.repositories.offer_repository import OfferRepository
from app.repositories.user_repository import UserRepository


def get_offer_repository(session: AsyncSession) -> OfferRepository:
    """Build OfferRepository bound to the given session."""
    return OfferRepository(session)


def get_user_repository(session: AsyncSession) -> UserRepository:
    """Build UserRepository bound to the given session."""
    return UserRepository(session)


def get_appointment_repository(session: AsyncSession) -> AppointmentRepository:
    """Build AppointmentRepository bound to the given session."""
    return AppointmentRepository(session)


def get_master_contact_repository(session: AsyncSession) -> MasterContactRepository:
    """Build MasterContactRepository bound to the given session."""
    return MasterContactRepository(session)
