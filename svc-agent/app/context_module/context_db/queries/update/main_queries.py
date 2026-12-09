from datetime import date

from app.context_module.context_db.connection_pool import pool

from app.context_module.nutritional_profile.models import NutritionalContext
from app.context_module.food_profile.models import FoodContext

from app.context_module.context_db.queries.update.secondary_queries.update import *

def update_nutritional_context(
    session_id: str,
    nutritional_context: NutritionalContext,
    session_date: date | None = None,
):
    if session_date is None:
        session_date = date.today()

    print(f"SESSION_ID: {session_id}")
    print(f"SESSION_DATE: {session_date}")

    with pool.connection() as conn:
        with conn.transaction():

            # -------------------------------------------------
            # 1. Retrieve existing session day
            # -------------------------------------------------

            with conn.cursor() as cur:

                session_day_id = get_session_day(conn, session_id, session_date)
                print("SESSION DAY")
                print(session_day_id)
                # -------------------------------------------------
                # 2. Retrieve existing contexts
                # -------------------------------------------------

                nutritional_context_id, food_context_id = get_existing_contexts(conn, session_day_id)

                # -------------------------------------------------
                # 3. Update nutritional context
                # -------------------------------------------------

                if nutritional_context_id is None:
                    cur.execute(
                        """
                        INSERT INTO nutritional_contexts (session_day_id)
                        VALUES (%s)
                        RETURNING id
                        """,
                        (session_day_id,)
                    )
                    nutritional_context_id = cur.fetchone()[0]

                update_nctx_fields(conn, nutritional_context_id, nutritional_context)

            return {
                "session_day_id": session_day_id,
                "nutritional_context_id": nutritional_context_id,
            }

def update_food_context(
    session_id: str,
    food_context: FoodContext,
    session_date: date | None = None,
):
    if session_date is None:
        session_date = date.today()
            
    with pool.connection() as conn:
        with conn.transaction():

            # -------------------------------------------------
            # 1. Retrieve existing session day
            # -------------------------------------------------

            with conn.cursor() as cur:

                session_day_id = get_session_day(conn, session_id, session_date)

                # -------------------------------------------------
                # 2. Retrieve existing contexts
                # -------------------------------------------------

                nutritional_context_id, food_context_id = get_existing_contexts(conn, session_day_id)

                # -------------------------------------------------
                # 3. Update nutritional context
                # -------------------------------------------------

                if food_context_id is None:
                    cur.execute(
                        """
                        INSERT INTO food_contexts (session_day_id)
                        VALUES (%s)
                        RETURNING id
                        """,
                        (session_day_id,)
                    )
                    food_context_id = cur.fetchone()[0]

                update_fctx_fields(conn, session_day_id, food_context_id, food_context)

            return {
                "session_day_id": session_day_id,
                "food_context_id": food_context_id
            }
