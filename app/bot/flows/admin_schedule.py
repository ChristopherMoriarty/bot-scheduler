from datetime import date, datetime
from zoneinfo import ZoneInfo

from aiogram.fsm.context import FSMContext
from aiogram.types import Message

from app.bot.keyboards.admin_schedule import (
    build_schedule_appointment_details_keyboard,
    build_schedule_day_appointments_keyboard,
    build_schedule_days_keyboard,
)
from app.bot.states.admin_schedule import AdminScheduleStates
from app.core.constants import (
    ADMIN_SCHEDULE_DAY_EMPTY,
    ADMIN_SCHEDULE_DAY_TITLE,
    ADMIN_SCHEDULE_DAYS_PER_PAGE,
    ADMIN_SCHEDULE_NOT_FOUND,
    ADMIN_SCHEDULE_TITLE,
)
from app.core.settings import settings
from app.exceptions.appointment import AppointmentNotFoundError
from app.services.appointments import AppointmentService


def _today() -> date:
    return datetime.now(tz=ZoneInfo(settings.scheduler.timezone)).date()


async def show_schedule_days(
    *,
    message: Message,
    state: FSMContext,
    appointment_service: AppointmentService,
    page: int = 0,
    edit: bool = False,
) -> None:
    """Show paginated list of days with appointment counts."""
    today = _today()
    days, has_next = await appointment_service.list_schedule_days(
        page=max(page, 0),
        page_size=ADMIN_SCHEDULE_DAYS_PER_PAGE,
        horizon_days=settings.schedule.horizon_days,
        from_day=today,
        workdays=settings.schedule.workdays,
    )
    await state.set_state(AdminScheduleStates.days)
    await state.update_data(schedule_days_page=page, schedule_day=None)

    keyboard = build_schedule_days_keyboard(
        days,
        appointment_service=appointment_service,
        page=max(page, 0),
        has_next_page=has_next,
        today=today,
    )
    if edit:
        await message.edit_text(ADMIN_SCHEDULE_TITLE, reply_markup=keyboard)
    else:
        await message.answer(ADMIN_SCHEDULE_TITLE, reply_markup=keyboard)


async def show_schedule_day(
    *,
    message: Message,
    state: FSMContext,
    appointment_service: AppointmentService,
    day: date,
) -> None:
    """Show appointments for a selected day."""
    appointments = await appointment_service.list_for_day(day=day)
    await state.set_state(AdminScheduleStates.day)
    await state.update_data(schedule_day=day.isoformat())

    day_label = appointment_service.format_schedule_day_label(day, today=_today())
    text = (
        ADMIN_SCHEDULE_DAY_EMPTY.format(day=day_label)
        if not appointments
        else ADMIN_SCHEDULE_DAY_TITLE.format(day=day_label)
    )
    await message.edit_text(
        text,
        reply_markup=build_schedule_day_appointments_keyboard(
            appointments,
            appointment_service=appointment_service,
        ),
    )


async def show_schedule_appointment(
    *,
    message: Message,
    state: FSMContext,
    appointment_service: AppointmentService,
    appointment_id: int,
) -> None:
    """Show admin details for one appointment."""
    try:
        appointment = await appointment_service.get_by_id(appointment_id=appointment_id)
    except AppointmentNotFoundError:
        await message.edit_text(ADMIN_SCHEDULE_NOT_FOUND)
        return

    local = appointment.scheduled_at
    timezone = ZoneInfo(settings.scheduler.timezone)
    local = local.replace(tzinfo=timezone) if local.tzinfo is None else local.astimezone(timezone)
    local_day = local.date()

    await state.set_state(AdminScheduleStates.details)
    await state.update_data(schedule_day=local_day.isoformat())
    await message.edit_text(
        appointment_service.format_admin_details(appointment),
        reply_markup=build_schedule_appointment_details_keyboard(local_day),
    )
