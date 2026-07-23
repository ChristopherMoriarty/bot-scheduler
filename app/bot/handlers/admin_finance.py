from aiogram import F, Router
from aiogram.fsm.context import FSMContext
from aiogram.types import CallbackQuery, Message

from app.bot.callbacks.parsers import parse_int_suffix
from app.bot.filters.admin import IsAdmin
from app.bot.flows.admin_finance import (
    show_finance_month,
    show_finance_overview,
    show_finance_year,
)
from app.bot.states.admin_finance import AdminFinanceStates
from app.core.constants import (
    ADMIN_FINANCE_BACK_MONTHS_CALLBACK_PREFIX,
    ADMIN_FINANCE_BACK_YEARS_CALLBACK,
    ADMIN_FINANCE_MONTH_CALLBACK_PREFIX,
    ADMIN_FINANCE_YEAR_CALLBACK_PREFIX,
    ADMIN_MENU_FINANCE,
    INVALID_CHOICE_ALERT,
    INVALID_PAGE_ALERT,
)
from app.services.appointments import AppointmentService


router = Router(name="admin_finance")
router.message.filter(IsAdmin())
router.callback_query.filter(IsAdmin())


@router.message(F.text == ADMIN_MENU_FINANCE)
async def menu_finance(
    message: Message,
    state: FSMContext,
    appointment_service: AppointmentService,
) -> None:
    """Open finance overview with total and years."""
    await state.clear()
    await show_finance_overview(
        message=message,
        state=state,
        appointment_service=appointment_service,
    )


@router.callback_query(
    AdminFinanceStates.years,
    F.data.startswith(ADMIN_FINANCE_YEAR_CALLBACK_PREFIX),
)
async def callback_finance_year(
    callback: CallbackQuery,
    state: FSMContext,
    appointment_service: AppointmentService,
) -> None:
    """Open months for a selected year."""
    try:
        year = parse_int_suffix(
            callback.data or "",
            prefix=ADMIN_FINANCE_YEAR_CALLBACK_PREFIX,
        )
    except ValueError:
        await callback.answer(INVALID_PAGE_ALERT, show_alert=True)
        return

    await callback.answer()
    if not isinstance(callback.message, Message):
        return
    await show_finance_year(
        message=callback.message,
        state=state,
        appointment_service=appointment_service,
        year=year,
    )


@router.callback_query(
    AdminFinanceStates.months,
    F.data == ADMIN_FINANCE_BACK_YEARS_CALLBACK,
)
async def callback_finance_back_years(
    callback: CallbackQuery,
    state: FSMContext,
    appointment_service: AppointmentService,
) -> None:
    """Return from months to years overview."""
    await callback.answer()
    if not isinstance(callback.message, Message):
        return
    await show_finance_overview(
        message=callback.message,
        state=state,
        appointment_service=appointment_service,
        edit=True,
    )


@router.callback_query(
    AdminFinanceStates.months,
    F.data.startswith(ADMIN_FINANCE_MONTH_CALLBACK_PREFIX),
)
async def callback_finance_month(
    callback: CallbackQuery,
    state: FSMContext,
    appointment_service: AppointmentService,
) -> None:
    """Open one month earnings."""
    raw = (callback.data or "").removeprefix(ADMIN_FINANCE_MONTH_CALLBACK_PREFIX)
    parts = raw.split("-", maxsplit=1)
    if len(parts) != 2:  # noqa: PLR2004
        await callback.answer(INVALID_CHOICE_ALERT, show_alert=True)
        return
    try:
        year = int(parts[0])
        month = int(parts[1])
    except ValueError:
        await callback.answer(INVALID_CHOICE_ALERT, show_alert=True)
        return
    if not 1 <= month <= 12:  # noqa: PLR2004
        await callback.answer(INVALID_CHOICE_ALERT, show_alert=True)
        return

    await callback.answer()
    if not isinstance(callback.message, Message):
        return
    await show_finance_month(
        message=callback.message,
        state=state,
        appointment_service=appointment_service,
        year=year,
        month=month,
    )


@router.callback_query(
    AdminFinanceStates.month,
    F.data.startswith(ADMIN_FINANCE_BACK_MONTHS_CALLBACK_PREFIX),
)
async def callback_finance_back_months(
    callback: CallbackQuery,
    state: FSMContext,
    appointment_service: AppointmentService,
) -> None:
    """Return from month details to months of that year."""
    try:
        year = parse_int_suffix(
            callback.data or "",
            prefix=ADMIN_FINANCE_BACK_MONTHS_CALLBACK_PREFIX,
        )
    except ValueError:
        await callback.answer(INVALID_PAGE_ALERT, show_alert=True)
        return

    await callback.answer()
    if not isinstance(callback.message, Message):
        return
    await show_finance_year(
        message=callback.message,
        state=state,
        appointment_service=appointment_service,
        year=year,
    )
