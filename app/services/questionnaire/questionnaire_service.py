from datetime import datetime
from zoneinfo import ZoneInfo

from app.core.constants import (
    QUESTIONNAIRE_CONFIRM_DURATION,
    QUESTIONNAIRE_CONFIRM_EXTRAS_HEADER,
    QUESTIONNAIRE_CONFIRM_HEADER,
    QUESTIONNAIRE_CONFIRM_NAME,
    QUESTIONNAIRE_CONFIRM_NOTES,
    QUESTIONNAIRE_CONFIRM_OFFERS_HEADER,
    QUESTIONNAIRE_CONFIRM_PHONE,
    QUESTIONNAIRE_CONFIRM_PROFILE_NOTE,
    QUESTIONNAIRE_CONFIRM_QUESTION,
    QUESTIONNAIRE_CONFIRM_SLOT,
    QUESTIONNAIRE_NOTHING_SELECTED,
)
from app.exceptions.offer import OfferNotFoundError
from app.models.offer import Offer
from app.services.offers import OfferService
from app.services.offers.mappers import format_offer_line


class QuestionnaireService:
    """Business logic for the new-user questionnaire."""

    def __init__(self, offer_service: OfferService) -> None:
        self._offer_service = offer_service

    @property
    def offer_service(self) -> OfferService:
        """Offers catalog service used by questionnaire."""
        return self._offer_service

    async def list_available_offers(self) -> list[Offer]:
        """Return main offers available for questionnaire selection."""
        return await self._offer_service.list_main_offers()

    async def list_available_extra_offers(self) -> list[Offer]:
        """Return extra offers available for questionnaire selection."""
        return await self._offer_service.list_extra_offers()

    async def resolve_selected_offer(self, offer_id: int) -> Offer:
        """Return a selected main offer or raise if invalid."""
        offer = await self._offer_service.get_offer(offer_id)
        if offer.is_extra:
            raise OfferNotFoundError(f"Offer id={offer_id} is not a main offer")
        return offer

    async def resolve_selected_extra_offer(self, offer_id: int) -> Offer:
        """Return a selected extra offer or raise if invalid."""
        offer = await self._offer_service.get_offer(offer_id)
        if not offer.is_extra:
            raise OfferNotFoundError(f"Offer id={offer_id} is not an extra offer")
        return offer

    def toggle_selected_id(self, selected_ids: list[int], offer_id: int) -> list[int]:
        """Add or remove an offer id from the current selection."""
        if offer_id in selected_ids:
            return [item for item in selected_ids if item != offer_id]
        return [*selected_ids, offer_id]

    async def resolve_selected_offers(self, offer_ids: list[int]) -> list[Offer]:
        """Return main offers for the given ids preserving selection order."""
        return [await self.resolve_selected_offer(offer_id) for offer_id in offer_ids]

    async def resolve_selected_extra_offers(self, offer_ids: list[int]) -> list[Offer]:
        """Return extra offers for the given ids preserving selection order."""
        return [await self.resolve_selected_extra_offer(offer_id) for offer_id in offer_ids]

    def format_selected_offers(self, offers: list[Offer]) -> str:
        """Format selected offers list for confirmation messages."""
        if not offers:
            return QUESTIONNAIRE_NOTHING_SELECTED
        return "\n".join(format_offer_line(offer) for offer in offers)

    async def format_confirmation_summary(
        self,
        *,
        name: str,
        phone: str,
        slot_at: datetime,
        duration_minutes: int,
        main_offer_ids: list[int],
        extra_offer_ids: list[int],
        timezone: str,
        include_profile_note: bool = True,
        notes: str | None = None,
    ) -> str:
        """Build a human-readable questionnaire summary for final confirmation."""
        main_offers = await self.resolve_selected_offers(main_offer_ids)
        extra_offers = await self.resolve_selected_extra_offers(extra_offer_ids) if extra_offer_ids else []
        local_slot = slot_at.astimezone(ZoneInfo(timezone))
        lines = [
            QUESTIONNAIRE_CONFIRM_HEADER,
            "",
            QUESTIONNAIRE_CONFIRM_NAME.format(name=name),
            QUESTIONNAIRE_CONFIRM_PHONE.format(phone=phone),
        ]
        if notes:
            lines.append(QUESTIONNAIRE_CONFIRM_NOTES.format(notes=notes))
        lines.extend(
            [
                QUESTIONNAIRE_CONFIRM_SLOT.format(
                    slot=local_slot.strftime("%d.%m.%Y %H:%M"),
                ),
                QUESTIONNAIRE_CONFIRM_DURATION.format(duration_minutes=duration_minutes),
                "",
                QUESTIONNAIRE_CONFIRM_OFFERS_HEADER,
                self.format_selected_offers(main_offers),
            ],
        )
        if extra_offers:
            lines.extend(
                [
                    "",
                    QUESTIONNAIRE_CONFIRM_EXTRAS_HEADER,
                    self.format_selected_offers(extra_offers),
                ],
            )
        lines.extend(["", QUESTIONNAIRE_CONFIRM_QUESTION])
        if include_profile_note:
            lines.extend(["", QUESTIONNAIRE_CONFIRM_PROFILE_NOTE])
        return "\n".join(lines)
