from aiogram.fsm.state import State, StatesGroup


class AdminAppointmentsStates(StatesGroup):
    """FSM states for admin appointments manage submenu."""

    menu = State()
    days = State()
    day = State()
    details = State()
    delete_confirm = State()
    select_date = State()
    select_time = State()
    select_main_offers = State()
    ask_extra_needed = State()
    select_extra_offers = State()
    conflict = State()
