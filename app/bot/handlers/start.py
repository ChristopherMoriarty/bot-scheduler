from aiogram import Router
from aiogram.filters import CommandStart
from aiogram.fsm.context import FSMContext
from aiogram.types import Message

from app.bot.flows.booking import start_booking_flow
from app.bot.handlers.menu import show_client_menu
from app.services.questionnaire import QuestionnaireService
from app.services.users import UserService
from app.utils.greeting import build_start_greeting


router = Router(name="start")


@router.message(CommandStart())
async def cmd_start(
    message: Message,
    state: FSMContext,
    user_service: UserService,
    questionnaire_service: QuestionnaireService,
) -> None:
    """Resolve the user first, then greet and continue the questionnaire if needed."""
    await state.clear()

    if message.from_user is None:
        return

    user = await user_service.get_or_create_from_telegram(
        telegram_id=message.from_user.id,
        username=message.from_user.username,
    )
    is_new_user = user_service.needs_questionnaire(user)
    await message.answer(
        build_start_greeting(
            is_new_user=is_new_user,
            name=user.name,
        ),
    )

    if not is_new_user:
        await show_client_menu(message)
        return

    await start_booking_flow(
        message=message,
        state=state,
        questionnaire_service=questionnaire_service,
    )
