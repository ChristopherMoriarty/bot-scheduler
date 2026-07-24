from aiogram.fsm.state import State, StatesGroup


class AdminBookingStates(StatesGroup):
    """FSM states for admin walk-in booking flow."""

    enter_name = State()
    enter_phone = State()
    enter_notes = State()
    select_offer = State()
    ask_extra_needed = State()
    select_extra_offer = State()
    select_date = State()
    select_time = State()
    confirm = State()
    edit_choice = State()
