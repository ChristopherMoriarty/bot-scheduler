class AppointmentError(Exception):
    """Base domain error for appointments."""


class AppointmentNotFoundError(AppointmentError):
    """Raised when an appointment does not exist or is inaccessible."""
