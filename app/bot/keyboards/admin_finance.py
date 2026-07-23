from aiogram.types import InlineKeyboardButton, InlineKeyboardMarkup

from app.core.constants import (
    ADMIN_FINANCE_BACK_MONTHS,
    ADMIN_FINANCE_BACK_MONTHS_CALLBACK_PREFIX,
    ADMIN_FINANCE_BACK_YEARS,
    ADMIN_FINANCE_BACK_YEARS_CALLBACK,
    ADMIN_FINANCE_MONTH_BUTTON,
    ADMIN_FINANCE_MONTH_CALLBACK_PREFIX,
    ADMIN_FINANCE_YEAR_BUTTON,
    ADMIN_FINANCE_YEAR_CALLBACK_PREFIX,
)
from app.services.appointments import AppointmentService, FinancePeriodSummary


def build_finance_years_keyboard(
    years: list[FinancePeriodSummary],
    *,
    appointment_service: AppointmentService,
) -> InlineKeyboardMarkup:
    """Build year buttons with totals."""
    rows = [
        [
            InlineKeyboardButton(
                text=ADMIN_FINANCE_YEAR_BUTTON.format(
                    year=item.year,
                    amount=appointment_service.format_money(item.total),
                ),
                callback_data=f"{ADMIN_FINANCE_YEAR_CALLBACK_PREFIX}{item.year}",
            ),
        ]
        for item in years
    ]
    return InlineKeyboardMarkup(inline_keyboard=rows)


def build_finance_months_keyboard(
    months: list[FinancePeriodSummary],
    *,
    year: int,
    appointment_service: AppointmentService,
) -> InlineKeyboardMarkup:
    """Build month buttons with totals and back to years."""
    rows = [
        [
            InlineKeyboardButton(
                text=ADMIN_FINANCE_MONTH_BUTTON.format(
                    month=appointment_service.format_finance_month_name(item.month or 0),
                    amount=appointment_service.format_money(item.total),
                ),
                callback_data=(f"{ADMIN_FINANCE_MONTH_CALLBACK_PREFIX}{year}-{item.month:02d}"),
            ),
        ]
        for item in months
        if item.month is not None
    ]
    rows.append(
        [
            InlineKeyboardButton(
                text=ADMIN_FINANCE_BACK_YEARS,
                callback_data=ADMIN_FINANCE_BACK_YEARS_CALLBACK,
            ),
        ],
    )
    return InlineKeyboardMarkup(inline_keyboard=rows)


def build_finance_month_keyboard(year: int) -> InlineKeyboardMarkup:
    """Build back button from month details to months list."""
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [
                InlineKeyboardButton(
                    text=ADMIN_FINANCE_BACK_MONTHS,
                    callback_data=f"{ADMIN_FINANCE_BACK_MONTHS_CALLBACK_PREFIX}{year}",
                ),
            ],
        ],
    )
