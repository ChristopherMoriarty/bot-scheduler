from app.core.constants import OFFER_EXTRA_MARK, OFFER_LINE_WITH_ID, OFFERS_LIST_HEADER
from app.models.offer import Offer


def format_offer_line(offer: Offer) -> str:
    """Format a single offer for Telegram messages."""
    extra_mark = OFFER_EXTRA_MARK if offer.is_extra else ""
    return OFFER_LINE_WITH_ID.format(
        offer_id=offer.id,
        name=offer.name,
        extra_mark=extra_mark,
        price=offer.price,
        duration_minutes=offer.duration_minutes,
    )


def format_offers_list(offers: list[Offer]) -> str:
    """Format offers catalog text."""
    lines = [format_offer_line(offer) for offer in offers]
    return OFFERS_LIST_HEADER + "\n".join(lines)
