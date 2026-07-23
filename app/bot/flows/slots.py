from datetime import date, datetime
from zoneinfo import ZoneInfo

from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State
from aiogram.types import Message

from app.bot.keyboards.slots import build_slot_dates_keyboard, build_slot_times_keyboard
from app.bot.states.questionnaire import QuestionnaireStates
from app.core.constants import (
    QUESTIONNAIRE_DATE_PROMPT,
    QUESTIONNAIRE_NO_SLOTS_TEXT,
    QUESTIONNAIRE_TIME_PROMPT,
    SLOT_DATES_PER_PAGE,
)
from app.core.settings import settings
from app.services.slots import SlotService


async def start_slot_date_selection(
    *,
    message: Message,
    state: FSMContext,
    slot_service: SlotService,
    offer_ids: list[int],
    page: int = 0,
    exclude_appointment_id: int | None = None,
    date_state: State | None = None,
) -> None:
    """Show available dates for selected offers without creating appointments."""
    timezone = ZoneInfo(settings.scheduler.timezone)
    today = datetime.now(tz=timezone).date()
    days, has_next = await slot_service.list_available_days(
        offer_ids=offer_ids,
        page=page,
        page_size=SLOT_DATES_PER_PAGE,
        exclude_appointment_id=exclude_appointment_id,
    )

    if page == 0 and not days:
        await message.edit_text(QUESTIONNAIRE_NO_SLOTS_TEXT)
        return

    await state.set_state(date_state or QuestionnaireStates.select_date)
    await state.update_data(
        slot_date_page=page,
        exclude_appointment_id=exclude_appointment_id,
        slot_offer_ids=offer_ids,
    )
    await message.edit_text(
        QUESTIONNAIRE_DATE_PROMPT,
        reply_markup=build_slot_dates_keyboard(
            days,
            today=today,
            page=page,
            has_next_page=has_next,
        ),
    )


async def show_slot_times_for_day(
    *,
    message: Message,
    state: FSMContext,
    slot_service: SlotService,
    day: date,
    offer_ids: list[int],
    time_state: State,
    date_state: State | None = None,
    exclude_appointment_id: int | None = None,
) -> bool:
    """
    Show times for a day, or refresh dates when that day has no slots.

    Returns True when times were shown.
    """
    slots = await slot_service.list_slots_for_day(
        day=day,
        offer_ids=offer_ids,
        exclude_appointment_id=exclude_appointment_id,
    )
    if not slots:
        data = await state.get_data()
        await start_slot_date_selection(
            message=message,
            state=state,
            slot_service=slot_service,
            offer_ids=offer_ids,
            page=int(data.get("slot_date_page") or 0),
            exclude_appointment_id=exclude_appointment_id,
            date_state=date_state,
        )
        return False

    await state.set_state(time_state)
    await state.update_data(selected_slot_date=day.isoformat())
    await message.edit_text(
        QUESTIONNAIRE_TIME_PROMPT,
        reply_markup=build_slot_times_keyboard(slots),
    )
    return True


def parse_slot_time_payload(payload: str) -> datetime:
    """Parse compact callback payload YYYYMMDD:HHMM into timezone-aware datetime."""
    day_raw, time_raw = payload.split(":", maxsplit=1)
    day = date(int(day_raw[0:4]), int(day_raw[4:6]), int(day_raw[6:8]))
    hour = int(time_raw[0:2])
    minute = int(time_raw[2:4])
    timezone = ZoneInfo(settings.scheduler.timezone)
    return datetime(day.year, day.month, day.day, hour, minute, tzinfo=timezone)


def collect_selected_offer_ids(data: dict) -> list[int]:
    """Merge main and extra selected offer ids from FSM data."""
    main_ids = list(data.get("selected_offer_ids") or [])
    extra_ids = list(data.get("selected_extra_offer_ids") or [])
    return [*main_ids, *extra_ids]


def resolve_exclude_appointment_id(data: dict) -> int | None:
    """Read exclude/editing appointment id from FSM data."""
    raw = data.get("exclude_appointment_id") or data.get("editing_appointment_id")
    return int(raw) if raw is not None else None


def resolve_slot_offer_ids(data: dict) -> list[int]:
    """Resolve offer ids used for slot calculation from FSM data."""
    return list(
        data.get("pending_offer_ids") or data.get("slot_offer_ids") or collect_selected_offer_ids(data),
    )
