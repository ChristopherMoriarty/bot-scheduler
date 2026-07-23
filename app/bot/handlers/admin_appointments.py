from datetime import date

from aiogram import F, Router
from aiogram.fsm.context import FSMContext
from aiogram.types import CallbackQuery, Message

from app.bot.callbacks.parsers import parse_id_action, parse_int_suffix
from app.bot.filters.admin import IsAdmin
from app.bot.flows.admin import show_admin_menu
from app.bot.flows.admin_appointments import (
    MODE_DELETE,
    MODE_EDIT,
    show_admin_offers_conflict,
    show_appointments_menu,
    show_delete_confirm,
    show_manage_appointment,
    show_manage_day,
    show_manage_days,
)
from app.bot.flows.admin_booking import start_admin_booking_flow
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
from app.bot.keyboards.questionnaire import build_offer_choice_keyboard
from app.bot.states.admin_appointments import AdminAppointmentsStates
from app.core.constants import (
    ADMIN_APPOINTMENTS_ACTION_CALLBACK_PREFIX,
    ADMIN_APPOINTMENTS_ACTION_OFFERS_KEY,
    ADMIN_APPOINTMENTS_ACTION_TIME_KEY,
    ADMIN_APPOINTMENTS_ADD,
    ADMIN_APPOINTMENTS_APPT_CALLBACK_PREFIX,
    ADMIN_APPOINTMENTS_BACK,
    ADMIN_APPOINTMENTS_BACK_DAYS_CALLBACK,
    ADMIN_APPOINTMENTS_BACK_DAY_CALLBACK_PREFIX,
    ADMIN_APPOINTMENTS_DAY_CALLBACK_PREFIX,
    ADMIN_APPOINTMENTS_DAY_PAGE_CALLBACK_PREFIX,
    ADMIN_APPOINTMENTS_DELETE,
    ADMIN_APPOINTMENTS_DELETE_CALLBACK_PREFIX,
    ADMIN_APPOINTMENTS_DELETE_CONFIRM_CALLBACK_PREFIX,
    ADMIN_APPOINTMENTS_DELETE_NO_KEY,
    ADMIN_APPOINTMENTS_DELETE_YES_KEY,
    ADMIN_APPOINTMENTS_DELETED,
    ADMIN_APPOINTMENTS_EDIT,
    ADMIN_MENU_APPOINTMENTS,
    EXTRA_NEEDED_CALLBACK_PREFIX,
    EXTRA_OFFER_SELECT_CALLBACK_PREFIX,
    EXTRA_OFFER_SELECT_DONE_CALLBACK,
    INVALID_CHOICE_ALERT,
    INVALID_DATE_ALERT,
    INVALID_ID_ALERT,
    INVALID_PAGE_ALERT,
    INVALID_TIME_ALERT,
    MY_APPOINTMENT_CONFLICT_KEEP,
    MY_APPOINTMENT_CONFLICT_PREFIX,
    MY_APPOINTMENT_CONFLICT_RESCHEDULE,
    MY_APPOINTMENTS_CANCELLED_EDIT,
    MY_APPOINTMENTS_NOT_FOUND,
    OFFER_SELECT_CALLBACK_PREFIX,
    OFFER_SELECT_DONE_CALLBACK,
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


router = Router(name="admin_appointments")
router.message.filter(IsAdmin())
router.callback_query.filter(IsAdmin())


async def _client_user_id(state: FSMContext) -> int | None:
    data = await state.get_data()
    raw = data.get("client_user_id")
    return int(raw) if raw is not None else None


@router.message(F.text == ADMIN_MENU_APPOINTMENTS)
async def menu_appointments(message: Message, state: FSMContext) -> None:
    """Open appointments submenu."""
    await state.clear()
    await show_appointments_menu(message, state=state)


@router.message(AdminAppointmentsStates.menu, F.text == ADMIN_APPOINTMENTS_BACK)
async def appointments_back(
    message: Message,
    state: FSMContext,
    appointment_service: AppointmentService,
) -> None:
    """Return to admin main menu."""
    await show_admin_menu(
        message,
        appointment_service=appointment_service,
        state=state,
    )


@router.message(AdminAppointmentsStates.menu, F.text == ADMIN_APPOINTMENTS_ADD)
async def appointments_add(message: Message, state: FSMContext) -> None:
    """Start admin walk-in booking flow."""
    await start_admin_booking_flow(message=message, state=state)


@router.message(AdminAppointmentsStates.menu, F.text == ADMIN_APPOINTMENTS_EDIT)
async def appointments_edit(
    message: Message,
    state: FSMContext,
    appointment_service: AppointmentService,
) -> None:
    """Browse appointments to edit."""
    await show_manage_days(
        message=message,
        state=state,
        appointment_service=appointment_service,
        mode=MODE_EDIT,
    )


@router.message(AdminAppointmentsStates.menu, F.text == ADMIN_APPOINTMENTS_DELETE)
async def appointments_delete(
    message: Message,
    state: FSMContext,
    appointment_service: AppointmentService,
) -> None:
    """Browse appointments to delete."""
    await show_manage_days(
        message=message,
        state=state,
        appointment_service=appointment_service,
        mode=MODE_DELETE,
    )


@router.callback_query(
    AdminAppointmentsStates.days,
    F.data.startswith(ADMIN_APPOINTMENTS_DAY_PAGE_CALLBACK_PREFIX),
)
async def callback_days_page(
    callback: CallbackQuery,
    state: FSMContext,
    appointment_service: AppointmentService,
) -> None:
    """Paginate manage-days list."""
    try:
        page = parse_int_suffix(
            callback.data or "",
            prefix=ADMIN_APPOINTMENTS_DAY_PAGE_CALLBACK_PREFIX,
        )
    except ValueError:
        await callback.answer(INVALID_PAGE_ALERT, show_alert=True)
        return

    await callback.answer()
    if not isinstance(callback.message, Message):
        return
    data = await state.get_data()
    await show_manage_days(
        message=callback.message,
        state=state,
        appointment_service=appointment_service,
        mode=str(data.get("appointments_mode") or MODE_EDIT),
        page=max(page, 0),
        edit=True,
    )


@router.callback_query(
    AdminAppointmentsStates.days,
    F.data.startswith(ADMIN_APPOINTMENTS_DAY_CALLBACK_PREFIX),
)
async def callback_day(
    callback: CallbackQuery,
    state: FSMContext,
    appointment_service: AppointmentService,
) -> None:
    """Open appointments for a day."""
    try:
        day = date.fromisoformat(
            (callback.data or "").removeprefix(ADMIN_APPOINTMENTS_DAY_CALLBACK_PREFIX),
        )
    except ValueError:
        await callback.answer(INVALID_DATE_ALERT, show_alert=True)
        return

    await callback.answer()
    if not isinstance(callback.message, Message):
        return
    await show_manage_day(
        message=callback.message,
        state=state,
        appointment_service=appointment_service,
        day=day,
    )


@router.callback_query(
    AdminAppointmentsStates.day,
    F.data == ADMIN_APPOINTMENTS_BACK_DAYS_CALLBACK,
)
@router.callback_query(
    AdminAppointmentsStates.details,
    F.data == ADMIN_APPOINTMENTS_BACK_DAYS_CALLBACK,
)
async def callback_back_days(
    callback: CallbackQuery,
    state: FSMContext,
    appointment_service: AppointmentService,
) -> None:
    """Return to days list."""
    await callback.answer()
    if not isinstance(callback.message, Message):
        return
    data = await state.get_data()
    await show_manage_days(
        message=callback.message,
        state=state,
        appointment_service=appointment_service,
        mode=str(data.get("appointments_mode") or MODE_EDIT),
        page=int(data.get("appointments_page") or 0),
        edit=True,
    )


@router.callback_query(
    AdminAppointmentsStates.day,
    F.data.startswith(ADMIN_APPOINTMENTS_APPT_CALLBACK_PREFIX),
)
async def callback_open_appointment(
    callback: CallbackQuery,
    state: FSMContext,
    appointment_service: AppointmentService,
) -> None:
    """Open appointment details for edit/delete."""
    try:
        appointment_id = parse_int_suffix(
            callback.data or "",
            prefix=ADMIN_APPOINTMENTS_APPT_CALLBACK_PREFIX,
        )
    except ValueError:
        await callback.answer(INVALID_ID_ALERT, show_alert=True)
        return

    await callback.answer()
    if not isinstance(callback.message, Message):
        return
    await show_manage_appointment(
        message=callback.message,
        state=state,
        appointment_service=appointment_service,
        appointment_id=appointment_id,
    )


@router.callback_query(
    AdminAppointmentsStates.details,
    F.data.startswith(ADMIN_APPOINTMENTS_BACK_DAY_CALLBACK_PREFIX),
)
@router.callback_query(
    AdminAppointmentsStates.delete_confirm,
    F.data.startswith(ADMIN_APPOINTMENTS_BACK_DAY_CALLBACK_PREFIX),
)
async def callback_back_day(
    callback: CallbackQuery,
    state: FSMContext,
    appointment_service: AppointmentService,
) -> None:
    """Return to day appointments list."""
    try:
        day = date.fromisoformat(
            (callback.data or "").removeprefix(
                ADMIN_APPOINTMENTS_BACK_DAY_CALLBACK_PREFIX,
            ),
        )
    except ValueError:
        await callback.answer(INVALID_DATE_ALERT, show_alert=True)
        return

    await callback.answer()
    if not isinstance(callback.message, Message):
        return
    await show_manage_day(
        message=callback.message,
        state=state,
        appointment_service=appointment_service,
        day=day,
    )


@router.callback_query(
    AdminAppointmentsStates.details,
    F.data.startswith(ADMIN_APPOINTMENTS_DELETE_CALLBACK_PREFIX),
)
async def callback_delete_prompt(
    callback: CallbackQuery,
    state: FSMContext,
) -> None:
    """Ask for delete confirmation."""
    try:
        appointment_id = parse_int_suffix(
            callback.data or "",
            prefix=ADMIN_APPOINTMENTS_DELETE_CALLBACK_PREFIX,
        )
    except ValueError:
        await callback.answer(INVALID_ID_ALERT, show_alert=True)
        return

    await callback.answer()
    if not isinstance(callback.message, Message):
        return
    await show_delete_confirm(
        message=callback.message,
        state=state,
        appointment_id=appointment_id,
    )


@router.callback_query(
    AdminAppointmentsStates.delete_confirm,
    F.data.startswith(ADMIN_APPOINTMENTS_DELETE_CONFIRM_CALLBACK_PREFIX),
)
async def callback_delete_confirm(
    callback: CallbackQuery,
    state: FSMContext,
    appointment_service: AppointmentService,
) -> None:
    """Confirm or cancel appointment deletion."""
    try:
        appointment_id, choice = parse_id_action(
            callback.data or "",
            prefix=ADMIN_APPOINTMENTS_DELETE_CONFIRM_CALLBACK_PREFIX,
        )
    except ValueError:
        await callback.answer(INVALID_CHOICE_ALERT, show_alert=True)
        return

    await callback.answer()
    if not isinstance(callback.message, Message):
        return

    if choice == ADMIN_APPOINTMENTS_DELETE_NO_KEY:
        await show_manage_appointment(
            message=callback.message,
            state=state,
            appointment_service=appointment_service,
            appointment_id=appointment_id,
        )
        return

    if choice != ADMIN_APPOINTMENTS_DELETE_YES_KEY:
        await callback.answer(INVALID_CHOICE_ALERT, show_alert=True)
        return

    try:
        await appointment_service.delete_appointment(appointment_id=appointment_id)
    except AppointmentNotFoundError:
        await callback.message.edit_text(MY_APPOINTMENTS_NOT_FOUND)
        return

    await callback.message.edit_text(ADMIN_APPOINTMENTS_DELETED)
    await show_appointments_menu(callback.message, state=state)


@router.callback_query(
    AdminAppointmentsStates.details,
    F.data.startswith(ADMIN_APPOINTMENTS_ACTION_CALLBACK_PREFIX),
)
async def callback_edit_action(
    callback: CallbackQuery,
    state: FSMContext,
    appointment_service: AppointmentService,
    questionnaire_service: QuestionnaireService,
    slot_service: SlotService,
) -> None:
    """Start change-time or change-offers for selected appointment."""
    try:
        appointment_id, action = parse_id_action(
            callback.data or "",
            prefix=ADMIN_APPOINTMENTS_ACTION_CALLBACK_PREFIX,
        )
    except ValueError:
        await callback.answer(INVALID_CHOICE_ALERT, show_alert=True)
        return

    if not isinstance(callback.message, Message):
        await callback.answer()
        return

    try:
        appointment = await appointment_service.get_by_id(appointment_id=appointment_id)
    except AppointmentNotFoundError:
        await callback.answer(MY_APPOINTMENTS_NOT_FOUND, show_alert=True)
        return

    await callback.answer()
    main_ids, extra_ids = appointment_service.split_offer_ids(appointment)
    await state.update_data(
        editing_appointment_id=appointment_id,
        exclude_appointment_id=appointment_id,
        client_user_id=appointment.user_id,
        selected_offer_ids=main_ids,
        selected_extra_offer_ids=extra_ids,
        pending_offer_ids=None,
    )

    if action == ADMIN_APPOINTMENTS_ACTION_TIME_KEY:
        await start_slot_date_selection(
            message=callback.message,
            state=state,
            slot_service=slot_service,
            offer_ids=appointment_service.all_offer_ids(appointment),
            exclude_appointment_id=appointment_id,
            date_state=AdminAppointmentsStates.select_date,
        )
        return

    if action == ADMIN_APPOINTMENTS_ACTION_OFFERS_KEY:
        offers = await questionnaire_service.list_available_offers()
        if not offers:
            await callback.message.edit_text(QUESTIONNAIRE_NO_OFFERS_TEXT)
            return
        await state.set_state(AdminAppointmentsStates.select_main_offers)
        await callback.message.edit_text(
            QUESTIONNAIRE_OFFER_PROMPT,
            reply_markup=build_offer_choice_keyboard(offers, main_ids),
        )
        return

    await callback.answer(INVALID_CHOICE_ALERT, show_alert=True)


@router.callback_query(
    AdminAppointmentsStates.select_date,
    F.data.startswith(SLOT_DATE_PAGE_CALLBACK_PREFIX),
)
async def callback_edit_date_page(
    callback: CallbackQuery,
    state: FSMContext,
    slot_service: SlotService,
) -> None:
    """Paginate dates while editing appointment time."""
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
        date_state=AdminAppointmentsStates.select_date,
    )


@router.callback_query(
    AdminAppointmentsStates.select_date,
    F.data.startswith(SLOT_DATE_CALLBACK_PREFIX),
)
async def callback_edit_date(
    callback: CallbackQuery,
    state: FSMContext,
    slot_service: SlotService,
) -> None:
    """Show times for selected date while editing."""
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
        time_state=AdminAppointmentsStates.select_time,
        date_state=AdminAppointmentsStates.select_date,
        exclude_appointment_id=exclude_id,
    )
    if shown:
        await callback.answer()
    else:
        await callback.answer(QUESTIONNAIRE_NO_SLOTS_FOR_DAY_TEXT, show_alert=True)


@router.callback_query(
    AdminAppointmentsStates.select_time,
    F.data.startswith(SLOT_TIME_CALLBACK_PREFIX),
)
async def callback_edit_time(
    callback: CallbackQuery,
    state: FSMContext,
    appointment_service: AppointmentService,
    admin_notify_service: AdminNotifyService,
) -> None:
    """Save new appointment time (and pending offers if any)."""
    try:
        selected_slot = parse_slot_time_payload(
            (callback.data or "").removeprefix(SLOT_TIME_CALLBACK_PREFIX),
        )
    except (ValueError, IndexError):
        await callback.answer(INVALID_TIME_ALERT, show_alert=True)
        return

    if not isinstance(callback.message, Message):
        await callback.answer()
        return

    data = await state.get_data()
    appointment_id = data.get("editing_appointment_id")
    user_id = await _client_user_id(state)
    if appointment_id is None or user_id is None:
        await callback.answer(MY_APPOINTMENTS_NOT_FOUND, show_alert=True)
        return

    pending_offer_ids = data.get("pending_offer_ids")
    result = await appointment_service.reschedule_with_slot_check(
        appointment_id=int(appointment_id),
        user_id=user_id,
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

    appointment = await appointment_service.get_by_id(appointment_id=int(appointment_id))
    notify_kind = (
        AppointmentNotifyKind.OFFERS_AND_TIME_CHANGED
        if pending_offer_ids is not None
        else AppointmentNotifyKind.TIME_CHANGED
    )
    if appointment.user is not None:
        await admin_notify_service.notify_appointment(
            kind=notify_kind,
            appointment=appointment,
            user=appointment.user,
        )
    await callback.answer()
    await callback.message.edit_text(result.message or "")
    await show_appointments_menu(callback.message, state=state)


@router.callback_query(
    AdminAppointmentsStates.select_main_offers,
    F.data.startswith(OFFER_SELECT_CALLBACK_PREFIX),
)
async def callback_toggle_main_offer(
    callback: CallbackQuery,
    state: FSMContext,
    questionnaire_service: QuestionnaireService,
) -> None:
    """Toggle main offer while editing."""
    await toggle_main_offer(
        callback=callback,
        state=state,
        questionnaire_service=questionnaire_service,
    )


@router.callback_query(
    AdminAppointmentsStates.select_main_offers,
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
        extra_needed_state=AdminAppointmentsStates.ask_extra_needed,
    )


@router.callback_query(
    AdminAppointmentsStates.ask_extra_needed,
    F.data.startswith(EXTRA_NEEDED_CALLBACK_PREFIX),
)
async def callback_extra_needed(
    callback: CallbackQuery,
    state: FSMContext,
    appointment_service: AppointmentService,
    questionnaire_service: QuestionnaireService,
    admin_notify_service: AdminNotifyService,
) -> None:
    """Handle extras yes/no while editing services."""

    async def on_continue(_message: Message, state: FSMContext) -> None:
        await _apply_offers_change(
            callback=callback,
            state=state,
            appointment_service=appointment_service,
            admin_notify_service=admin_notify_service,
        )

    await handle_extra_needed(
        callback=callback,
        state=state,
        questionnaire_service=questionnaire_service,
        extra_select_state=AdminAppointmentsStates.select_extra_offers,
        on_continue=on_continue,
        preserve_existing_extras=True,
    )


@router.callback_query(
    AdminAppointmentsStates.select_extra_offers,
    F.data.startswith(EXTRA_OFFER_SELECT_CALLBACK_PREFIX),
)
async def callback_toggle_extra_offer(
    callback: CallbackQuery,
    state: FSMContext,
    questionnaire_service: QuestionnaireService,
) -> None:
    """Toggle extra offer while editing."""
    await toggle_extra_offer(
        callback=callback,
        state=state,
        questionnaire_service=questionnaire_service,
    )


@router.callback_query(
    AdminAppointmentsStates.select_extra_offers,
    F.data == EXTRA_OFFER_SELECT_DONE_CALLBACK,
)
async def callback_extra_offers_done(
    callback: CallbackQuery,
    state: FSMContext,
    appointment_service: AppointmentService,
    questionnaire_service: QuestionnaireService,
    admin_notify_service: AdminNotifyService,
) -> None:
    """Finish extras and apply offer changes."""
    if not await finish_extra_offers_or_alert(
        callback=callback,
        state=state,
        questionnaire_service=questionnaire_service,
    ):
        return

    await _apply_offers_change(
        callback=callback,
        state=state,
        appointment_service=appointment_service,
        admin_notify_service=admin_notify_service,
    )


async def _apply_offers_change(
    *,
    callback: CallbackQuery,
    state: FSMContext,
    appointment_service: AppointmentService,
    admin_notify_service: AdminNotifyService,
) -> None:
    if not isinstance(callback.message, Message):
        return

    data = await state.get_data()
    appointment_id = data.get("editing_appointment_id")
    user_id = await _client_user_id(state)
    if appointment_id is None or user_id is None:
        await callback.message.edit_text(MY_APPOINTMENTS_NOT_FOUND)
        return

    result = await appointment_service.try_apply_offers_change(
        appointment_id=int(appointment_id),
        user_id=user_id,
        main_offer_ids=list(data.get("selected_offer_ids") or []),
        extra_offer_ids=list(data.get("selected_extra_offer_ids") or []),
    )
    if result.status == OffersChangeStatus.NOT_FOUND:
        await callback.message.edit_text(MY_APPOINTMENTS_NOT_FOUND)
        return
    if result.status == OffersChangeStatus.APPLIED:
        appointment = await appointment_service.get_by_id(
            appointment_id=int(appointment_id),
        )
        if appointment.user is not None:
            await admin_notify_service.notify_appointment(
                kind=AppointmentNotifyKind.OFFERS_CHANGED,
                appointment=appointment,
                user=appointment.user,
            )
        await callback.message.edit_text(result.message or "")
        await show_appointments_menu(callback.message, state=state)
        return

    await show_admin_offers_conflict(
        message=callback.message,
        state=state,
        appointment_id=int(appointment_id),
        pending_offer_ids=list(result.pending_offer_ids or []),
    )


@router.callback_query(
    AdminAppointmentsStates.conflict,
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
        await show_appointments_menu(callback.message, state=state)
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
        date_state=AdminAppointmentsStates.select_date,
    )
