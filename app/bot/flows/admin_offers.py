from aiogram.fsm.context import FSMContext
from aiogram.types import Message

from app.bot.keyboards.offers import build_offers_panel_keyboard
from app.core.constants import ADMIN_NO_OFFERS
from app.services.offers import OfferService
from app.services.offers.mappers import format_offers_list


async def show_offers_panel(
    message: Message,
    *,
    offer_service: OfferService,
    state: FSMContext | None = None,
    edit: bool = False,
) -> None:
    """Show offers catalog with add/delete inline actions."""
    if state is not None:
        await state.clear()
    offers = await offer_service.list_offers()
    text = format_offers_list(offers) if offers else ADMIN_NO_OFFERS
    keyboard = build_offers_panel_keyboard(offers)
    if edit:
        await message.edit_text(text, reply_markup=keyboard)
        return
    await message.answer(text, reply_markup=keyboard)
