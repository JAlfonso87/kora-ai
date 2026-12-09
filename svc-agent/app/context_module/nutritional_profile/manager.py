from datetime import date

from app.context_module.nutritional_profile.models import NutritionalContext
from app.context_module.context_db.queries.create.main_queries import insert_nutritional_context
from app.context_module.context_db.queries.update.secondary_queries.update import get_session_day
from app.context_module.context_db.queries.read.main_queries import get_nutritional_context
from app.context_module.context_db.connection_pool import pool

class NutritionalContextManager:
    def __init__(self):
        self.contexts: dict[str, NutritionalContext] = {}

    def get_context(self, session_id: str) -> NutritionalContext:
        if session_id not in self.contexts:
            
            with pool.connection() as conn:
                session_day_id = get_session_day(conn, session_id, date.today())

            if session_day_id is None:
                self.contexts[session_id] = NutritionalContext()
                insert_nutritional_context(session_id = session_id, nutritional_context = self.contexts[session_id])
            else:
                self.contexts[session_id] = get_nutritional_context(session_day_id)

            print(f"CURRENT NUTRITIONAL CONTEXT: {self.contexts[session_id]}")

        return self.contexts[session_id]

    def save_context(self, session_id: str, context: NutritionalContext) -> None:
        self.contexts[session_id] = context