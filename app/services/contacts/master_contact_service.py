from app.core.constants import (
    MENU_CONTACTS_EMPTY,
    MENU_CONTACTS_LINE_ADDRESS,
    MENU_CONTACTS_LINE_INSTAGRAM,
    MENU_CONTACTS_LINE_NAME,
    MENU_CONTACTS_LINE_PHONE,
    MENU_CONTACTS_LINE_VIBER,
    MENU_CONTACTS_TITLE,
)
from app.exceptions.contact import MasterContactNotFoundError
from app.models.master_contact import MasterContact
from app.repositories.master_contact_repository import MasterContactRepository


class MasterContactService:
    """Business logic for master contact details."""

    def __init__(self, repository: MasterContactRepository) -> None:
        self._repository = repository

    async def get(self) -> MasterContact:
        """Return contacts or raise if the row is missing."""
        contact = await self._repository.get()
        if contact is None:
            raise MasterContactNotFoundError("Master contacts are not configured")
        return contact

    async def upsert(
        self,
        *,
        name: str | None,
        phone: str | None,
        address: str | None,
        instagram: str | None,
        viber: str | None,
    ) -> MasterContact:
        """Create or replace the singleton contacts row (for admin later)."""
        return await self._repository.upsert(
            name=name,
            phone=phone,
            address=address,
            instagram=instagram,
            viber=viber,
        )

    async def get_or_create(self) -> MasterContact:
        """Return contacts row, creating an empty singleton if missing."""
        try:
            return await self.get()
        except MasterContactNotFoundError:
            return await self.upsert(
                name=None,
                phone=None,
                address=None,
                instagram=None,
                viber=None,
            )

    async def update_name(self, *, name: str) -> MasterContact:
        """Update master display name."""
        contact = await self.get_or_create()
        return await self.upsert(
            name=name,
            phone=contact.phone,
            address=contact.address,
            instagram=contact.instagram,
            viber=contact.viber,
        )

    async def update_phone(self, *, phone: str | None) -> MasterContact:
        """Update master phone number."""
        contact = await self.get_or_create()
        return await self.upsert(
            name=contact.name,
            phone=phone,
            address=contact.address,
            instagram=contact.instagram,
            viber=contact.viber,
        )

    async def update_address(self, *, address: str | None) -> MasterContact:
        """Update master address."""
        contact = await self.get_or_create()
        return await self.upsert(
            name=contact.name,
            phone=contact.phone,
            address=address,
            instagram=contact.instagram,
            viber=contact.viber,
        )

    async def update_instagram(self, *, instagram: str | None) -> MasterContact:
        """Update master Instagram."""
        contact = await self.get_or_create()
        return await self.upsert(
            name=contact.name,
            phone=contact.phone,
            address=contact.address,
            instagram=instagram,
            viber=contact.viber,
        )

    async def update_viber(self, *, viber: str | None) -> MasterContact:
        """Update master Viber contact."""
        contact = await self.get_or_create()
        return await self.upsert(
            name=contact.name,
            phone=contact.phone,
            address=contact.address,
            instagram=contact.instagram,
            viber=viber,
        )

    def format_message(self, contact: MasterContact) -> str:
        """Format contacts for the client menu reply."""
        lines = [MENU_CONTACTS_TITLE]
        if contact.name:
            lines.append(MENU_CONTACTS_LINE_NAME.format(name=contact.name))
        if contact.phone:
            lines.append(MENU_CONTACTS_LINE_PHONE.format(phone=contact.phone))
        if contact.address:
            lines.append(MENU_CONTACTS_LINE_ADDRESS.format(address=contact.address))
        if contact.instagram:
            lines.append(
                MENU_CONTACTS_LINE_INSTAGRAM.format(instagram=contact.instagram),
            )
        if contact.viber:
            lines.append(MENU_CONTACTS_LINE_VIBER.format(viber=contact.viber))
        if len(lines) == 1:
            return MENU_CONTACTS_EMPTY
        return "\n".join(lines)
