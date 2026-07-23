from aiogram.fsm.context import FSMContext
from aiogram.types import Message

from app.bot.keyboards.my_appointments import (
    build_appointment_actions_keyboard,
    build_appointment_conflict_keyboard,
    build_appointments_list_keyboard,
)
from app.bot.states.my_appointments import MyAppointmentsStates
from app.core.constants import (
    MY_APPOINTMENTS_ACTIONS_PROMPT,
    MY_APPOINTMENTS_EMPTY,
    MY_APPOINTMENTS_LIST_TITLE,
    MY_APPOINTMENTS_NOT_FOUND,
    MY_APPOINTMENTS_SLOT_CONFLICT,
)
from app.exceptions.appointment import AppointmentNotFoundError
from app.services.appointments import AppointmentService


async def show_appointments_list(
    *,
    message: Message,
    state: FSMContext,
    appointment_service: AppointmentService,
    user_id: int,
    edit: bool = False,
) -> None:
    """Render upcoming appointments list for a user."""
    appointments = await appointment_service.list_upcoming_for_user(user_id=user_id)
    await state.set_state(MyAppointmentsStates.list)
    await state.update_data(
        editing_appointment_id=None,
        pending_offer_ids=None,
        selected_offer_ids=[],
        selected_extra_offer_ids=[],
    )

    if not appointments:
        text = MY_APPOINTMENTS_EMPTY
        if edit:
            await message.edit_text(text)
        else:
            await message.answer(text)
        return

    keyboard = build_appointments_list_keyboard(
        appointments,
        appointment_service=appointment_service,
    )
    if edit:
        await message.edit_text(MY_APPOINTMENTS_LIST_TITLE, reply_markup=keyboard)
    else:
        await message.answer(MY_APPOINTMENTS_LIST_TITLE, reply_markup=keyboard)


async def show_appointment_details(
    *,
    message: Message,
    state: FSMContext,
    appointment_service: AppointmentService,
    appointment_id: int,
    user_id: int,
) -> None:
    """Render appointment details with edit actions."""
    try:
        appointment = await appointment_service.get_for_user(
            appointment_id=appointment_id,
            user_id=user_id,
        )
    except AppointmentNotFoundError:
        await message.edit_text(MY_APPOINTMENTS_NOT_FOUND)
        return

    await state.set_state(MyAppointmentsStates.details)
    await state.update_data(editing_appointment_id=appointment_id)
    details = appointment_service.format_details(appointment)
    await message.edit_text(
        f"{details}\n\n{MY_APPOINTMENTS_ACTIONS_PROMPT}",
        reply_markup=build_appointment_actions_keyboard(appointment_id),
    )


async def show_offers_conflict(
    *,
    message: Message,
    state: FSMContext,
    appointment_id: int,
    pending_offer_ids: list[int],
) -> None:
    """Ask whether to pick a new slot after offers no longer fit."""
    await state.set_state(MyAppointmentsStates.conflict)
    await state.update_data(pending_offer_ids=pending_offer_ids)
    await message.edit_text(
        MY_APPOINTMENTS_SLOT_CONFLICT,
        reply_markup=build_appointment_conflict_keyboard(appointment_id),
    )
