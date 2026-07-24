import re
import secrets
import time

from app.core.constants import (
    ADMIN_BOOKING_SKIP_TOKEN,
    ADMIN_CLIENTS_BUTTON,
    ADMIN_CLIENTS_UNKNOWN_NAME,
    ADMIN_SCHEDULE_COUNT_FEW,
    ADMIN_SCHEDULE_COUNT_MANY,
    ADMIN_SCHEDULE_COUNT_ONE,
    E164_DIGITS_MAX,
    E164_DIGITS_MIN,
    UA_PHONE_DIGITS_LOCAL,
    UA_PHONE_DIGITS_WITH_COUNTRY,
    USER_NAME_MAX_LENGTH,
    USER_NOTES_MAX_LENGTH,
    USER_PHONE_MAX_LENGTH,
)
from app.exceptions.user import InvalidUserValueError, UserDeleteForbiddenError, UserNotFoundError
from app.models.user import User
from app.repositories.user_repository import (
    ClientWithAppointmentsCount,
    UserRepository,
)
from app.utils.ua_plural import format_ua_count


class UserService:
    """Business logic for bot users."""

    def __init__(self, repository: UserRepository) -> None:
        self._repository = repository

    @property
    def repository(self) -> UserRepository:
        """Underlying users repository."""
        return self._repository

    async def get_by_id(self, *, user_id: int) -> User:
        """Return a user by id or raise if missing."""
        user = await self._repository.get_by_id(user_id)
        if user is None:
            raise UserNotFoundError(f"User id={user_id} not found")
        return user

    async def get_or_create_from_telegram(
        self,
        *,
        telegram_id: int,
        username: str | None = None,
    ) -> User:
        """Return an existing user or create a new one from Telegram identity."""
        user = await self._repository.get_by_telegram_id(telegram_id)
        if user is not None:
            return user

        return await self._repository.create(
            telegram_id=telegram_id,
            username=username,
        )

    @staticmethod
    def offline_telegram_id_for_phone(phone: str) -> int:
        """Build a synthetic negative telegram id for walk-in clients."""
        digits = re.sub(r"\D", "", phone)
        value = int(digits) if digits else 0
        return -value if value else -1

    @staticmethod
    def offline_telegram_id_without_phone() -> int:
        """Build a unique negative telegram id for walk-ins without a phone."""
        return -((int(time.time() * 1000) % 10**11) * 1000 + secrets.randbelow(1000)) - 1

    async def get_or_create_by_phone(
        self,
        *,
        name: str,
        phone: str,
        notes: str | None = None,
    ) -> User:
        """
        Return an existing client by phone or create an offline walk-in user.

        Real Telegram users that already have this phone are reused.
        New walk-in clients get a negative synthetic ``telegram_id``.
        """
        user = await self._repository.get_by_phone(phone)
        if user is not None:
            return await self.update_walk_in_profile(
                user,
                name=name,
                phone=phone,
                notes=notes,
            )

        telegram_id = self.offline_telegram_id_for_phone(phone)
        existing = await self._repository.get_by_telegram_id(telegram_id)
        if existing is not None:
            return await self.update_walk_in_profile(
                existing,
                name=name,
                phone=phone,
                notes=notes,
            )

        return await self._repository.create(
            telegram_id=telegram_id,
            name=name,
            phone=phone,
            notes=notes,
        )

    async def get_or_create_walk_in(
        self,
        *,
        name: str,
        phone: str | None = None,
        notes: str | None = None,
    ) -> User:
        """
        Create or reuse a walk-in client by phone, or create a notes-only client.

        At least one of ``phone`` / ``notes`` should be provided by the caller.
        """
        if phone:
            return await self.get_or_create_by_phone(
                name=name,
                phone=phone,
                notes=notes,
            )

        telegram_id = self.offline_telegram_id_without_phone()
        while await self._repository.get_by_telegram_id(telegram_id) is not None:
            telegram_id = self.offline_telegram_id_without_phone()

        return await self._repository.create(
            telegram_id=telegram_id,
            name=name,
            phone=None,
            notes=notes,
        )

    def needs_questionnaire(self, user: User) -> bool:
        """Return True when the user profile is incomplete."""
        return user.name is None or user.phone is None

    def parse_name(self, raw: str) -> str:
        """Validate and normalize a client display name."""
        name = raw.strip()
        if not name:
            raise InvalidUserValueError("Name cannot be empty")
        if len(name) > USER_NAME_MAX_LENGTH:
            raise InvalidUserValueError("Name is too long")
        return name

    def parse_phone(self, raw: str) -> str:
        """Validate and normalize a phone number to E.164-like form."""
        cleaned = raw.strip()
        digits = re.sub(r"\D", "", cleaned)
        if digits.startswith("380") and len(digits) == UA_PHONE_DIGITS_WITH_COUNTRY:
            phone = f"+{digits}"
        elif digits.startswith("0") and len(digits) == UA_PHONE_DIGITS_LOCAL:
            phone = f"+38{digits}"
        elif cleaned.startswith("+") and E164_DIGITS_MIN <= len(digits) <= E164_DIGITS_MAX:
            phone = f"+{digits}"
        else:
            raise InvalidUserValueError("Invalid phone number")

        if len(phone) > USER_PHONE_MAX_LENGTH:
            raise InvalidUserValueError("Phone number is too long")
        return phone

    def parse_optional_phone(self, raw: str) -> str | None:
        """Parse phone or return None when the admin skip token is used."""
        cleaned = raw.strip()
        if cleaned == ADMIN_BOOKING_SKIP_TOKEN:
            return None
        return self.parse_phone(cleaned)

    def parse_optional_notes(self, raw: str) -> str | None:
        """Parse notes or return None when the admin skip token is used."""
        cleaned = raw.strip()
        if cleaned == ADMIN_BOOKING_SKIP_TOKEN:
            return None
        if not cleaned:
            raise InvalidUserValueError("Notes cannot be empty")
        if len(cleaned) > USER_NOTES_MAX_LENGTH:
            raise InvalidUserValueError("Notes are too long")
        return cleaned

    async def update_profile(
        self,
        user: User,
        *,
        name: str,
        phone: str,
    ) -> User:
        """Persist questionnaire profile fields on the user."""
        user.name = name
        user.phone = phone
        await self._repository.save(user)
        return user

    async def update_walk_in_profile(
        self,
        user: User,
        *,
        name: str,
        phone: str | None,
        notes: str | None,
    ) -> User:
        """Persist admin walk-in profile fields including optional notes."""
        user.name = name
        user.phone = phone
        user.notes = notes
        await self._repository.save(user)
        return user

    async def update_name(self, user: User, *, name: str) -> User:
        """Persist only the client display name."""
        user.name = name
        await self._repository.save(user)
        return user

    async def update_phone(self, user: User, *, phone: str) -> User:
        """Persist only the client phone number."""
        user.phone = phone
        await self._repository.save(user)
        return user

    async def delete_user(
        self,
        *,
        user_id: int,
        protected_telegram_ids: list[int] | None = None,
    ) -> None:
        """Delete a client by id, blocking protected telegram accounts."""
        user = await self.get_by_id(user_id=user_id)
        protected = set(protected_telegram_ids or [])
        if user.telegram_id in protected:
            raise UserDeleteForbiddenError(
                f"User id={user_id} telegram_id={user.telegram_id} is protected",
            )
        await self._repository.delete(user)

    async def list_clients(
        self,
        *,
        page: int = 0,
        page_size: int = 10,
    ) -> tuple[list[ClientWithAppointmentsCount], bool]:
        """Return a paginated list of registered clients with appointment counts."""
        return await self._repository.list_clients_with_appointment_counts(
            page=page,
            page_size=page_size,
        )

    def format_appointments_count(self, count: int) -> str:
        """Ukrainian plural label for appointment counts."""
        return format_ua_count(
            count,
            one=ADMIN_SCHEDULE_COUNT_ONE,
            few=ADMIN_SCHEDULE_COUNT_FEW,
            many=ADMIN_SCHEDULE_COUNT_MANY,
        )

    def format_client_button(self, item: ClientWithAppointmentsCount) -> str:
        """Format compact button label for a client list row."""
        name = item.user.name or ADMIN_CLIENTS_UNKNOWN_NAME
        return ADMIN_CLIENTS_BUTTON.format(
            name=name,
            count_label=self.format_appointments_count(item.appointments_count),
        )
