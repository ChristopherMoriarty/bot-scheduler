from datetime import date

from aiogram import F, Router
from aiogram.fsm.context import FSMContext
from aiogram.types import CallbackQuery, Message

from app.bot.callbacks.parsers import parse_id_action, parse_int_suffix
from app.bot.flows.my_appointments import (
    show_appointment_details,
    show_appointments_list,
    show_offers_conflict,
)
from app.bot.flows.offer_selection import (
    finish_extra_offers_or_alert,
    finish_main_offers_or_alert,
    handle_extra_needed,
    prompt_extra_needed,
    toggle_extra_offer,
    toggle_main_offer,
)
from app.bot.flows.slots import (
    parse_slot_time_payload,
    resolve_exclude_appointment_id,
    resolve_slot_offer_ids,
    show_slot_times_for_day,
    start_slot_date_selection,
)
from app.bot.handlers.menu import show_client_menu
from app.bot.keyboards.questionnaire import build_offer_choice_keyboard
from app.bot.states.my_appointments import MyAppointmentsStates
from app.core.constants import (
    EXTRA_NEEDED_CALLBACK_PREFIX,
    EXTRA_OFFER_SELECT_CALLBACK_PREFIX,
    EXTRA_OFFER_SELECT_DONE_CALLBACK,
    INVALID_CHOICE_ALERT,
    INVALID_DATE_ALERT,
    INVALID_ID_ALERT,
    INVALID_PAGE_ALERT,
    INVALID_TIME_ALERT,
    MY_APPOINTMENT_ACTION_BACK,
    MY_APPOINTMENT_ACTION_OFFERS,
    MY_APPOINTMENT_ACTION_PREFIX,
    MY_APPOINTMENT_ACTION_TIME,
    MY_APPOINTMENT_CALLBACK_PREFIX,
    MY_APPOINTMENT_CONFLICT_KEEP,
    MY_APPOINTMENT_CONFLICT_PREFIX,
    MY_APPOINTMENT_CONFLICT_RESCHEDULE,
    MY_APPOINTMENTS_CANCELLED_EDIT,
    MY_APPOINTMENTS_NOT_FOUND,
    OFFER_SELECT_CALLBACK_PREFIX,
    OFFER_SELECT_DONE_CALLBACK,
    QUESTIONNAIRE_NO_EXTRA_OFFERS_TEXT,
    QUESTIONNAIRE_NO_OFFERS_TEXT,
    QUESTIONNAIRE_NO_SLOTS_FOR_DAY_TEXT,
    QUESTIONNAIRE_OFFER_PROMPT,
    SLOT_DATE_CALLBACK_PREFIX,
    SLOT_DATE_PAGE_CALLBACK_PREFIX,
    SLOT_TAKEN_ALERT,
    SLOT_TIME_CALLBACK_PREFIX,
)
from app.exceptions.appointment import AppointmentNotFoundError
from app.services.appointments import (
    AppointmentService,
    OffersChangeStatus,
    RescheduleStatus,
)
from app.services.notifications import AdminNotifyService, AppointmentNotifyKind
from app.services.questionnaire import QuestionnaireService
from app.services.slots import SlotService
from app.services.users import UserService


router = Router(name="my_appointments")


async def _resolve_user(message_or_callback_user, user_service: UserService):
    return await user_service.get_or_create_from_telegram(
        telegram_id=message_or_callback_user.id,
        username=message_or_callback_user.username,
    )


@router.callback_query(
    MyAppointmentsStates.list,
    F.data.startswith(MY_APPOINTMENT_CALLBACK_PREFIX),
)
async def callback_open_appointment(
    callback: CallbackQuery,
    state: FSMContext,
    user_service: UserService,
    appointment_service: AppointmentService,
) -> None:
    """Open appointment details and actions."""
    try:
        appointment_id = parse_int_suffix(
            callback.data or "",
            prefix=MY_APPOINTMENT_CALLBACK_PREFIX,
        )
    except ValueError:
        await callback.answer(INVALID_ID_ALERT, show_alert=True)
        return

    if callback.from_user is None or not isinstance(callback.message, Message):
        await callback.answer()
        return

    user = await _resolve_user(callback.from_user, user_service)
    await callback.answer()
    await show_appointment_details(
        message=callback.message,
        state=state,
        appointment_service=appointment_service,
        appointment_id=appointment_id,
        user_id=user.id,
    )


@router.callback_query(
    MyAppointmentsStates.details,
    F.data.startswith(MY_APPOINTMENT_ACTION_PREFIX),
)
async def callback_appointment_action(
    callback: CallbackQuery,
    state: FSMContext,
    user_service: UserService,
    appointment_service: AppointmentService,
    questionnaire_service: QuestionnaireService,
    slot_service: SlotService,
) -> None:
    """Handle change-time / change-offers / back actions."""
    try:
        appointment_id, action = parse_id_action(
            callback.data or "",
            prefix=MY_APPOINTMENT_ACTION_PREFIX,
        )
    except ValueError:
        await callback.answer(INVALID_CHOICE_ALERT, show_alert=True)
        return

    if callback.from_user is None or not isinstance(callback.message, Message):
        await callback.answer()
        return

    user = await _resolve_user(callback.from_user, user_service)
    if action == MY_APPOINTMENT_ACTION_BACK:
        await callback.answer()
        await show_appointments_list(
            message=callback.message,
            state=state,
            appointment_service=appointment_service,
            user_id=user.id,
            edit=True,
        )
        return

    try:
        appointment = await appointment_service.get_for_user(
            appointment_id=appointment_id,
            user_id=user.id,
        )
    except AppointmentNotFoundError:
        await callback.answer(MY_APPOINTMENTS_NOT_FOUND, show_alert=True)
        return

    await callback.answer()
    main_ids, extra_ids = appointment_service.split_offer_ids(appointment)
    await state.update_data(
        editing_appointment_id=appointment_id,
        exclude_appointment_id=appointment_id,
        selected_offer_ids=main_ids,
        selected_extra_offer_ids=extra_ids,
        pending_offer_ids=None,
    )

    if action == MY_APPOINTMENT_ACTION_TIME:
        await start_slot_date_selection(
            message=callback.message,
            state=state,
            slot_service=slot_service,
            offer_ids=appointment_service.all_offer_ids(appointment),
            exclude_appointment_id=appointment_id,
            date_state=MyAppointmentsStates.select_date,
        )
    elif action == MY_APPOINTMENT_ACTION_OFFERS:
        offers = await questionnaire_service.list_available_offers()
        if not offers:
            await callback.message.edit_text(QUESTIONNAIRE_NO_OFFERS_TEXT)
            return
        await state.set_state(MyAppointmentsStates.select_main_offers)
        await callback.message.edit_text(
            QUESTIONNAIRE_OFFER_PROMPT,
            reply_markup=build_offer_choice_keyboard(offers, main_ids),
        )
    else:
        await callback.message.edit_text(INVALID_CHOICE_ALERT)


@router.callback_query(
    MyAppointmentsStates.select_date,
    F.data.startswith(SLOT_DATE_PAGE_CALLBACK_PREFIX),
)
async def callback_reschedule_date_page(
    callback: CallbackQuery,
    state: FSMContext,
    slot_service: SlotService,
) -> None:
    """Paginate dates while rescheduling an appointment."""
    try:
        page = parse_int_suffix(
            callback.data or "",
            prefix=SLOT_DATE_PAGE_CALLBACK_PREFIX,
        )
    except ValueError:
        await callback.answer(INVALID_PAGE_ALERT, show_alert=True)
        return

    await callback.answer()
    if not isinstance(callback.message, Message):
        return

    data = await state.get_data()
    await start_slot_date_selection(
        message=callback.message,
        state=state,
        slot_service=slot_service,
        offer_ids=resolve_slot_offer_ids(data),
        page=max(page, 0),
        exclude_appointment_id=resolve_exclude_appointment_id(data),
        date_state=MyAppointmentsStates.select_date,
    )


@router.callback_query(
    MyAppointmentsStates.select_date,
    F.data.startswith(SLOT_DATE_CALLBACK_PREFIX),
)
async def callback_reschedule_date(
    callback: CallbackQuery,
    state: FSMContext,
    slot_service: SlotService,
) -> None:
    """Show times for selected date while rescheduling."""
    try:
        selected_day = date.fromisoformat(
            (callback.data or "").removeprefix(SLOT_DATE_CALLBACK_PREFIX),
        )
    except ValueError:
        await callback.answer(INVALID_DATE_ALERT, show_alert=True)
        return

    if not isinstance(callback.message, Message):
        await callback.answer()
        return

    data = await state.get_data()
    exclude_id = resolve_exclude_appointment_id(data)
    shown = await show_slot_times_for_day(
        message=callback.message,
        state=state,
        slot_service=slot_service,
        day=selected_day,
        offer_ids=resolve_slot_offer_ids(data),
        time_state=MyAppointmentsStates.select_time,
        date_state=MyAppointmentsStates.select_date,
        exclude_appointment_id=exclude_id,
    )
    if shown:
        await callback.answer()
    else:
        await callback.answer(QUESTIONNAIRE_NO_SLOTS_FOR_DAY_TEXT, show_alert=True)


@router.callback_query(
    MyAppointmentsStates.select_time,
    F.data.startswith(SLOT_TIME_CALLBACK_PREFIX),
)
async def callback_reschedule_time(
    callback: CallbackQuery,
    state: FSMContext,
    user_service: UserService,
    appointment_service: AppointmentService,
    admin_notify_service: AdminNotifyService,
) -> None:
    """Save new time, and pending offers if services were changed."""
    try:
        selected_slot = parse_slot_time_payload(
            (callback.data or "").removeprefix(SLOT_TIME_CALLBACK_PREFIX),
        )
    except (ValueError, IndexError):
        await callback.answer(INVALID_TIME_ALERT, show_alert=True)
        return

    if callback.from_user is None or not isinstance(callback.message, Message):
        await callback.answer()
        return

    data = await state.get_data()
    appointment_id = data.get("editing_appointment_id")
    if appointment_id is None:
        await callback.answer(MY_APPOINTMENTS_NOT_FOUND, show_alert=True)
        return

    user = await _resolve_user(callback.from_user, user_service)
    pending_offer_ids = data.get("pending_offer_ids")
    result = await appointment_service.reschedule_with_slot_check(
        appointment_id=int(appointment_id),
        user_id=user.id,
        scheduled_at=selected_slot,
        offer_ids=resolve_slot_offer_ids(data),
        pending_offer_ids=(list(pending_offer_ids) if pending_offer_ids is not None else None),
    )
    if result.status == RescheduleStatus.SLOT_TAKEN:
        await callback.answer(SLOT_TAKEN_ALERT, show_alert=True)
        return
    if result.status == RescheduleStatus.NOT_FOUND:
        await callback.answer(MY_APPOINTMENTS_NOT_FOUND, show_alert=True)
        return

    appointment = await appointment_service.get_for_user(
        appointment_id=int(appointment_id),
        user_id=user.id,
    )
    notify_kind = (
        AppointmentNotifyKind.OFFERS_AND_TIME_CHANGED
        if pending_offer_ids is not None
        else AppointmentNotifyKind.TIME_CHANGED
    )
    await admin_notify_service.notify_appointment(
        kind=notify_kind,
        appointment=appointment,
        user=user,
    )

    await callback.answer()
    await callback.message.edit_text(result.message or "")
    await state.clear()
    await show_client_menu(callback.message)


@router.callback_query(
    MyAppointmentsStates.select_main_offers,
    F.data.startswith(OFFER_SELECT_CALLBACK_PREFIX),
)
async def callback_toggle_main_offer(
    callback: CallbackQuery,
    state: FSMContext,
    questionnaire_service: QuestionnaireService,
) -> None:
    """Toggle main offer while editing appointment services."""
    await toggle_main_offer(
        callback=callback,
        state=state,
        questionnaire_service=questionnaire_service,
    )


@router.callback_query(
    MyAppointmentsStates.select_main_offers,
    F.data == OFFER_SELECT_DONE_CALLBACK,
)
async def callback_main_offers_done(
    callback: CallbackQuery,
    state: FSMContext,
    questionnaire_service: QuestionnaireService,
) -> None:
    """Continue to extras after main offers selection."""
    selected_text = await finish_main_offers_or_alert(
        callback=callback,
        state=state,
        questionnaire_service=questionnaire_service,
    )
    if selected_text is None or not isinstance(callback.message, Message):
        return

    await prompt_extra_needed(
        message=callback.message,
        state=state,
        selected_text=selected_text,
        extra_needed_state=MyAppointmentsStates.ask_extra_needed,
    )


@router.callback_query(
    MyAppointmentsStates.ask_extra_needed,
    F.data.startswith(EXTRA_NEEDED_CALLBACK_PREFIX),
)
async def callback_extra_needed(
    callback: CallbackQuery,
    state: FSMContext,
    user_service: UserService,
    appointment_service: AppointmentService,
    questionnaire_service: QuestionnaireService,
    admin_notify_service: AdminNotifyService,
) -> None:
    """Handle extras yes/no while editing appointment services."""

    async def on_continue(_message: Message, state: FSMContext) -> None:
        await _apply_offers_change(
            callback=callback,
            state=state,
            user_service=user_service,
            appointment_service=appointment_service,
            admin_notify_service=admin_notify_service,
        )

    await handle_extra_needed(
        callback=callback,
        state=state,
        questionnaire_service=questionnaire_service,
        extra_select_state=MyAppointmentsStates.select_extra_offers,
        on_continue=on_continue,
        preserve_existing_extras=True,
        empty_extras_notice=QUESTIONNAIRE_NO_EXTRA_OFFERS_TEXT,
    )


@router.callback_query(
    MyAppointmentsStates.select_extra_offers,
    F.data.startswith(EXTRA_OFFER_SELECT_CALLBACK_PREFIX),
)
async def callback_toggle_extra_offer(
    callback: CallbackQuery,
    state: FSMContext,
    questionnaire_service: QuestionnaireService,
) -> None:
    """Toggle extra offer while editing appointment services."""
    await toggle_extra_offer(
        callback=callback,
        state=state,
        questionnaire_service=questionnaire_service,
    )


@router.callback_query(
    MyAppointmentsStates.select_extra_offers,
    F.data == EXTRA_OFFER_SELECT_DONE_CALLBACK,
)
async def callback_extra_offers_done(
    callback: CallbackQuery,
    state: FSMContext,
    user_service: UserService,
    appointment_service: AppointmentService,
    questionnaire_service: QuestionnaireService,
    admin_notify_service: AdminNotifyService,
) -> None:
    """Finish extras selection and try to apply offer changes."""
    if not await finish_extra_offers_or_alert(
        callback=callback,
        state=state,
        questionnaire_service=questionnaire_service,
    ):
        return

    await _apply_offers_change(
        callback=callback,
        state=state,
        user_service=user_service,
        appointment_service=appointment_service,
        admin_notify_service=admin_notify_service,
    )


async def _apply_offers_change(
    *,
    callback: CallbackQuery,
    state: FSMContext,
    user_service: UserService,
    appointment_service: AppointmentService,
    admin_notify_service: AdminNotifyService,
) -> None:
    if callback.from_user is None or not isinstance(callback.message, Message):
        return

    data = await state.get_data()
    appointment_id = data.get("editing_appointment_id")
    if appointment_id is None:
        await callback.message.edit_text(MY_APPOINTMENTS_NOT_FOUND)
        return

    user = await _resolve_user(callback.from_user, user_service)
    result = await appointment_service.try_apply_offers_change(
        appointment_id=int(appointment_id),
        user_id=user.id,
        main_offer_ids=list(data.get("selected_offer_ids") or []),
        extra_offer_ids=list(data.get("selected_extra_offer_ids") or []),
    )
    if result.status == OffersChangeStatus.NOT_FOUND:
        await callback.message.edit_text(MY_APPOINTMENTS_NOT_FOUND)
        return
    if result.status == OffersChangeStatus.APPLIED:
        appointment = await appointment_service.get_for_user(
            appointment_id=int(appointment_id),
            user_id=user.id,
        )
        await admin_notify_service.notify_appointment(
            kind=AppointmentNotifyKind.OFFERS_CHANGED,
            appointment=appointment,
            user=user,
        )
        await callback.message.edit_text(result.message or "")
        await state.clear()
        await show_client_menu(callback.message)
        return

    await show_offers_conflict(
        message=callback.message,
        state=state,
        appointment_id=int(appointment_id),
        pending_offer_ids=list(result.pending_offer_ids or []),
    )


@router.callback_query(
    MyAppointmentsStates.conflict,
    F.data.startswith(MY_APPOINTMENT_CONFLICT_PREFIX),
)
async def callback_conflict_choice(
    callback: CallbackQuery,
    state: FSMContext,
    slot_service: SlotService,
) -> None:
    """Choose new slot or cancel offer changes when current time does not fit."""
    try:
        appointment_id, choice = parse_id_action(
            callback.data or "",
            prefix=MY_APPOINTMENT_CONFLICT_PREFIX,
        )
    except ValueError:
        await callback.answer(INVALID_CHOICE_ALERT, show_alert=True)
        return

    if not isinstance(callback.message, Message):
        await callback.answer()
        return

    await callback.answer()
    data = await state.get_data()

    if choice == MY_APPOINTMENT_CONFLICT_KEEP:
        await callback.message.edit_text(MY_APPOINTMENTS_CANCELLED_EDIT)
        await state.clear()
        await show_client_menu(callback.message)
        return

    if choice != MY_APPOINTMENT_CONFLICT_RESCHEDULE:
        return

    offer_ids = list(data.get("pending_offer_ids") or [])
    await state.update_data(
        editing_appointment_id=appointment_id,
        exclude_appointment_id=appointment_id,
    )
    await start_slot_date_selection(
        message=callback.message,
        state=state,
        slot_service=slot_service,
        offer_ids=offer_ids,
        exclude_appointment_id=appointment_id,
        date_state=MyAppointmentsStates.select_date,
    )
