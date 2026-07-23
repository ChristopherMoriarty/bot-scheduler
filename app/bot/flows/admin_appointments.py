from datetime import date, datetime
from zoneinfo import ZoneInfo

from aiogram.fsm.context import FSMContext
from aiogram.types import Message

from app.bot.keyboards.admin_appointments import (
    build_appointments_day_keyboard,
    build_appointments_days_keyboard,
    build_appointments_delete_confirm_keyboard,
    build_appointments_delete_details_keyboard,
    build_appointments_edit_details_keyboard,
    build_appointments_menu_keyboard,
)
from app.bot.keyboards.my_appointments import build_appointment_conflict_keyboard
from app.bot.states.admin_appointments import AdminAppointmentsStates
from app.core.constants import (
    ADMIN_APPOINTMENTS_ACTIONS_PROMPT,
    ADMIN_APPOINTMENTS_DELETE_CONFIRM,
    ADMIN_APPOINTMENTS_DELETE_TITLE,
    ADMIN_APPOINTMENTS_DAYS_PER_PAGE,
    ADMIN_APPOINTMENTS_EDIT_TITLE,
    ADMIN_APPOINTMENTS_EMPTY_DAYS,
    ADMIN_APPOINTMENTS_HORIZON_DAYS,
    ADMIN_APPOINTMENTS_TITLE,
    ADMIN_SCHEDULE_DAY_EMPTY,
    ADMIN_SCHEDULE_DAY_TITLE,
    ADMIN_SCHEDULE_NOT_FOUND,
    MY_APPOINTMENTS_SLOT_CONFLICT,
)
from app.core.settings import settings
from app.exceptions.appointment import AppointmentNotFoundError
from app.services.appointments import AppointmentService


MODE_EDIT = "edit"
MODE_DELETE = "delete"


def _today() -> date:
    return datetime.now(tz=ZoneInfo(settings.scheduler.timezone)).date()


async def show_appointments_menu(
    message: Message,
    *,
    state: FSMContext,
) -> None:
    """Show appointments submenu reply keyboard."""
    await state.set_state(AdminAppointmentsStates.menu)
    await message.answer(
        ADMIN_APPOINTMENTS_TITLE,
        reply_markup=build_appointments_menu_keyboard(),
    )


async def show_manage_days(
    *,
    message: Message,
    state: FSMContext,
    appointment_service: AppointmentService,
    mode: str,
    page: int = 0,
    edit: bool = False,
) -> None:
    """Show days that have appointments for edit/delete mode."""
    today = _today()
    days, has_next = await appointment_service.list_schedule_days(
        page=max(page, 0),
        page_size=ADMIN_APPOINTMENTS_DAYS_PER_PAGE,
        horizon_days=ADMIN_APPOINTMENTS_HORIZON_DAYS,
        from_day=today,
        workdays=settings.schedule.workdays,
        only_with_appointments=True,
    )
    await state.set_state(AdminAppointmentsStates.days)
    await state.update_data(
        appointments_mode=mode,
        appointments_page=page,
        appointments_day=None,
    )

    title = ADMIN_APPOINTMENTS_EDIT_TITLE if mode == MODE_EDIT else ADMIN_APPOINTMENTS_DELETE_TITLE
    if not days:
        if edit:
            await message.edit_text(ADMIN_APPOINTMENTS_EMPTY_DAYS)
        else:
            await message.answer(ADMIN_APPOINTMENTS_EMPTY_DAYS)
        return

    keyboard = build_appointments_days_keyboard(
        days,
        appointment_service=appointment_service,
        page=max(page, 0),
        has_next_page=has_next,
        today=today,
    )
    if edit:
        await message.edit_text(title, reply_markup=keyboard)
    else:
        await message.answer(title, reply_markup=keyboard)


async def show_manage_day(
    *,
    message: Message,
    state: FSMContext,
    appointment_service: AppointmentService,
    day: date,
) -> None:
    """Show appointments for a selected day in manage mode."""
    appointments = await appointment_service.list_for_day(day=day)
    await state.set_state(AdminAppointmentsStates.day)
    await state.update_data(appointments_day=day.isoformat())

    day_label = appointment_service.format_schedule_day_label(day, today=_today())
    text = (
        ADMIN_SCHEDULE_DAY_EMPTY.format(day=day_label)
        if not appointments
        else ADMIN_SCHEDULE_DAY_TITLE.format(day=day_label)
    )
    await message.edit_text(
        text,
        reply_markup=build_appointments_day_keyboard(
            appointments,
            appointment_service=appointment_service,
        ),
    )


async def show_manage_appointment(
    *,
    message: Message,
    state: FSMContext,
    appointment_service: AppointmentService,
    appointment_id: int,
) -> None:
    """Show appointment details with edit or delete actions."""
    data = await state.get_data()
    mode = data.get("appointments_mode") or MODE_EDIT
    try:
        appointment = await appointment_service.get_by_id(appointment_id=appointment_id)
    except AppointmentNotFoundError:
        await message.edit_text(ADMIN_SCHEDULE_NOT_FOUND)
        return

    timezone = ZoneInfo(settings.scheduler.timezone)
    local = appointment.scheduled_at
    local = local.replace(tzinfo=timezone) if local.tzinfo is None else local.astimezone(timezone)
    local_day = local.date()
    details = appointment_service.format_admin_details(appointment)

    await state.set_state(AdminAppointmentsStates.details)
    await state.update_data(
        editing_appointment_id=appointment_id,
        appointments_day=local_day.isoformat(),
        client_user_id=appointment.user_id,
    )

    if mode == MODE_DELETE:
        await message.edit_text(
            details,
            reply_markup=build_appointments_delete_details_keyboard(
                appointment_id,
                local_day,
            ),
        )
        return

    await message.edit_text(
        f"{details}\n\n{ADMIN_APPOINTMENTS_ACTIONS_PROMPT}",
        reply_markup=build_appointments_edit_details_keyboard(
            appointment_id,
            local_day,
        ),
    )


async def show_delete_confirm(
    *,
    message: Message,
    state: FSMContext,
    appointment_id: int,
) -> None:
    """Ask admin to confirm appointment deletion."""
    await state.set_state(AdminAppointmentsStates.delete_confirm)
    await message.edit_text(
        ADMIN_APPOINTMENTS_DELETE_CONFIRM,
        reply_markup=build_appointments_delete_confirm_keyboard(appointment_id),
    )


async def show_admin_offers_conflict(
    *,
    message: Message,
    state: FSMContext,
    appointment_id: int,
    pending_offer_ids: list[int],
) -> None:
    """Ask whether to pick a new slot after offers no longer fit."""
    await state.set_state(AdminAppointmentsStates.conflict)
    await state.update_data(pending_offer_ids=pending_offer_ids)
    await message.edit_text(
        MY_APPOINTMENTS_SLOT_CONFLICT,
        reply_markup=build_appointment_conflict_keyboard(appointment_id),
    )
