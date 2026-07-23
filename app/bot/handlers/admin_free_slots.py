from datetime import date

from aiogram import F, Router
from aiogram.fsm.context import FSMContext
from aiogram.types import CallbackQuery, Message

from app.bot.callbacks.parsers import parse_int_suffix
from app.bot.filters.admin import IsAdmin
from app.bot.flows.admin_free_slots import show_free_slots_day, show_free_slots_days
from app.bot.states.admin_free_slots import AdminFreeSlotsStates
from app.core.constants import (
    ADMIN_FREE_SLOTS_BACK_DAYS_CALLBACK,
    ADMIN_FREE_SLOTS_DAY_CALLBACK_PREFIX,
    ADMIN_FREE_SLOTS_DAY_PAGE_CALLBACK_PREFIX,
    ADMIN_FREE_SLOTS_NOOP_CALLBACK_PREFIX,
    ADMIN_MENU_FREE_SLOTS,
    INVALID_DATE_ALERT,
    INVALID_PAGE_ALERT,
)
from app.services.slots import SlotService


router = Router(name="admin_free_slots")
router.message.filter(IsAdmin())
router.callback_query.filter(IsAdmin())


@router.message(F.text == ADMIN_MENU_FREE_SLOTS)
async def menu_free_slots(
    message: Message,
    state: FSMContext,
    slot_service: SlotService,
) -> None:
    """Open admin free slots days list."""
    await state.clear()
    await show_free_slots_days(
        message=message,
        state=state,
        slot_service=slot_service,
    )


@router.callback_query(
    AdminFreeSlotsStates.days,
    F.data.startswith(ADMIN_FREE_SLOTS_DAY_PAGE_CALLBACK_PREFIX),
)
async def callback_free_slots_days_page(
    callback: CallbackQuery,
    state: FSMContext,
    slot_service: SlotService,
) -> None:
    """Paginate free-slots days."""
    try:
        page = parse_int_suffix(
            callback.data or "",
            prefix=ADMIN_FREE_SLOTS_DAY_PAGE_CALLBACK_PREFIX,
        )
    except ValueError:
        await callback.answer(INVALID_PAGE_ALERT, show_alert=True)
        return

    await callback.answer()
    if not isinstance(callback.message, Message):
        return
    await show_free_slots_days(
        message=callback.message,
        state=state,
        slot_service=slot_service,
        page=max(page, 0),
        edit=True,
    )


@router.callback_query(
    AdminFreeSlotsStates.days,
    F.data.startswith(ADMIN_FREE_SLOTS_DAY_CALLBACK_PREFIX),
)
async def callback_free_slots_day(
    callback: CallbackQuery,
    state: FSMContext,
    slot_service: SlotService,
) -> None:
    """Open free times for a selected day."""
    try:
        day = date.fromisoformat(
            (callback.data or "").removeprefix(ADMIN_FREE_SLOTS_DAY_CALLBACK_PREFIX),
        )
    except ValueError:
        await callback.answer(INVALID_DATE_ALERT, show_alert=True)
        return

    await callback.answer()
    if not isinstance(callback.message, Message):
        return
    await show_free_slots_day(
        message=callback.message,
        state=state,
        slot_service=slot_service,
        day=day,
    )


@router.callback_query(
    AdminFreeSlotsStates.day,
    F.data == ADMIN_FREE_SLOTS_BACK_DAYS_CALLBACK,
)
async def callback_free_slots_back_days(
    callback: CallbackQuery,
    state: FSMContext,
    slot_service: SlotService,
) -> None:
    """Return from day slots to the days list."""
    await callback.answer()
    if not isinstance(callback.message, Message):
        return
    data = await state.get_data()
    page = int(data.get("free_slots_page") or 0)
    await show_free_slots_days(
        message=callback.message,
        state=state,
        slot_service=slot_service,
        page=page,
        edit=True,
    )


@router.callback_query(
    AdminFreeSlotsStates.day,
    F.data.startswith(ADMIN_FREE_SLOTS_NOOP_CALLBACK_PREFIX),
)
async def callback_free_slot_noop(callback: CallbackQuery) -> None:
    """Acknowledge informational free-slot time clicks."""
    await callback.answer()
