from datetime import datetime

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.models.appointment import Appointment
from app.models.offer import Offer
from app.models.user import User


class AppointmentRepository:
    """Data access layer for appointments."""

    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    async def list_between(
        self,
        *,
        starts_at: datetime,
        ends_at: datetime,
        load_user: bool = False,
    ) -> list[Appointment]:
        """Return appointments that start within the given window."""
        options = [selectinload(Appointment.offers)]
        if load_user:
            options.append(selectinload(Appointment.user))
        stmt = (
            select(Appointment)
            .where(
                Appointment.scheduled_at >= starts_at,
                Appointment.scheduled_at < ends_at,
            )
            .options(*options)
            .order_by(Appointment.scheduled_at)
        )
        result = await self._session.scalars(stmt)
        return list(result.all())

    async def count_between(
        self,
        *,
        starts_at: datetime,
        ends_at: datetime,
    ) -> int:
        """Count appointments that start within the given window."""
        stmt = (
            select(func.count())
            .select_from(Appointment)
            .where(
                Appointment.scheduled_at >= starts_at,
                Appointment.scheduled_at < ends_at,
            )
        )
        return int(await self._session.scalar(stmt) or 0)

    async def get_by_id(self, appointment_id: int) -> Appointment | None:
        """Return an appointment by id with offers and user loaded."""
        stmt = (
            select(Appointment)
            .where(Appointment.id == appointment_id)
            .options(
                selectinload(Appointment.offers),
                selectinload(Appointment.user),
            )
        )
        return await self._session.scalar(stmt)

    async def list_upcoming_for_user(
        self,
        *,
        user_id: int,
        from_at: datetime,
    ) -> list[Appointment]:
        """Return future appointments for a user ordered by time."""
        stmt = (
            select(Appointment)
            .where(
                Appointment.user_id == user_id,
                Appointment.scheduled_at >= from_at,
            )
            .options(selectinload(Appointment.offers))
            .order_by(Appointment.scheduled_at)
        )
        result = await self._session.scalars(stmt)
        return list(result.all())

    async def list_for_user(self, *, user_id: int) -> list[Appointment]:
        """Return all appointments for a user ordered by time ascending."""
        stmt = (
            select(Appointment)
            .where(Appointment.user_id == user_id)
            .options(selectinload(Appointment.offers))
            .order_by(Appointment.scheduled_at)
        )
        result = await self._session.scalars(stmt)
        return list(result.all())

    async def get_for_user(
        self,
        *,
        appointment_id: int,
        user_id: int,
    ) -> Appointment | None:
        """Return an appointment owned by the user, if it exists."""
        stmt = (
            select(Appointment)
            .where(
                Appointment.id == appointment_id,
                Appointment.user_id == user_id,
            )
            .options(selectinload(Appointment.offers))
        )
        return await self._session.scalar(stmt)

    async def create(
        self,
        *,
        user_id: int,
        scheduled_at: datetime,
        offers: list[Offer],
    ) -> Appointment:
        """Create an appointment linked to the selected offers."""
        appointment = Appointment(
            user_id=user_id,
            scheduled_at=scheduled_at,
            offers=offers,
        )
        self._session.add(appointment)
        await self._session.flush()
        return appointment

    async def update_scheduled_at(
        self,
        appointment: Appointment,
        *,
        scheduled_at: datetime,
    ) -> Appointment:
        """Update appointment start time and reset reminder flag."""
        appointment.scheduled_at = scheduled_at
        appointment.reminder_sent_at = None
        await self._session.flush()
        return appointment

    async def mark_reminder_sent(
        self,
        appointment: Appointment,
        *,
        sent_at: datetime,
    ) -> Appointment:
        """Mark that a client reminder was sent for this appointment."""
        appointment.reminder_sent_at = sent_at
        await self._session.flush()
        return appointment

    async def list_due_for_reminder(
        self,
        *,
        now: datetime,
        before: datetime,
    ) -> list[Appointment]:
        """
        Return upcoming appointments that need a reminder.

        Includes appointments with ``now < scheduled_at <= before`` that have
        not been reminded yet and belong to real Telegram users.
        """
        stmt = (
            select(Appointment)
            .join(User, User.id == Appointment.user_id)
            .where(
                Appointment.scheduled_at > now,
                Appointment.scheduled_at <= before,
                Appointment.reminder_sent_at.is_(None),
                User.telegram_id > 0,
            )
            .options(
                selectinload(Appointment.offers),
                selectinload(Appointment.user),
            )
            .order_by(Appointment.scheduled_at)
        )
        result = await self._session.scalars(stmt)
        return list(result.all())

    async def replace_offers(
        self,
        appointment: Appointment,
        *,
        offers: list[Offer],
    ) -> Appointment:
        """Replace linked offers for an appointment."""
        appointment.offers = offers
        await self._session.flush()
        return appointment

    async def delete(self, appointment: Appointment) -> None:
        """Delete an appointment."""
        await self._session.delete(appointment)
        await self._session.flush()

    async def list_before(
        self,
        *,
        before: datetime,
    ) -> list[Appointment]:
        """Return appointments that start strictly before ``before``."""
        stmt = (
            select(Appointment)
            .where(Appointment.scheduled_at < before)
            .options(selectinload(Appointment.offers))
            .order_by(Appointment.scheduled_at)
        )
        result = await self._session.scalars(stmt)
        return list(result.all())
