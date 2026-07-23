from datetime import date

from aiogram.types import InlineKeyboardButton, InlineKeyboardMarkup

from app.bot.keyboards.pagination import build_pagination_row
from app.core.constants import (
    ADMIN_SCHEDULE_APPT_CALLBACK_PREFIX,
    ADMIN_SCHEDULE_BACK_DAY,
    ADMIN_SCHEDULE_BACK_DAY_CALLBACK_PREFIX,
    ADMIN_SCHEDULE_BACK_DAYS,
    ADMIN_SCHEDULE_BACK_DAYS_CALLBACK,
    ADMIN_SCHEDULE_DAY_CALLBACK_PREFIX,
    ADMIN_SCHEDULE_DAY_PAGE_CALLBACK_PREFIX,
    ADMIN_SCHEDULE_PAGE_NEXT,
    ADMIN_SCHEDULE_PAGE_PREV,
)
from app.models.appointment import Appointment
from app.services.appointments import AppointmentService, ScheduleDaySummary


def build_schedule_days_keyboard(
    days: list[ScheduleDaySummary],
    *,
    appointment_service: AppointmentService,
    page: int,
    has_next_page: bool,
    today: date,
) -> InlineKeyboardMarkup:
    """Build inline keyboard with schedule days and counts."""
    rows = [
        [
            InlineKeyboardButton(
                text=appointment_service.format_schedule_day_button(
                    summary,
                    today=today,
                ),
                callback_data=f"{ADMIN_SCHEDULE_DAY_CALLBACK_PREFIX}{summary.day.isoformat()}",
            ),
        ]
        for summary in days
    ]
    nav = build_pagination_row(
        page=page,
        has_next_page=has_next_page,
        prev_text=ADMIN_SCHEDULE_PAGE_PREV,
        next_text=ADMIN_SCHEDULE_PAGE_NEXT,
        callback_prefix=ADMIN_SCHEDULE_DAY_PAGE_CALLBACK_PREFIX,
    )
    if nav:
        rows.append(nav)
    return InlineKeyboardMarkup(inline_keyboard=rows)


def build_schedule_day_appointments_keyboard(
    appointments: list[Appointment],
    *,
    appointment_service: AppointmentService,
) -> InlineKeyboardMarkup:
    """Build inline keyboard with appointments for one day."""
    rows = [
        [
            InlineKeyboardButton(
                text=appointment_service.format_schedule_appointment_button(
                    appointment,
                ),
                callback_data=f"{ADMIN_SCHEDULE_APPT_CALLBACK_PREFIX}{appointment.id}",
            ),
        ]
        for appointment in appointments
    ]
    rows.append(
        [
            InlineKeyboardButton(
                text=ADMIN_SCHEDULE_BACK_DAYS,
                callback_data=ADMIN_SCHEDULE_BACK_DAYS_CALLBACK,
            ),
        ],
    )
    return InlineKeyboardMarkup(inline_keyboard=rows)


def build_schedule_appointment_details_keyboard(day: date) -> InlineKeyboardMarkup:
    """Build back button from appointment details to the day list."""
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [
                InlineKeyboardButton(
                    text=ADMIN_SCHEDULE_BACK_DAY,
                    callback_data=(f"{ADMIN_SCHEDULE_BACK_DAY_CALLBACK_PREFIX}{day.isoformat()}"),
                ),
            ],
        ],
    )
