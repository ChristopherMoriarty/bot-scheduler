from dataclasses import dataclass

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.appointment import Appointment
from app.models.user import User


@dataclass(frozen=True, slots=True)
class ClientWithAppointmentsCount:
    """Client row for admin clients list."""

    user: User
    appointments_count: int


class UserRepository:
    """Data access layer for bot users."""

    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    async def get_by_id(self, user_id: int) -> User | None:
        """Return a user by primary key."""
        stmt = select(User).where(User.id == user_id)
        return await self._session.scalar(stmt)

    async def get_by_telegram_id(self, telegram_id: int) -> User | None:
        """Return a user by Telegram id."""
        stmt = select(User).where(User.telegram_id == telegram_id)
        return await self._session.scalar(stmt)

    async def get_by_phone(self, phone: str) -> User | None:
        """Return a user by normalized phone number."""
        stmt = select(User).where(User.phone == phone)
        return await self._session.scalar(stmt)

    async def create(
        self,
        *,
        telegram_id: int,
        username: str | None = None,
        name: str | None = None,
        phone: str | None = None,
        notes: str | None = None,
    ) -> User:
        """Create and persist a new user."""
        user = User(
            telegram_id=telegram_id,
            username=username,
            name=name,
            phone=phone,
            notes=notes,
        )
        self._session.add(user)
        await self._session.flush()
        await self._session.refresh(user)
        return user

    async def save(self, user: User) -> User:
        """Persist mutations on an existing user."""
        self._session.add(user)
        await self._session.flush()
        await self._session.refresh(user)
        return user

    async def delete(self, user: User) -> None:
        """Delete a user and cascaded appointments."""
        await self._session.delete(user)
        await self._session.flush()

    async def list_clients_with_appointment_counts(
        self,
        *,
        page: int = 0,
        page_size: int = 10,
    ) -> tuple[list[ClientWithAppointmentsCount], bool]:
        """Return a page of registered clients with appointment counts."""
        appointments_count = func.count(Appointment.id).label("appointments_count")
        stmt = (
            select(User, appointments_count)
            .outerjoin(Appointment, Appointment.user_id == User.id)
            .where(User.name.is_not(None))
            .group_by(User.id)
            .order_by(User.name, User.id)
            .offset(page * page_size)
            .limit(page_size + 1)
        )
        rows = (await self._session.execute(stmt)).all()
        has_next = len(rows) > page_size
        page_rows = rows[:page_size]
        return [
            ClientWithAppointmentsCount(
                user=user,
                appointments_count=int(count or 0),
            )
            for user, count in page_rows
        ], has_next
