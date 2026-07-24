from datetime import datetime

from aiogram.fsm.context import FSMContext
from aiogram.types import Message

from app.bot.flows.slots import collect_selected_offer_ids, start_slot_date_selection
from app.bot.keyboards.questionnaire import (
    build_confirmation_keyboard,
    build_offer_choice_keyboard,
)
from app.bot.states.admin_booking import AdminBookingStates
from app.core.constants import (
    ADMIN_BOOKING_INCOMPLETE,
    ADMIN_BOOKING_NAME_PROMPT,
    QUESTIONNAIRE_NO_OFFERS_TEXT,
    QUESTIONNAIRE_OFFER_PROMPT,
)
from app.core.settings import settings
from app.services.questionnaire import QuestionnaireService
from app.services.slots import SlotService


async def start_admin_booking_flow(
    *,
    message: Message,
    state: FSMContext,
) -> None:
    """Start admin booking: name → phone → notes → offers → extras → time → confirm."""
    await state.set_state(AdminBookingStates.enter_name)
    await state.update_data(
        selected_offer_ids=[],
        selected_extra_offer_ids=[],
        selected_slot_at=None,
        selected_slot_date=None,
        selected_duration_minutes=None,
        pending_offer_ids=None,
        client_name=None,
        client_phone=None,
        client_notes=None,
    )
    await message.answer(ADMIN_BOOKING_NAME_PROMPT)


async def show_admin_booking_offers(
    *,
    message: Message,
    state: FSMContext,
    questionnaire_service: QuestionnaireService,
) -> None:
    """Show main offers multi-select after client profile is collected."""
    offers = await questionnaire_service.list_available_offers()
    if not offers:
        await message.answer(QUESTIONNAIRE_NO_OFFERS_TEXT)
        await state.clear()
        return

    await state.set_state(AdminBookingStates.select_offer)
    await message.answer(
        QUESTIONNAIRE_OFFER_PROMPT,
        reply_markup=build_offer_choice_keyboard(offers),
    )


async def show_admin_booking_confirmation(
    *,
    message: Message,
    state: FSMContext,
    questionnaire_service: QuestionnaireService,
) -> None:
    """Show booking summary and ask for final confirmation."""
    data = await state.get_data()
    name = data.get("client_name")
    phone = data.get("client_phone")
    notes = data.get("client_notes")
    slot_raw = data.get("selected_slot_at")
    duration = data.get("selected_duration_minutes")
    if not name or (not phone and not notes) or not slot_raw or duration is None:
        await message.answer(ADMIN_BOOKING_INCOMPLETE)
        await state.clear()
        return

    summary = await questionnaire_service.format_confirmation_summary(
        name=name,
        phone=phone or "—",
        notes=notes,
        slot_at=datetime.fromisoformat(slot_raw),
        duration_minutes=int(duration),
        main_offer_ids=list(data.get("selected_offer_ids") or []),
        extra_offer_ids=list(data.get("selected_extra_offer_ids") or []),
        timezone=settings.scheduler.timezone,
        include_profile_note=False,
    )
    await state.set_state(AdminBookingStates.confirm)
    await message.answer(summary, reply_markup=build_confirmation_keyboard())


async def clear_admin_booking_slot(state: FSMContext) -> None:
    """Clear selected slot fields in FSM."""
    await state.update_data(
        selected_slot_at=None,
        selected_slot_date=None,
        selected_duration_minutes=None,
    )


async def continue_admin_booking_after_services(
    *,
    message: Message,
    state: FSMContext,
    slot_service: SlotService,
    questionnaire_service: QuestionnaireService,
) -> None:
    """After offers/extras change: confirm if slot still fits, otherwise pick time."""
    data = await state.get_data()
    offer_ids = collect_selected_offer_ids(data)
    duration = await slot_service.calculate_visit_duration_minutes(offer_ids)
    slot_raw = data.get("selected_slot_at")
    if slot_raw:
        selected_slot = datetime.fromisoformat(slot_raw)
        available = await slot_service.list_slots_for_day(
            day=selected_slot.date(),
            offer_ids=offer_ids,
        )
        if selected_slot in available:
            await state.update_data(selected_duration_minutes=duration)
            await show_admin_booking_confirmation(
                message=message,
                state=state,
                questionnaire_service=questionnaire_service,
            )
            return

    await clear_admin_booking_slot(state)
    await start_slot_date_selection(
        message=message,
        state=state,
        slot_service=slot_service,
        offer_ids=offer_ids,
        date_state=AdminBookingStates.select_date,
    )
