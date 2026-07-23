from decimal import Decimal

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.offer import Offer


class OfferRepository:
    """Data access layer for offers catalog."""

    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    async def list_all(self, *, is_extra: bool | None = None) -> list[Offer]:
        """Return offers ordered by name, optionally filtered by is_extra."""
        stmt = select(Offer).order_by(Offer.is_extra, Offer.name, Offer.id)
        if is_extra is not None:
            stmt = stmt.where(Offer.is_extra.is_(is_extra))
        result = await self._session.scalars(stmt)
        return list(result.all())

    async def get_by_id(self, offer_id: int) -> Offer | None:
        """Return an offer by primary key."""
        return await self._session.get(Offer, offer_id)

    async def create(
        self,
        *,
        name: str,
        price: Decimal,
        duration_minutes: int,
        is_extra: bool = False,
    ) -> Offer:
        """Create and persist a new offer."""
        offer = Offer(
            name=name,
            price=price,
            duration_minutes=duration_minutes,
            is_extra=is_extra,
        )
        self._session.add(offer)
        await self._session.flush()
        await self._session.refresh(offer)
        return offer

    async def delete_by_id(self, offer_id: int) -> bool:
        """Delete an offer by id. Return True if it existed."""
        offer = await self.get_by_id(offer_id)
        if offer is None:
            return False
        await self._session.delete(offer)
        await self._session.flush()
        return True
