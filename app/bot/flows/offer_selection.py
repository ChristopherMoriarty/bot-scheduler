"""Shared helpers for main/extra offer multi-select in booking flows."""

from collections.abc import Awaitable, Callable

from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State
from aiogram.types import CallbackQuery, Message

from app.bot.keyboards.questionnaire import (
    build_extra_needed_keyboard,
    build_extra_offer_choice_keyboard,
    build_offer_choice_keyboard,
)
from app.core.constants import (
    EXTRA_NEEDED_CALLBACK_PREFIX,
    EXTRA_NEEDED_NO,
    EXTRA_NEEDED_YES,
    EXTRA_OFFER_SELECT_CALLBACK_PREFIX,
    INVALID_CHOICE_ALERT,
    INVALID_ID_ALERT,
    OFFER_NOT_FOUND_ALERT,
    OFFER_SELECT_CALLBACK_PREFIX,
    QUESTIONNAIRE_EXTRA_NEEDED_PROMPT,
    QUESTIONNAIRE_EXTRA_OFFER_PROMPT,
    QUESTIONNAIRE_SELECT_AT_LEAST_ONE,
    QUESTIONNAIRE_SELECTED_PREFIX,
)
from app.exceptions.offer import OfferNotFoundError
from app.services.questionnaire import QuestionnaireService


ContinueAfterExtras = Callable[[Message, FSMContext], Awaitable[None]]


async def get_selected_ids(state: FSMContext, key: str) -> list[int]:
    """Read a list of int ids from FSM data."""
    data = await state.get_data()
    return list(data.get(key) or [])


async def toggle_main_offer(
    *,
    callback: CallbackQuery,
    state: FSMContext,
    questionnaire_service: QuestionnaireService,
) -> None:
    """Toggle a main offer and refresh the inline keyboard."""
    raw_id = (callback.data or "").removeprefix(OFFER_SELECT_CALLBACK_PREFIX)
    try:
        offer_id = int(raw_id)
    except ValueError:
        await callback.answer(INVALID_ID_ALERT, show_alert=True)
        return

    try:
        await questionnaire_service.resolve_selected_offer(offer_id)
    except OfferNotFoundError:
        await callback.answer(OFFER_NOT_FOUND_ALERT, show_alert=True)
        return

    selected_ids = questionnaire_service.toggle_selected_id(
        await get_selected_ids(state, "selected_offer_ids"),
        offer_id,
    )
    await state.update_data(selected_offer_ids=selected_ids)
    await callback.answer()
    if not isinstance(callback.message, Message):
        return
    offers = await questionnaire_service.list_available_offers()
    await callback.message.edit_reply_markup(
        reply_markup=build_offer_choice_keyboard(offers, selected_ids),
    )


async def finish_main_offers_or_alert(
    *,
    callback: CallbackQuery,
    state: FSMContext,
    questionnaire_service: QuestionnaireService,
) -> str | None:
    """
    Validate main offers selection.

    Returns formatted selected text, or None when the callback was answered with an alert.
    """
    selected_ids = await get_selected_ids(state, "selected_offer_ids")
    if not selected_ids:
        await callback.answer(QUESTIONNAIRE_SELECT_AT_LEAST_ONE, show_alert=True)
        return None
    offers = await questionnaire_service.resolve_selected_offers(selected_ids)
    await callback.answer()
    return questionnaire_service.format_selected_offers(offers)


async def prompt_extra_needed(
    *,
    message: Message,
    state: FSMContext,
    selected_text: str,
    extra_needed_state: State,
) -> None:
    """Ask whether extra services are needed after main offers."""
    await state.set_state(extra_needed_state)
    await message.edit_text(
        f"{QUESTIONNAIRE_SELECTED_PREFIX.format(selected_text=selected_text)}\n\n{QUESTIONNAIRE_EXTRA_NEEDED_PROMPT}",
        reply_markup=build_extra_needed_keyboard(),
    )


async def handle_extra_needed(
    *,
    callback: CallbackQuery,
    state: FSMContext,
    questionnaire_service: QuestionnaireService,
    extra_select_state: State,
    on_continue: ContinueAfterExtras,
    preserve_existing_extras: bool = False,
    empty_extras_notice: str | None = None,
) -> None:
    """Route extra-needed yes/no to selection or continuation."""
    choice = (callback.data or "").removeprefix(EXTRA_NEEDED_CALLBACK_PREFIX)
    if choice not in {EXTRA_NEEDED_YES, EXTRA_NEEDED_NO}:
        await callback.answer(INVALID_CHOICE_ALERT, show_alert=True)
        return

    await callback.answer()
    if not isinstance(callback.message, Message):
        return

    if choice == EXTRA_NEEDED_NO:
        await state.update_data(selected_extra_offer_ids=[])
        await on_continue(callback.message, state)
        return

    extra_offers = await questionnaire_service.list_available_extra_offers()
    if not extra_offers:
        await state.update_data(selected_extra_offer_ids=[])
        if empty_extras_notice:
            await callback.message.edit_text(empty_extras_notice)
        await on_continue(callback.message, state)
        return

    if preserve_existing_extras:
        data = await state.get_data()
        selected_extra = list(data.get("selected_extra_offer_ids") or [])
    else:
        await state.update_data(selected_extra_offer_ids=[])
        selected_extra = []

    await state.set_state(extra_select_state)
    await callback.message.edit_text(
        QUESTIONNAIRE_EXTRA_OFFER_PROMPT,
        reply_markup=build_extra_offer_choice_keyboard(extra_offers, selected_extra),
    )


async def toggle_extra_offer(
    *,
    callback: CallbackQuery,
    state: FSMContext,
    questionnaire_service: QuestionnaireService,
) -> None:
    """Toggle an extra offer and refresh the inline keyboard."""
    raw_id = (callback.data or "").removeprefix(EXTRA_OFFER_SELECT_CALLBACK_PREFIX)
    try:
        offer_id = int(raw_id)
    except ValueError:
        await callback.answer(INVALID_ID_ALERT, show_alert=True)
        return

    try:
        await questionnaire_service.resolve_selected_extra_offer(offer_id)
    except OfferNotFoundError:
        await callback.answer(OFFER_NOT_FOUND_ALERT, show_alert=True)
        return

    selected_ids = questionnaire_service.toggle_selected_id(
        await get_selected_ids(state, "selected_extra_offer_ids"),
        offer_id,
    )
    await state.update_data(selected_extra_offer_ids=selected_ids)
    await callback.answer()
    if not isinstance(callback.message, Message):
        return
    offers = await questionnaire_service.list_available_extra_offers()
    await callback.message.edit_reply_markup(
        reply_markup=build_extra_offer_choice_keyboard(offers, selected_ids),
    )


async def finish_extra_offers_or_alert(
    *,
    callback: CallbackQuery,
    state: FSMContext,
    questionnaire_service: QuestionnaireService,
) -> bool:
    """Validate extras selection. Returns True when valid and callback answered."""
    selected_ids = await get_selected_ids(state, "selected_extra_offer_ids")
    if not selected_ids:
        await callback.answer(QUESTIONNAIRE_SELECT_AT_LEAST_ONE, show_alert=True)
        return False
    await questionnaire_service.resolve_selected_extra_offers(selected_ids)
    await callback.answer()
    return True
