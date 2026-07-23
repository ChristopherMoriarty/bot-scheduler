from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.master_contact import MasterContact


class MasterContactRepository:
    """Data access for the singleton master contacts row."""

    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    async def get(self) -> MasterContact | None:
        """Return the single contacts row if it exists."""
        result = await self._session.scalars(select(MasterContact).limit(1))
        return result.first()

    async def upsert(
        self,
        *,
        name: str | None,
        phone: str | None,
        address: str | None,
        instagram: str | None,
        viber: str | None,
    ) -> MasterContact:
        """Create or update the single contacts row."""
        contact = await self.get()
        if contact is None:
            contact = MasterContact(
                singleton_key=1,
                name=name,
                phone=phone,
                address=address,
                instagram=instagram,
                viber=viber,
            )
            self._session.add(contact)
        else:
            contact.name = name
            contact.phone = phone
            contact.address = address
            contact.instagram = instagram
            contact.viber = viber

        await self._session.flush()
        await self._session.refresh(contact)
        return contact
