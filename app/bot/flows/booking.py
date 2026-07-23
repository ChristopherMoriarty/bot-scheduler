from aiogram.fsm.context import FSMContext
from aiogram.types import Message

from app.bot.keyboards.questionnaire import build_offer_choice_keyboard
from app.bot.states.questionnaire import QuestionnaireStates
from app.core.constants import QUESTIONNAIRE_NO_OFFERS_TEXT, QUESTIONNAIRE_OFFER_PROMPT
from app.models.user import User
from app.services.questionnaire import QuestionnaireService


async def start_booking_flow(
    *,
    message: Message,
    state: FSMContext,
    questionnaire_service: QuestionnaireService,
    user: User | None = None,
) -> None:
    """
    Start offers → extras → time → confirm booking flow.

    When ``user`` has name and phone, they are seeded into FSM so the
    questionnaire skips collecting profile again and ends on confirmation.
    """
    offers = await questionnaire_service.list_available_offers()
    if not offers:
        await message.answer(QUESTIONNAIRE_NO_OFFERS_TEXT)
        return

    data: dict = {
        "selected_offer_ids": [],
        "selected_extra_offer_ids": [],
        "selected_slot_at": None,
        "selected_slot_date": None,
        "selected_duration_minutes": None,
        "pending_offer_ids": None,
    }
    if user is not None and user.name and user.phone:
        data["client_name"] = user.name
        data["client_phone"] = user.phone
    else:
        data["client_name"] = None
        data["client_phone"] = None

    await state.set_state(QuestionnaireStates.select_offer)
    await state.update_data(**data)
    await message.answer(
        QUESTIONNAIRE_OFFER_PROMPT,
        reply_markup=build_offer_choice_keyboard(offers),
    )
