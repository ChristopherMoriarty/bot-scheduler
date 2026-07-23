from datetime import date

from aiogram.types import (
    InlineKeyboardButton,
    InlineKeyboardMarkup,
    KeyboardButton,
    ReplyKeyboardMarkup,
)

from app.bot.keyboards.pagination import build_pagination_row
from app.core.constants import (
    ADMIN_APPOINTMENTS_ACTION_CALLBACK_PREFIX,
    ADMIN_APPOINTMENTS_ACTION_OFFERS,
    ADMIN_APPOINTMENTS_ACTION_OFFERS_KEY,
    ADMIN_APPOINTMENTS_ACTION_TIME,
    ADMIN_APPOINTMENTS_ACTION_TIME_KEY,
    ADMIN_APPOINTMENTS_ADD,
    ADMIN_APPOINTMENTS_APPT_CALLBACK_PREFIX,
    ADMIN_APPOINTMENTS_BACK,
    ADMIN_APPOINTMENTS_BACK_DAYS_CALLBACK,
    ADMIN_APPOINTMENTS_BACK_DAY_CALLBACK_PREFIX,
    ADMIN_APPOINTMENTS_DAY_CALLBACK_PREFIX,
    ADMIN_APPOINTMENTS_DAY_PAGE_CALLBACK_PREFIX,
    ADMIN_APPOINTMENTS_DELETE,
    ADMIN_APPOINTMENTS_DELETE_CALLBACK_PREFIX,
    ADMIN_APPOINTMENTS_DELETE_CONFIRM_CALLBACK_PREFIX,
    ADMIN_APPOINTMENTS_DELETE_NO,
    ADMIN_APPOINTMENTS_DELETE_NO_KEY,
    ADMIN_APPOINTMENTS_DELETE_YES,
    ADMIN_APPOINTMENTS_DELETE_YES_KEY,
    ADMIN_APPOINTMENTS_EDIT,
    ADMIN_SCHEDULE_BACK_DAY,
    ADMIN_SCHEDULE_BACK_DAYS,
    ADMIN_SCHEDULE_PAGE_NEXT,
    ADMIN_SCHEDULE_PAGE_PREV,
)
from app.models.appointment import Appointment
from app.services.appointments import AppointmentService, ScheduleDaySummary


def build_appointments_menu_keyboard() -> ReplyKeyboardMarkup:
    """Build reply keyboard for the appointments submenu."""
    return ReplyKeyboardMarkup(
        keyboard=[
            [KeyboardButton(text=ADMIN_APPOINTMENTS_ADD)],
            [KeyboardButton(text=ADMIN_APPOINTMENTS_EDIT)],
            [KeyboardButton(text=ADMIN_APPOINTMENTS_DELETE)],
            [KeyboardButton(text=ADMIN_APPOINTMENTS_BACK)],
        ],
        resize_keyboard=True,
    )


def build_appointments_days_keyboard(
    days: list[ScheduleDaySummary],
    *,
    appointment_service: AppointmentService,
    page: int,
    has_next_page: bool,
    today: date,
) -> InlineKeyboardMarkup:
    """Build days list for edit/delete browse."""
    rows = [
        [
            InlineKeyboardButton(
                text=appointment_service.format_schedule_day_button(
                    summary,
                    today=today,
                ),
                callback_data=(f"{ADMIN_APPOINTMENTS_DAY_CALLBACK_PREFIX}{summary.day.isoformat()}"),
            ),
        ]
        for summary in days
    ]
    nav = build_pagination_row(
        page=page,
        has_next_page=has_next_page,
        prev_text=ADMIN_SCHEDULE_PAGE_PREV,
        next_text=ADMIN_SCHEDULE_PAGE_NEXT,
        callback_prefix=ADMIN_APPOINTMENTS_DAY_PAGE_CALLBACK_PREFIX,
    )
    if nav:
        rows.append(nav)
    return InlineKeyboardMarkup(inline_keyboard=rows)


def build_appointments_day_keyboard(
    appointments: list[Appointment],
    *,
    appointment_service: AppointmentService,
) -> InlineKeyboardMarkup:
    """Build appointments list for one day."""
    rows = [
        [
            InlineKeyboardButton(
                text=appointment_service.format_schedule_appointment_button(
                    appointment,
                ),
                callback_data=(f"{ADMIN_APPOINTMENTS_APPT_CALLBACK_PREFIX}{appointment.id}"),
            ),
        ]
        for appointment in appointments
    ]
    rows.append(
        [
            InlineKeyboardButton(
                text=ADMIN_SCHEDULE_BACK_DAYS,
                callback_data=ADMIN_APPOINTMENTS_BACK_DAYS_CALLBACK,
            ),
        ],
    )
    return InlineKeyboardMarkup(inline_keyboard=rows)


def build_appointments_edit_details_keyboard(
    appointment_id: int,
    day: date,
) -> InlineKeyboardMarkup:
    """Build edit actions for a selected appointment."""
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [
                InlineKeyboardButton(
                    text=ADMIN_APPOINTMENTS_ACTION_TIME,
                    callback_data=(
                        f"{ADMIN_APPOINTMENTS_ACTION_CALLBACK_PREFIX}"
                        f"{appointment_id}:{ADMIN_APPOINTMENTS_ACTION_TIME_KEY}"
                    ),
                ),
            ],
            [
                InlineKeyboardButton(
                    text=ADMIN_APPOINTMENTS_ACTION_OFFERS,
                    callback_data=(
                        f"{ADMIN_APPOINTMENTS_ACTION_CALLBACK_PREFIX}"
                        f"{appointment_id}:{ADMIN_APPOINTMENTS_ACTION_OFFERS_KEY}"
                    ),
                ),
            ],
            [
                InlineKeyboardButton(
                    text=ADMIN_SCHEDULE_BACK_DAY,
                    callback_data=(f"{ADMIN_APPOINTMENTS_BACK_DAY_CALLBACK_PREFIX}{day.isoformat()}"),
                ),
            ],
        ],
    )


def build_appointments_delete_details_keyboard(
    appointment_id: int,
    day: date,
) -> InlineKeyboardMarkup:
    """Build delete action for a selected appointment."""
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [
                InlineKeyboardButton(
                    text=ADMIN_APPOINTMENTS_DELETE,
                    callback_data=(f"{ADMIN_APPOINTMENTS_DELETE_CALLBACK_PREFIX}{appointment_id}"),
                ),
            ],
            [
                InlineKeyboardButton(
                    text=ADMIN_SCHEDULE_BACK_DAY,
                    callback_data=(f"{ADMIN_APPOINTMENTS_BACK_DAY_CALLBACK_PREFIX}{day.isoformat()}"),
                ),
            ],
        ],
    )


def build_appointments_delete_confirm_keyboard(
    appointment_id: int,
) -> InlineKeyboardMarkup:
    """Build yes/no confirmation for deleting an appointment."""
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [
                InlineKeyboardButton(
                    text=ADMIN_APPOINTMENTS_DELETE_YES,
                    callback_data=(
                        f"{ADMIN_APPOINTMENTS_DELETE_CONFIRM_CALLBACK_PREFIX}"
                        f"{appointment_id}:{ADMIN_APPOINTMENTS_DELETE_YES_KEY}"
                    ),
                ),
                InlineKeyboardButton(
                    text=ADMIN_APPOINTMENTS_DELETE_NO,
                    callback_data=(
                        f"{ADMIN_APPOINTMENTS_DELETE_CONFIRM_CALLBACK_PREFIX}"
                        f"{appointment_id}:{ADMIN_APPOINTMENTS_DELETE_NO_KEY}"
                    ),
                ),
            ],
        ],
    )
