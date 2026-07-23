from aiogram.fsm.state import State, StatesGroup


class AdminFinanceStates(StatesGroup):
    """FSM states for admin finance browse flow."""

    years = State()
    months = State()
    month = State()
