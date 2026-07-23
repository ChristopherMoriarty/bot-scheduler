from datetime import date

from aiogram import F, Router
from aiogram.fsm.context import FSMContext
from aiogram.types import CallbackQuery, Message

from app.bot.callbacks.parsers import parse_int_suffix
from app.bot.filters.admin import IsAdmin
from app.bot.flows.admin_schedule import (
    show_schedule_appointment,
    show_schedule_day,
    show_schedule_days,
)
from app.bot.states.admin_schedule import AdminScheduleStates
from app.core.constants import (
    ADMIN_MENU_SCHEDULE,
    ADMIN_SCHEDULE_APPT_CALLBACK_PREFIX,
    ADMIN_SCHEDULE_BACK_DAYS_CALLBACK,
    ADMIN_SCHEDULE_BACK_DAY_CALLBACK_PREFIX,
    ADMIN_SCHEDULE_DAY_CALLBACK_PREFIX,
    ADMIN_SCHEDULE_DAY_PAGE_CALLBACK_PREFIX,
    INVALID_DATE_ALERT,
    INVALID_ID_ALERT,
    INVALID_PAGE_ALERT,
)
from app.services.appointments import AppointmentService


router = Router(name="admin_schedule")
router.message.filter(IsAdmin())
router.callback_query.filter(IsAdmin())


@router.message(F.text == ADMIN_MENU_SCHEDULE)
async def menu_schedule(
    message: Message,
    state: FSMContext,
    appointment_service: AppointmentService,
) -> None:
    """Open admin schedule days list."""
    await state.clear()
    await show_schedule_days(
        message=message,
        state=state,
        appointment_service=appointment_service,
    )


@router.callback_query(
    AdminScheduleStates.days,
    F.data.startswith(ADMIN_SCHEDULE_DAY_PAGE_CALLBACK_PREFIX),
)
async def callback_schedule_days_page(
    callback: CallbackQuery,
    state: FSMContext,
    appointment_service: AppointmentService,
) -> None:
    """Paginate schedule days."""
    try:
        page = parse_int_suffix(
            callback.data or "",
            prefix=ADMIN_SCHEDULE_DAY_PAGE_CALLBACK_PREFIX,
        )
    except ValueError:
        await callback.answer(INVALID_PAGE_ALERT, show_alert=True)
        return

    await callback.answer()
    if not isinstance(callback.message, Message):
        return
    await show_schedule_days(
        message=callback.message,
        state=state,
        appointment_service=appointment_service,
        page=max(page, 0),
        edit=True,
    )


@router.callback_query(
    AdminScheduleStates.days,
    F.data.startswith(ADMIN_SCHEDULE_DAY_CALLBACK_PREFIX),
)
async def callback_schedule_day(
    callback: CallbackQuery,
    state: FSMContext,
    appointment_service: AppointmentService,
) -> None:
    """Open appointments for a selected day."""
    try:
        day = date.fromisoformat(
            (callback.data or "").removeprefix(ADMIN_SCHEDULE_DAY_CALLBACK_PREFIX),
        )
    except ValueError:
        await callback.answer(INVALID_DATE_ALERT, show_alert=True)
        return

    await callback.answer()
    if not isinstance(callback.message, Message):
        return
    await show_schedule_day(
        message=callback.message,
        state=state,
        appointment_service=appointment_service,
        day=day,
    )


@router.callback_query(
    AdminScheduleStates.day,
    F.data == ADMIN_SCHEDULE_BACK_DAYS_CALLBACK,
)
@router.callback_query(
    AdminScheduleStates.details,
    F.data == ADMIN_SCHEDULE_BACK_DAYS_CALLBACK,
)
async def callback_back_to_days(
    callback: CallbackQuery,
    state: FSMContext,
    appointment_service: AppointmentService,
) -> None:
    """Return from a day to the days list."""
    await callback.answer()
    if not isinstance(callback.message, Message):
        return
    data = await state.get_data()
    page = int(data.get("schedule_days_page") or 0)
    await show_schedule_days(
        message=callback.message,
        state=state,
        appointment_service=appointment_service,
        page=page,
        edit=True,
    )


@router.callback_query(
    AdminScheduleStates.day,
    F.data.startswith(ADMIN_SCHEDULE_APPT_CALLBACK_PREFIX),
)
async def callback_schedule_appointment(
    callback: CallbackQuery,
    state: FSMContext,
    appointment_service: AppointmentService,
) -> None:
    """Open appointment details from a day list."""
    try:
        appointment_id = parse_int_suffix(
            callback.data or "",
            prefix=ADMIN_SCHEDULE_APPT_CALLBACK_PREFIX,
        )
    except ValueError:
        await callback.answer(INVALID_ID_ALERT, show_alert=True)
        return

    await callback.answer()
    if not isinstance(callback.message, Message):
        return
    await show_schedule_appointment(
        message=callback.message,
        state=state,
        appointment_service=appointment_service,
        appointment_id=appointment_id,
    )


@router.callback_query(
    AdminScheduleStates.details,
    F.data.startswith(ADMIN_SCHEDULE_BACK_DAY_CALLBACK_PREFIX),
)
async def callback_back_to_day(
    callback: CallbackQuery,
    state: FSMContext,
    appointment_service: AppointmentService,
) -> None:
    """Return from appointment details to the day appointments list."""
    try:
        day = date.fromisoformat(
            (callback.data or "").removeprefix(ADMIN_SCHEDULE_BACK_DAY_CALLBACK_PREFIX),
        )
    except ValueError:
        await callback.answer(INVALID_DATE_ALERT, show_alert=True)
        return

    await callback.answer()
    if not isinstance(callback.message, Message):
        return
    await show_schedule_day(
        message=callback.message,
        state=state,
        appointment_service=appointment_service,
        day=day,
    )
