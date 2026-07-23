from decimal import Decimal, InvalidOperation

from app.exceptions.offer import InvalidOfferValueError


def normalize_offer_name(raw: str) -> str:
    """Validate and normalize offer name."""
    name = raw.strip()
    if not name:
        raise InvalidOfferValueError("Offer name cannot be empty")
    return name


def parse_offer_price(raw: str) -> Decimal:
    """Parse a positive price from user input."""
    normalized = raw.strip().replace(",", ".").replace(" ", "")
    try:
        price = Decimal(normalized)
    except InvalidOperation as exc:
        raise InvalidOfferValueError("Invalid offer price format") from exc
    if price <= 0:
        raise InvalidOfferValueError("Offer price must be positive")
    return price


def parse_offer_duration(raw: str) -> int:
    """Parse a positive duration in minutes from user input."""
    try:
        duration = int(raw.strip())
    except ValueError as exc:
        raise InvalidOfferValueError("Invalid offer duration format") from exc
    if duration <= 0:
        raise InvalidOfferValueError("Offer duration must be positive")
    return duration
