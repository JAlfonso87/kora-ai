from datetime import date

from app.context_module.context_db.connection_pool import pool

from app.context_module.nutritional_profile.models import NutritionalContext
from app.context_module.food_profile.models import FoodContext

from app.context_module.context_db.queries.create.secondary_queries.insertion import *

def insert_nutritional_context(
    session_id: str,
    nutritional_context: NutritionalContext,
    session_date: date | None = None,
):
    """
    Inserts both nutritional and food contexts for a specific
    session day.

    All operations are executed in a single transaction.
    """

    session_date = session_date or date.today()

    with pool.connection() as conn:
        with conn.transaction():

            # 1. Create the session day
            session_day_id = create_session_day(
                conn,
                session_id,
                session_date,
            )

            # 2. Create nutritional_context
            nutritional_context_id = create_nutritional_context(
                conn,
                session_day_id,
            )

            # 3. Insert nutritional information
            insert_nutritional_data(
                conn,
                nutritional_context_id,
                nutritional_context,
            )

    return {
        "session_id": session_id,
        "session_day_id": session_day_id,
        "session_date": session_date,
        "nutritional_context_id": nutritional_context_id,
    }

def insert_food_context(
    session_id: str,
    food_context: FoodContext,
    session_date: date | None = None,
):
    """ Inserts food context for a specific session day. """

    session_date = session_date or date.today()

    with pool.connection() as conn:
        with conn.transaction():

            # 1. Create the session day
            session_day_id = create_session_day(
                conn,
                session_id,
                session_date,
            )

            # 2. Create food_context

            food_context_id = create_food_context(
                conn,
                session_day_id,
            )

            # 3. Insert food information
            insert_food_data(
                conn,
                food_context_id,
                food_context,
            )

    return {
        "session_id": session_id,
        "session_day_id": session_day_id,
        "session_date": session_date,
        "food_context_id": food_context_id,
    }
    