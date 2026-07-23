from aiogram.fsm.state import State, StatesGroup


class AdminOffersStates(StatesGroup):
    """FSM states for admin offers management."""

    menu = State()
    name = State()
    price = State()
    duration = State()
