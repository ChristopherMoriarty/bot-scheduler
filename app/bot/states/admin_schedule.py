from aiogram.fsm.state import State, StatesGroup


class AdminScheduleStates(StatesGroup):
    """FSM states for browsing admin schedule."""

    days = State()
    day = State()
    details = State()
