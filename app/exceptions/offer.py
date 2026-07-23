class OfferError(Exception):
    """Base domain error for offers."""


class OfferNotFoundError(OfferError):
    """Raised when an offer does not exist."""


class InvalidOfferValueError(OfferError):
    """Raised when offer input values are invalid."""
