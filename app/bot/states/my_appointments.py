from aiogram.fsm.state import State, StatesGroup


class MyAppointmentsStates(StatesGroup):
    """FSM states for viewing and editing client appointments."""

    list = State()
    details = State()
    select_date = State()
    select_time = State()
    select_main_offers = State()
    ask_extra_needed = State()
    select_extra_offers = State()
    conflict = State()
