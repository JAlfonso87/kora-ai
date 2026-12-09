from datetime import date
from app.context_module.nutritional_profile.models import NutritionalContext
from app.context_module.food_profile.models import FoodContext

def upsert(conn, table, fk_column, fk_value, data):
    """Updates a one-to-one record or inserts it if it does not exist."""

    columns = list(data.keys())

    assignments = ", ".join(
        f"{column} = %s" for column in columns
    )

    values = list(data.values())

    with conn.cursor() as cur:
        cur.execute(
            f"""
            UPDATE {table}
            SET {assignments}
            WHERE {fk_column} = %s
            """,
            (*values, fk_value)
        )

        if cur.rowcount == 0:
            insert_columns = [fk_column] + columns

            placeholders = ", ".join(
                ["%s"] * len(insert_columns)
            )

            cur.execute(
                f"""
                INSERT INTO {table} ({", ".join(insert_columns)})
                VALUES ({placeholders})
                """,
                (fk_value, *values)
            )


def replace_list(conn, table, fk_column, fk_value, values):
    """Replaces all elements belonging to a one-to-many relationship."""

    with conn.cursor() as cur:
        cur.execute(
            f"DELETE FROM {table} WHERE {fk_column} = %s",
            (fk_value,)
        )

        for value in values:
            cur.execute(
                f"""
                INSERT INTO {table} ({fk_column}, food_name)
                VALUES (%s, %s)
                """,
                (fk_value, value)
            )

def get_session_day(conn, session_id: str, session_date: date | None = None):
    with conn.cursor() as cur:
        cur.execute(
            """
            SELECT id
            FROM session_days
            WHERE session_id = %s
            AND session_date = %s
            """,
            (session_id, session_date)
        )

        result = cur.fetchone()

        if result is None:
            return None

        return result[0]

def get_existing_contexts(conn, session_day_id):
    with conn.cursor() as cur:
        cur.execute(
            """
            SELECT
                nc.id,
                fc.id
            FROM session_days sd
            LEFT JOIN nutritional_contexts nc
                ON nc.session_day_id = sd.id
            LEFT JOIN food_contexts fc
                ON fc.session_day_id = sd.id
            WHERE sd.id = %s
            """,
            (session_day_id,)
        )

        return cur.fetchone()

def update_nctx_fields(conn, nutritional_context_id, nutritional_context: NutritionalContext):
    # User profile
    if nutritional_context.user_profile is not None:
        upsert(
            conn,
            "user_profiles",
            "nutritional_context_id",
            nutritional_context_id,
            nutritional_context.user_profile.model_dump()
        )

    # Nutritional goals
    if nutritional_context.goals is not None:
        upsert(
            conn,
            "nutritional_goals",
            "nutritional_context_id",
            nutritional_context_id,
            nutritional_context.goals.model_dump()
        )

    # Current consumption
    if nutritional_context.current_consumption is not None:
        upsert(
            conn,
            "current_consumptions",
            "nutritional_context_id",
            nutritional_context_id,
            nutritional_context.current_consumption.model_dump()
        )

    # Remaining nutrients
    if nutritional_context.remaining_nutrients is not None:
        upsert(
            conn,
            "remaining_nutrients",
            "nutritional_context_id",
            nutritional_context_id,
            nutritional_context.remaining_nutrients.model_dump()
        )

    if nutritional_context.food_preferences is not None:
        with conn.cursor() as cur:
            cur.execute(
                """
                SELECT id
                FROM food_preference_sets
                WHERE nutritional_context_id = %s
                """,
                (nutritional_context_id,)
            )

            result = cur.fetchone()

            if result is None:
                cur.execute(
                    """
                    INSERT INTO food_preference_sets (
                        nutritional_context_id
                    )
                    VALUES (%s)
                    RETURNING id
                    """,
                    (nutritional_context_id,)
                )
                preference_set_id = cur.fetchone()[0]
            else:
                preference_set_id = result[0]

            replace_list(
                conn,
                "food_preferences",
                "preference_set_id",
                preference_set_id,
                nutritional_context.food_preferences.preferred_foods
            )

    if nutritional_context.food_restrictions is not None:
        with conn.cursor() as cur:
            cur.execute(
                """
                SELECT id
                FROM food_restrictions
                WHERE nutritional_context_id = %s
                """,
                (nutritional_context_id,)
            )

            result = cur.fetchone()

            if result is None:
                cur.execute(
                    """
                    INSERT INTO food_restrictions (
                        nutritional_context_id
                    )
                    VALUES (%s)
                    RETURNING id
                    """,
                    (nutritional_context_id,)
                )
                restriction_id = cur.fetchone()[0]
            else:
                restriction_id = result[0]

            restrictions = nutritional_context.food_restrictions

            replace_list(
                conn,
                "avoided_foods",
                "restriction_id",
                restriction_id,
                restrictions.avoided_foods
            )

            replace_list(
                conn,
                "unavailable_foods",
                "restriction_id",
                restriction_id,
                restrictions.unavailable_foods
            )

            replace_list(
                conn,
                "allergies",
                "restriction_id",
                restriction_id,
                restrictions.allergies
            )

def update_fctx_fields(conn, session_day_id, food_context_id, food_context: FoodContext):
    print(f"CALLING FUNCTION 'update_fctx_fields' with arguments: 'conn': {conn}, 'session_day_id': {session_day_id}, 'food_context_id': {food_context_id}, 'food_context': {food_context}")
    if food_context_id is None:
        with conn.cursor() as cur:
            cur.execute(
                """
                INSERT INTO food_contexts (session_day_id)
                VALUES (%s)
                RETURNING id
                """,
                (session_day_id,)
            )
            food_context_id = cur.fetchone()[0]

            # Remove previous meals and foods.
            # ON DELETE CASCADE removes associated ingredients
            # and meal_foods relationships.

            cur.execute(
                """
                DELETE FROM meals
                WHERE food_context_id = %s
                """,
                (food_context_id,)
            )

            cur.execute(
                """
                DELETE FROM foods
                WHERE food_context_id = %s
                """,
                (food_context_id,)
            )

            # -------------------------------------------------
            # 7. Insert updated meals, foods and ingredients
            # -------------------------------------------------

            for meal in food_context.meals:

                cur.execute(
                    """
                    INSERT INTO meals (
                        food_context_id,
                        name
                    )
                    VALUES (%s, %s)
                    RETURNING id
                    """,
                    (food_context_id, meal.name)
                )

                meal_id = cur.fetchone()[0]

                for food in meal.involved_foods:

                    cur.execute(
                        """
                        INSERT INTO foods (
                            food_context_id,
                            name,
                            classification,
                            brand
                        )
                        VALUES (%s, %s, %s, %s)
                        RETURNING id
                        """,
                        (
                            food_context_id,
                            food.name,
                            food.classification,
                            food.brand
                        )
                    )

                    food_id = cur.fetchone()[0]

                    # Link food to meal
                    cur.execute(
                        """
                        INSERT INTO meal_foods (
                            meal_id,
                            food_id,
                            food_context_id
                        )
                        VALUES (%s, %s, %s)
                        """,
                        (
                            meal_id,
                            food_id,
                            food_context_id
                        )
                    )

                    # Insert ingredients
                    for ingredient in food.ingredients:

                        nutrients = ingredient.nutrients_per_100g

                        cur.execute(
                            """
                            INSERT INTO ingredients (
                                food_id,
                                name,
                                quantity_g,
                                calories_kcal,
                                protein_g,
                                carbohydrates_g,
                                fats_g
                            )
                            VALUES (%s, %s, %s, %s, %s, %s, %s)
                            """,
                            (
                                food_id,
                                ingredient.name,
                                ingredient.quantity_g,
                                nutrients.calories_kcal,
                                nutrients.protein_g,
                                nutrients.carbohydrates_g,
                                nutrients.fats_g
                            )
                        )
