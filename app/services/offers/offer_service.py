from decimal import Decimal

from app.exceptions.offer import OfferNotFoundError
from app.models.offer import Offer
from app.repositories.offer_repository import OfferRepository
from app.services.offers.parsers import (
    normalize_offer_name,
    parse_offer_duration,
    parse_offer_price,
)


class OfferService:
    """Business logic for the offers catalog."""

    def __init__(self, repository: OfferRepository) -> None:
        self._repository = repository

    @property
    def repository(self) -> OfferRepository:
        """Underlying offers repository."""
        return self._repository

    async def list_offers(self, *, is_extra: bool | None = None) -> list[Offer]:
        """Return offers, optionally filtered by extra flag."""
        return await self._repository.list_all(is_extra=is_extra)

    async def list_main_offers(self) -> list[Offer]:
        """Return primary offers only."""
        return await self.list_offers(is_extra=False)

    async def list_extra_offers(self) -> list[Offer]:
        """Return additional offers only."""
        return await self.list_offers(is_extra=True)

    async def get_offer(self, offer_id: int) -> Offer:
        """Return an offer by id or raise if it does not exist."""
        offer = await self._repository.get_by_id(offer_id)
        if offer is None:
            raise OfferNotFoundError(f"Offer id={offer_id} not found")
        return offer

    async def create_offer(
        self,
        *,
        name: str,
        price: Decimal,
        duration_minutes: int,
        is_extra: bool = False,
    ) -> Offer:
        """Create a new offer."""
        return await self._repository.create(
            name=name,
            price=price,
            duration_minutes=duration_minutes,
            is_extra=is_extra,
        )

    async def delete_offer(self, offer_id: int) -> None:
        """Delete an offer or raise if it does not exist."""
        deleted = await self._repository.delete_by_id(offer_id)
        if not deleted:
            raise OfferNotFoundError(f"Offer id={offer_id} not found")

    def parse_name(self, raw: str) -> str:
        """Validate offer name input."""
        return normalize_offer_name(raw)

    def parse_price(self, raw: str) -> Decimal:
        """Validate offer price input."""
        return parse_offer_price(raw)

    def parse_duration(self, raw: str) -> int:
        """Validate offer duration input."""
        return parse_offer_duration(raw)
