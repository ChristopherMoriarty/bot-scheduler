from aiogram.fsm.state import State, StatesGroup


class AdminProfileStates(StatesGroup):
    """FSM states for editing master contact profile."""

    menu = State()
    edit_name = State()
    edit_phone = State()
    edit_address = State()
    edit_instagram = State()
    edit_viber = State()
