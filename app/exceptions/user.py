class UserError(Exception):
    """Base domain error for users."""


class UserNotFoundError(UserError):
    """Raised when a user does not exist."""


class InvalidUserValueError(UserError):
    """Raised when user profile input values are invalid."""


class UserDeleteForbiddenError(UserError):
    """Raised when a user cannot be deleted (e.g. admin account)."""
