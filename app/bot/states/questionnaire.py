from aiogram.fsm.state import State, StatesGroup


class QuestionnaireStates(StatesGroup):
    """FSM states for the new-user questionnaire."""

    select_offer = State()
    ask_extra_needed = State()
    select_extra_offer = State()
    select_date = State()
    select_time = State()
    enter_name = State()
    enter_phone = State()
    confirm = State()
    edit_choice = State()
