from aiogram.fsm.state import State, StatesGroup


class AdminFreeSlotsStates(StatesGroup):
    """FSM states for browsing admin free slots."""

    days = State()
    day = State()
