class ContactError(Exception):
    """Base domain error for master contacts."""


class MasterContactNotFoundError(ContactError):
    """Raised when master contacts have not been configured."""
