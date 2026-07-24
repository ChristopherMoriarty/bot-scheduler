from aiogram.fsm.state import State, StatesGroup


class AdminClientsStates(StatesGroup):
    """FSM states for browsing admin clients list."""

    list = State()
    details = State()
    confirm_delete = State()
