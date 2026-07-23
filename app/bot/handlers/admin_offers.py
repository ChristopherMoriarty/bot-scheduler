from decimal import Decimal

from aiogram import F, Router
from aiogram.fsm.context import FSMContext
from aiogram.types import CallbackQuery, Message

from app.bot.filters.admin import IsAdmin
from app.bot.flows.admin import show_admin_menu
from app.bot.flows.admin_offers import show_offers_panel
from app.bot.keyboards.offers import build_offers_back_keyboard
from app.bot.states.offers import AdminOffersStates
from app.core.constants import (
    ADMIN_MENU_OFFERS,
    ADMIN_OFFER_ADDED,
    ADMIN_OFFER_DELETED,
    ADMIN_OFFER_DURATION_INVALID,
    ADMIN_OFFER_DURATION_PROMPT,
    ADMIN_OFFER_NAME_INVALID,
    ADMIN_OFFER_NAME_PROMPT,
    ADMIN_OFFER_PRICE_INVALID,
    ADMIN_OFFER_PRICE_PROMPT,
    ADMIN_OFFERS_ADD_CALLBACK_PREFIX,
    ADMIN_OFFERS_BACK,
    INVALID_CHOICE_ALERT,
    INVALID_ID_ALERT,
    OFFER_DELETE_CALLBACK_PREFIX,
    OFFER_NOT_FOUND_ALERT,
    OFFER_TYPE_EXTRA,
    OFFER_TYPE_MAIN,
)
from app.exceptions.offer import InvalidOfferValueError, OfferNotFoundError
from app.services.appointments import AppointmentService
from app.services.offers import OfferService
from app.services.offers.mappers import format_offer_line


router = Router(name="admin_offers")
router.message.filter(IsAdmin())
router.callback_query.filter(IsAdmin())


@router.message(F.text == ADMIN_MENU_OFFERS)
async def menu_offers(
    message: Message,
    state: FSMContext,
    offer_service: OfferService,
) -> None:
    """Open offers management panel."""
    await show_offers_panel(
        message,
        offer_service=offer_service,
        state=state,
    )


@router.callback_query(F.data.startswith(ADMIN_OFFERS_ADD_CALLBACK_PREFIX))
async def callback_add_offer(callback: CallbackQuery, state: FSMContext) -> None:
    """Start offer creation for main or extra type."""
    raw_type = (callback.data or "").removeprefix(ADMIN_OFFERS_ADD_CALLBACK_PREFIX)
    if raw_type not in {OFFER_TYPE_MAIN, OFFER_TYPE_EXTRA}:
        await callback.answer(INVALID_CHOICE_ALERT, show_alert=True)
        return

    await state.set_state(AdminOffersStates.name)
    await state.update_data(is_extra=raw_type == OFFER_TYPE_EXTRA)
    await callback.answer()
    if not isinstance(callback.message, Message):
        return
    await callback.message.edit_reply_markup(reply_markup=None)
    await callback.message.answer(
        ADMIN_OFFER_NAME_PROMPT,
        reply_markup=build_offers_back_keyboard(),
    )


@router.message(AdminOffersStates.name, F.text == ADMIN_OFFERS_BACK)
@router.message(AdminOffersStates.price, F.text == ADMIN_OFFERS_BACK)
@router.message(AdminOffersStates.duration, F.text == ADMIN_OFFERS_BACK)
async def offers_add_back(
    message: Message,
    state: FSMContext,
    appointment_service: AppointmentService,
    offer_service: OfferService,
) -> None:
    """Cancel offer creation and restore admin menu + offers panel."""
    await show_admin_menu(
        message,
        appointment_service=appointment_service,
        state=state,
    )
    await show_offers_panel(message, offer_service=offer_service)


@router.message(AdminOffersStates.name, F.text)
async def process_offer_name(
    message: Message,
    state: FSMContext,
    offer_service: OfferService,
) -> None:
    """Validate offer name and ask for price."""
    try:
        name = offer_service.parse_name(message.text or "")
    except InvalidOfferValueError:
        await message.answer(ADMIN_OFFER_NAME_INVALID)
        return

    await state.update_data(name=name)
    await state.set_state(AdminOffersStates.price)
    await message.answer(ADMIN_OFFER_PRICE_PROMPT)


@router.message(AdminOffersStates.price, F.text)
async def process_offer_price(
    message: Message,
    state: FSMContext,
    offer_service: OfferService,
) -> None:
    """Validate offer price and ask for duration."""
    try:
        price = offer_service.parse_price(message.text or "")
    except InvalidOfferValueError:
        await message.answer(ADMIN_OFFER_PRICE_INVALID)
        return

    await state.update_data(price=str(price))
    await state.set_state(AdminOffersStates.duration)
    await message.answer(ADMIN_OFFER_DURATION_PROMPT)


@router.message(AdminOffersStates.duration, F.text)
async def process_offer_duration(
    message: Message,
    state: FSMContext,
    appointment_service: AppointmentService,
    offer_service: OfferService,
) -> None:
    """Validate duration, create offer and show updated panel."""
    try:
        duration = offer_service.parse_duration(message.text or "")
    except InvalidOfferValueError:
        await message.answer(ADMIN_OFFER_DURATION_INVALID)
        return

    data = await state.get_data()
    offer = await offer_service.create_offer(
        name=data["name"],
        price=Decimal(data["price"]),
        duration_minutes=duration,
        is_extra=bool(data.get("is_extra")),
    )
    await message.answer(
        ADMIN_OFFER_ADDED.format(offer_line=format_offer_line(offer)),
    )
    await show_admin_menu(
        message,
        appointment_service=appointment_service,
        state=state,
    )
    await show_offers_panel(message, offer_service=offer_service)


@router.callback_query(F.data.startswith(OFFER_DELETE_CALLBACK_PREFIX))
async def callback_delete_offer(
    callback: CallbackQuery,
    offer_service: OfferService,
) -> None:
    """Delete an offer by inline button and refresh the panel."""
    raw_id = (callback.data or "").removeprefix(OFFER_DELETE_CALLBACK_PREFIX)
    try:
        offer_id = int(raw_id)
    except ValueError:
        await callback.answer(INVALID_ID_ALERT, show_alert=True)
        return

    try:
        await offer_service.delete_offer(offer_id)
    except OfferNotFoundError:
        await callback.answer(OFFER_NOT_FOUND_ALERT, show_alert=True)
        return

    await callback.answer(ADMIN_OFFER_DELETED)
    if not isinstance(callback.message, Message):
        return
    await show_offers_panel(
        callback.message,
        offer_service=offer_service,
        edit=True,
    )
