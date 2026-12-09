from datetime import date
from app.context_module.food_profile.models import FoodContext
from app.context_module.context_db.queries.create.main_queries import insert_food_context
from app.context_module.context_db.connection_pool import pool
from app.context_module.context_db.queries.update.secondary_queries.update import get_session_day
from app.context_module.context_db.queries.create.main_queries import insert_food_context
from app.context_module.context_db.queries.read.main_queries import get_food_context

class FoodContextManager:
    def __init__(self):
        self.contexts: dict[str, FoodContext] = {}

    def get_context(self, session_id: str) -> FoodContext:
        if session_id not in self.contexts:
            with pool.connection() as conn:
                session_day_id = get_session_day(conn, session_id, date.today())

            """
            if session_day_id is None:
                self.contexts[session_id] = FoodContext()
                insert_food_context(session_id = session_id, food_context = self.contexts[session_id])
            else:
                self.contexts[session_id] = get_food_context(session_day_id)
            """
            retrieved_context = get_food_context(session_day_id) 
            if retrieved_context is None:
                self.contexts[session_id] = FoodContext()
                insert_food_context(session_id = session_id, food_context = self.contexts[session_id])
            else:
                self.contexts[session_id] = retrieved_context

            print(f"CURRENT FOOD CONTEXT: {self.contexts[session_id]}")

        return self.contexts[session_id]

    def save_context(self, session_id: str, context: FoodContext) -> None:
        self.contexts[session_id] = context