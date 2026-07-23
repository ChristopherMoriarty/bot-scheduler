from datetime import date, datetime
from zoneinfo import ZoneInfo

from aiogram.fsm.context import FSMContext
from aiogram.types import Message

from app.bot.keyboards.admin_free_slots import (
    build_free_slots_days_keyboard,
    build_free_slots_times_keyboard,
    format_free_slots_day_label,
)
from app.bot.states.admin_free_slots import AdminFreeSlotsStates
from app.core.constants import (
    ADMIN_FREE_SLOTS_DAY_EMPTY,
    ADMIN_FREE_SLOTS_DAY_TITLE,
    ADMIN_FREE_SLOTS_DAYS_PER_PAGE,
    ADMIN_FREE_SLOTS_HORIZON_DAYS,
    ADMIN_FREE_SLOTS_TITLE,
)
from app.core.settings import settings
from app.services.slots import SlotService


def _today() -> date:
    return datetime.now(tz=ZoneInfo(settings.scheduler.timezone)).date()


async def show_free_slots_days(
    *,
    message: Message,
    state: FSMContext,
    slot_service: SlotService,
    page: int = 0,
    edit: bool = False,
) -> None:
    """Show paginated workdays with free slot counts."""
    today = _today()
    days, has_next = await slot_service.list_admin_free_days(
        page=max(page, 0),
        page_size=ADMIN_FREE_SLOTS_DAYS_PER_PAGE,
        horizon_days=ADMIN_FREE_SLOTS_HORIZON_DAYS,
    )
    await state.set_state(AdminFreeSlotsStates.days)
    await state.update_data(free_slots_page=page)

    keyboard = build_free_slots_days_keyboard(
        days,
        page=max(page, 0),
        has_next_page=has_next,
        today=today,
    )
    if edit:
        await message.edit_text(ADMIN_FREE_SLOTS_TITLE, reply_markup=keyboard)
    else:
        await message.answer(ADMIN_FREE_SLOTS_TITLE, reply_markup=keyboard)


async def show_free_slots_day(
    *,
    message: Message,
    state: FSMContext,
    slot_service: SlotService,
    day: date,
) -> None:
    """Show free time slots for a selected day."""
    slots = await slot_service.list_admin_free_slots_for_day(
        day=day,
        horizon_days=ADMIN_FREE_SLOTS_HORIZON_DAYS,
    )
    await state.set_state(AdminFreeSlotsStates.day)
    await state.update_data(free_slots_day=day.isoformat())

    day_label = format_free_slots_day_label(day, today=_today())
    text = (
        ADMIN_FREE_SLOTS_DAY_EMPTY.format(day=day_label)
        if not slots
        else ADMIN_FREE_SLOTS_DAY_TITLE.format(day=day_label)
    )
    await message.edit_text(
        text,
        reply_markup=build_free_slots_times_keyboard(slots),
    )
