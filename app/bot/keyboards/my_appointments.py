from aiogram.types import InlineKeyboardButton, InlineKeyboardMarkup

from app.core.constants import (
    MY_APPOINTMENT_ACTION_BACK,
    MY_APPOINTMENT_ACTION_OFFERS,
    MY_APPOINTMENT_ACTION_PREFIX,
    MY_APPOINTMENT_ACTION_TIME,
    MY_APPOINTMENT_CALLBACK_PREFIX,
    MY_APPOINTMENT_CONFLICT_KEEP,
    MY_APPOINTMENT_CONFLICT_PREFIX,
    MY_APPOINTMENT_CONFLICT_RESCHEDULE,
    MY_APPOINTMENTS_BACK,
    MY_APPOINTMENTS_CHANGE_OFFERS,
    MY_APPOINTMENTS_CHANGE_TIME,
    MY_APPOINTMENTS_KEEP_UNCHANGED,
    MY_APPOINTMENTS_PICK_NEW_SLOT,
)
from app.models.appointment import Appointment
from app.services.appointments import AppointmentService


def build_appointments_list_keyboard(
    appointments: list[Appointment],
    *,
    appointment_service: AppointmentService,
) -> InlineKeyboardMarkup:
    """Build keyboard with upcoming appointments."""
    rows = [
        [
            InlineKeyboardButton(
                text=appointment_service.format_item_button(appointment),
                callback_data=f"{MY_APPOINTMENT_CALLBACK_PREFIX}{appointment.id}",
            ),
        ]
        for appointment in appointments
    ]
    return InlineKeyboardMarkup(inline_keyboard=rows)


def build_appointment_actions_keyboard(appointment_id: int) -> InlineKeyboardMarkup:
    """Build actions for a selected appointment."""
    prefix = f"{MY_APPOINTMENT_ACTION_PREFIX}{appointment_id}:"
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [
                InlineKeyboardButton(
                    text=MY_APPOINTMENTS_CHANGE_TIME,
                    callback_data=f"{prefix}{MY_APPOINTMENT_ACTION_TIME}",
                ),
            ],
            [
                InlineKeyboardButton(
                    text=MY_APPOINTMENTS_CHANGE_OFFERS,
                    callback_data=f"{prefix}{MY_APPOINTMENT_ACTION_OFFERS}",
                ),
            ],
            [
                InlineKeyboardButton(
                    text=MY_APPOINTMENTS_BACK,
                    callback_data=f"{prefix}{MY_APPOINTMENT_ACTION_BACK}",
                ),
            ],
        ],
    )


def build_appointment_conflict_keyboard(appointment_id: int) -> InlineKeyboardMarkup:
    """Build choice when new offers do not fit current slot."""
    prefix = f"{MY_APPOINTMENT_CONFLICT_PREFIX}{appointment_id}:"
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [
                InlineKeyboardButton(
                    text=MY_APPOINTMENTS_PICK_NEW_SLOT,
                    callback_data=f"{prefix}{MY_APPOINTMENT_CONFLICT_RESCHEDULE}",
                ),
            ],
            [
                InlineKeyboardButton(
                    text=MY_APPOINTMENTS_KEEP_UNCHANGED,
                    callback_data=f"{prefix}{MY_APPOINTMENT_CONFLICT_KEEP}",
                ),
            ],
        ],
    )
