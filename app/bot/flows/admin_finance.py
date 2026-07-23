from aiogram.fsm.context import FSMContext
from aiogram.types import Message

from app.bot.keyboards.admin_finance import (
    build_finance_month_keyboard,
    build_finance_months_keyboard,
    build_finance_years_keyboard,
)
from app.bot.states.admin_finance import AdminFinanceStates
from app.core.constants import (
    ADMIN_FINANCE_EMPTY,
    ADMIN_FINANCE_MONTH_TITLE,
    ADMIN_FINANCE_MONTHS_PROMPT,
    ADMIN_FINANCE_TITLE,
    ADMIN_FINANCE_TOTAL,
    ADMIN_FINANCE_YEAR_TITLE,
    ADMIN_FINANCE_YEARS_PROMPT,
)
from app.services.appointments import AppointmentService


async def show_finance_overview(
    *,
    message: Message,
    state: FSMContext,
    appointment_service: AppointmentService,
    edit: bool = False,
) -> None:
    """Show total earnings and years that have past appointments."""
    total, years = await appointment_service.get_finance_overview()
    await state.set_state(AdminFinanceStates.years)
    await state.update_data(finance_year=None)

    if not years:
        text = f"{ADMIN_FINANCE_TITLE}\n\n{ADMIN_FINANCE_EMPTY}"
        if edit:
            await message.edit_text(text)
        else:
            await message.answer(text)
        return

    amount = appointment_service.format_money(total)
    text = f"{ADMIN_FINANCE_TITLE}\n{ADMIN_FINANCE_TOTAL.format(amount=amount)}\n\n{ADMIN_FINANCE_YEARS_PROMPT}"
    keyboard = build_finance_years_keyboard(
        years,
        appointment_service=appointment_service,
    )
    if edit:
        await message.edit_text(text, reply_markup=keyboard)
    else:
        await message.answer(text, reply_markup=keyboard)


async def show_finance_year(
    *,
    message: Message,
    state: FSMContext,
    appointment_service: AppointmentService,
    year: int,
) -> None:
    """Show months with earnings for a selected year."""
    year_total, months = await appointment_service.list_finance_months(year=year)
    await state.set_state(AdminFinanceStates.months)
    await state.update_data(finance_year=year)

    amount = appointment_service.format_money(year_total)
    text = f"{ADMIN_FINANCE_YEAR_TITLE.format(year=year, amount=amount)}\n\n{ADMIN_FINANCE_MONTHS_PROMPT}"
    await message.edit_text(
        text,
        reply_markup=build_finance_months_keyboard(
            months,
            year=year,
            appointment_service=appointment_service,
        ),
    )


async def show_finance_month(
    *,
    message: Message,
    state: FSMContext,
    appointment_service: AppointmentService,
    year: int,
    month: int,
) -> None:
    """Show earnings for one month."""
    total = await appointment_service.get_finance_month_total(year=year, month=month)
    await state.set_state(AdminFinanceStates.month)
    await state.update_data(finance_year=year, finance_month=month)
    await message.edit_text(
        ADMIN_FINANCE_MONTH_TITLE.format(
            month=appointment_service.format_finance_month_name(month),
            year=year,
            amount=appointment_service.format_money(total),
        ),
        reply_markup=build_finance_month_keyboard(year),
    )
