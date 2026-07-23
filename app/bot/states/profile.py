from aiogram.fsm.state import State, StatesGroup


class ProfileStates(StatesGroup):
    """FSM states for client profile management."""

    menu = State()
    edit_name = State()
    edit_phone = State()
