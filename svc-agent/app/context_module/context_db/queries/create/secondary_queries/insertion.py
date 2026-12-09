from datetime import date

from app.context_module.nutritional_profile.models import NutritionalContext
from app.context_module.food_profile.models import FoodContext

# NUTRITIONAL CONTEXT INSERTION QUERIES

def create_session_day(conn, session_id: int, session_date: date) -> int:

    with conn.cursor() as cur:
        cur.execute(
            """
            INSERT INTO session_days (session_id, session_date)
            VALUES (%s, %s)
            ON CONFLICT (session_id, session_date)
            DO UPDATE SET session_date = EXCLUDED.session_date
            RETURNING id;
            """,
            (session_id, session_date),
        )

        return cur.fetchone()[0]


def create_nutritional_context(conn, session_day_id: int) -> int:
    with conn.cursor() as cur:
        cur.execute(
            """
            INSERT INTO nutritional_contexts (session_day_id)
            VALUES (%s)
            ON CONFLICT (session_day_id)
            DO UPDATE SET session_day_id = EXCLUDED.session_day_id
            RETURNING id;
            """,
            (session_day_id,),
        )

        return cur.fetchone()[0]


def create_food_context(conn, session_day_id: int) -> int:

    with conn.cursor() as cur:
        cur.execute(
            """
            INSERT INTO food_contexts (session_day_id)
            VALUES (%s)
            ON CONFLICT (session_day_id)
            DO UPDATE SET session_day_id = EXCLUDED.session_day_id
            RETURNING id;
            """,
            (session_day_id,),
        )

        return cur.fetchone()[0]

def insert_user_profile(conn, context_id, profile):

    if profile is None:
        return

    with conn.cursor() as cur:
        cur.execute(
            """
            INSERT INTO user_profiles (
                nutritional_context_id,
                age,
                sex,
                weight_kg,
                height_cm,
                activity_level
            )
            VALUES (%s, %s, %s, %s, %s, %s);
            """,
            (
                context_id,
                profile.age,
                profile.sex,
                profile.weight_kg,
                profile.height_cm,
                profile.activity_level,
            ),
        )

def insert_goals(conn, context_id, goals):

    if goals is None:
        return

    with conn.cursor() as cur:
        cur.execute(
            """
            INSERT INTO nutritional_goals (
                nutritional_context_id,
                primary_goal,
                calorie_target_kcal,
                protein_target_g,
                fats_target_g,
                carbohydrates_target_g
            )
            VALUES (%s, %s, %s, %s, %s, %s);
            """,
            (
                context_id,
                goals.primary_goal,
                goals.calorie_target_kcal,
                goals.protein_target_g,
                goals.fats_target_g,
                goals.carbohydrates_target_g,
            ),
        )

def insert_current_consumption(conn, context_id, consumption):

    if consumption is None:
        return

    with conn.cursor() as cur:
        cur.execute(
            """
            INSERT INTO current_consumptions (
                nutritional_context_id,
                calories_kcal,
                protein_g,
                fats_g,
                carbohydrates_g
            )
            VALUES (%s, %s, %s, %s, %s);
            """,
            (
                context_id,
                consumption.calories_kcal,
                consumption.protein_g,
                consumption.fats_g,
                consumption.carbohydrates_g,
            ),
        )

def insert_remaining_nutrients(conn, context_id, nutrients):

    if nutrients is None:
        return

    with conn.cursor() as cur:
        cur.execute(
            """
            INSERT INTO remaining_nutrients (
                nutritional_context_id,
                calories_kcal,
                protein_g,
                fats_g,
                carbohydrates_g
            )
            VALUES (%s, %s, %s, %s, %s);
            """,
            (
                context_id,
                nutrients.calories_kcal,
                nutrients.protein_g,
                nutrients.fats_g,
                nutrients.carbohydrates_g,
            ),
        )

def insert_food_preferences(conn, context_id, preferences):

    if preferences is None:
        return

    with conn.cursor() as cur:

        cur.execute(
            """
            INSERT INTO food_preference_sets (
                nutritional_context_id
            )
            VALUES (%s)
            RETURNING id;
            """,
            (context_id,),
        )

        preference_set_id = cur.fetchone()[0]

        if preferences.preferred_foods:

            cur.executemany(
                """
                INSERT INTO food_preferences (
                    preference_set_id,
                    food_name
                )
                VALUES (%s, %s);
                """,
                [
                    (preference_set_id, food)
                    for food in preferences.preferred_foods
                ],
            )

def insert_food_restrictions(conn, context_id, restrictions):

    if restrictions is None:
        return

    with conn.cursor() as cur:

        cur.execute(
            """
            INSERT INTO food_restrictions (
                nutritional_context_id
            )
            VALUES (%s)
            RETURNING id;
            """,
            (context_id,),
        )

        restriction_id = cur.fetchone()[0]

        restriction_data = {
            "avoided_foods": restrictions.avoided_foods,
            "unavailable_foods": restrictions.unavailable_foods,
            "allergies": restrictions.allergies,
        }

        tables = {
            "avoided_foods": "avoided_foods",
            "unavailable_foods": "unavailable_foods",
            "allergies": "allergies",
        }

        for attribute, table in tables.items():

            foods = restriction_data[attribute]

            if not foods:
                continue

            query = f"""
                INSERT INTO {table} (
                    restriction_id,
                    food_name
                )
                VALUES (%s, %s);
            """

            cur.executemany(
                query,
                [
                    (restriction_id, food)
                    for food in foods
                ],
            )

def insert_nutritional_data(
    conn,
    nutritional_context_id: int,
    context: NutritionalContext,
):
    insert_user_profile(
        conn,
        nutritional_context_id,
        context.user_profile,
    )

    insert_goals(
        conn,
        nutritional_context_id,
        context.goals,
    )

    insert_current_consumption(
        conn,
        nutritional_context_id,
        context.current_consumption,
    )

    insert_remaining_nutrients(
        conn,
        nutritional_context_id,
        context.remaining_nutrients,
    )

    insert_food_preferences(
        conn,
        nutritional_context_id,
        context.food_preferences,
    )

    insert_food_restrictions(
        conn,
        nutritional_context_id,
        context.food_restrictions,
    )

# FOOD CONTEXT INSERTION QUERIES

def insert_meal(conn, food_context_id, meal):

    with conn.cursor() as cur:

        cur.execute(
            """
            INSERT INTO meals (
                food_context_id,
                name
            )
            VALUES (%s, %s)
            RETURNING id;
            """,
            (
                food_context_id,
                meal.name,
            ),
        )

        return cur.fetchone()[0]

def insert_food(conn, food_context_id, food):

    with conn.cursor() as cur:

        cur.execute(
            """
            INSERT INTO foods (
                food_context_id,
                name,
                classification,
                brand
            )
            VALUES (%s, %s, %s, %s)
            RETURNING id;
            """,
            (
                food_context_id,
                food.name,
                food.classification,
                food.brand,
            ),
        )

        return cur.fetchone()[0]

def insert_ingredients(conn, food_id, ingredients):

    if not ingredients:
        return

    with conn.cursor() as cur:

        cur.executemany(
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
            VALUES (%s, %s, %s, %s, %s, %s, %s);
            """,
            [
                (
                    food_id,
                    ingredient.name,
                    ingredient.quantity_g,
                    ingredient.nutrients_per_100g.calories_kcal,
                    ingredient.nutrients_per_100g.protein_g,
                    ingredient.nutrients_per_100g.carbohydrates_g,
                    ingredient.nutrients_per_100g.fats_g,
                )
                for ingredient in ingredients
            ],
        )

def associate_food_with_meal(
    conn,
    meal_id,
    food_id,
    food_context_id,
):

    with conn.cursor() as cur:

        cur.execute(
            """
            INSERT INTO meal_foods (
                meal_id,
                food_id,
                food_context_id
            )
            VALUES (%s, %s, %s);
            """,
            (
                meal_id,
                food_id,
                food_context_id,
            ),
        )
    
def insert_food_data(conn, food_context_id, context: FoodContext):

    for meal in context.meals:

        # 1. Insert meal
        meal_id = insert_meal(
            conn,
            food_context_id,
            meal,
        )

        # 2. Insert foods associated with this meal
        for food in meal.involved_foods:

            food_id = insert_food(
                conn,
                food_context_id,
                food,
            )

            # 3. Insert food ingredients
            insert_ingredients(
                conn,
                food_id,
                food.ingredients,
            )

            # 4. Associate food with meal
            associate_food_with_meal(
                conn,
                meal_id,
                food_id,
                food_context_id,
            )

def create_session(conn, session_id: str):
    with conn.cursor() as cur:
        cur.execute(
            """
            INSERT INTO sessions (id)
            VALUES (%s)
            ON CONFLICT DO NOTHING
            ;
            """,
            (
                session_id,
            ),
        )