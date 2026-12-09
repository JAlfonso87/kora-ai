from app.context_module.food_profile.models import FoodContext
from app.context_module.context_db.queries.create.main_queries import insert_food_context

class FoodContextManager:
    def __init__(self):
        self.contexts: dict[str, FoodContext] = {}

    def get_context(self, session_id: str) -> FoodContext:
        if session_id not in self.contexts:
            self.contexts[session_id] = FoodContext()
            insert_food_context(session_id = session_id, food_context = self.contexts[session_id])

        return self.contexts[session_id]

    def save_context(self, session_id: str, context: FoodContext) -> None:
        self.contexts[session_id] = context