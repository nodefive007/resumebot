from aiogram.fsm.state import State, StatesGroup

class ResumeFlow(StatesGroup):
    waiting_resume = State()
    waiting_vacancy = State()
    processing = State()
