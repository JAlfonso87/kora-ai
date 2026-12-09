
from uuid import UUID

from pydantic import ValidationError

from app.context_module.context_db.connection_pool import pool
from app.context_module.nutritional_profile.models import NutritionalContext
from app.context_module.food_profile.models import FoodContext


def get_nutritional_context(session_day_id) -> NutritionalContext | None:

    query = """
        SELECT jsonb_build_object(

            'user_profile', (
                SELECT jsonb_build_object(
                    'age', up.age,
                    'sex', up.sex,
                    'weight_kg', up.weight_kg,
                    'height_cm', up.height_cm,
                    'activity_level', up.activity_level
                )
                FROM user_profiles up
                WHERE up.nutritional_context_id = nc.id
            ),

            'goals', (
                SELECT jsonb_build_object(
                    'primary_goal', ng.primary_goal,
                    'calorie_target_kcal', ng.calorie_target_kcal,
                    'protein_target_g', ng.protein_target_g,
                    'fats_target_g', ng.fats_target_g,
                    'carbohydrates_target_g', ng.carbohydrates_target_g
                )
                FROM nutritional_goals ng
                WHERE ng.nutritional_context_id = nc.id
            ),

            'current_consumption', (
                SELECT jsonb_build_object(
                    'calories_kcal', cc.calories_kcal,
                    'protein_g', cc.protein_g,
                    'fats_g', cc.fats_g,
                    'carbohydrates_g', cc.carbohydrates_g
                )
                FROM current_consumptions cc
                WHERE cc.nutritional_context_id = nc.id
            ),

            'remaining_nutrients', (
                SELECT jsonb_build_object(
                    'calories_kcal', rn.calories_kcal,
                    'protein_g', rn.protein_g,
                    'fats_g', rn.fats_g,
                    'carbohydrates_g', rn.carbohydrates_g
                )
                FROM remaining_nutrients rn
                WHERE rn.nutritional_context_id = nc.id
            ),

            'food_preferences', (
                SELECT jsonb_build_object(
                    'preferred_foods',
                    COALESCE(
                        (
                            SELECT jsonb_agg(
                                fp.food_name ORDER BY fp.id
                            )
                            FROM food_preferences fp
                            WHERE fp.preference_set_id = fps.id
                        ),
                        '[]'::jsonb
                    )
                )
                FROM food_preference_sets fps
                WHERE fps.nutritional_context_id = nc.id
            ),

            'food_restrictions', (
                SELECT jsonb_build_object(

                    'avoided_foods',
                    COALESCE(
                        (
                            SELECT jsonb_agg(
                                af.food_name ORDER BY af.id
                            )
                            FROM avoided_foods af
                            WHERE af.restriction_id = fr.id
                        ),
                        '[]'::jsonb
                    ),

                    'unavailable_foods',
                    COALESCE(
                        (
                            SELECT jsonb_agg(
                                uf.food_name ORDER BY uf.id
                            )
                            FROM unavailable_foods uf
                            WHERE uf.restriction_id = fr.id
                        ),
                        '[]'::jsonb
                    ),

                    'allergies',
                    COALESCE(
                        (
                            SELECT jsonb_agg(
                                a.food_name ORDER BY a.id
                            )
                            FROM allergies a
                            WHERE a.restriction_id = fr.id
                        ),
                        '[]'::jsonb
                    )

                )
                FROM food_restrictions fr
                WHERE fr.nutritional_context_id = nc.id
            )

        ) AS context

        FROM nutritional_contexts nc
        WHERE nc.session_day_id = %s;
    """

    with pool.connection() as conn:
        with conn.cursor() as cur:
            row = cur.execute(
                query,
                (session_day_id,)
            ).fetchone()

    if row is None:
        return None

    return NutritionalContext.model_validate(row[0])

def get_food_context(
    session_day_id
) -> FoodContext | None:

    query = """
        SELECT jsonb_build_object(

            'meals',
            COALESCE(
                (
                    SELECT jsonb_agg(

                        jsonb_build_object(

                            'name', m.name,

                            'involved_foods',
                            COALESCE(
                                (
                                    SELECT jsonb_agg(

                                        jsonb_build_object(

                                            'name', f.name,
                                            'classification', f.classification,
                                            'brand', f.brand,

                                            'ingredients',
                                            COALESCE(
                                                (
                                                    SELECT jsonb_agg(

                                                        jsonb_build_object(

                                                            'name', i.name,
                                                            'quantity_g', i.quantity_g,

                                                            'nutrients_per_100g',
                                                            jsonb_build_object(

                                                                'calories_kcal',
                                                                i.calories_kcal
                                                                    / i.quantity_g * 100,

                                                                'protein_g',
                                                                i.protein_g
                                                                    / i.quantity_g * 100,

                                                                'carbohydrates_g',
                                                                i.carbohydrates_g
                                                                    / i.quantity_g * 100,

                                                                'fats_g',
                                                                i.fats_g
                                                                    / i.quantity_g * 100

                                                            )
                                                        )

                                                        ORDER BY i.id

                                                    )
                                                    FROM ingredients i
                                                    WHERE i.food_id = f.id
                                                ),
                                                '[]'::jsonb
                                            )

                                        )

                                        ORDER BY f.id

                                    )
                                    FROM meal_foods mf
                                    JOIN foods f
                                        ON f.id = mf.food_id
                                    WHERE mf.meal_id = m.id
                                      AND mf.food_context_id = fc.id

                                ),
                                '[]'::jsonb
                            )

                        )

                        ORDER BY m.id

                    )
                    FROM meals m
                    WHERE m.food_context_id = fc.id
                ),
                '[]'::jsonb
            )

        ) AS context

        FROM food_contexts fc
        WHERE fc.session_day_id = %s;
    """

    with pool.connection() as conn:
        with conn.cursor() as cur:
            row = cur.execute(
                query,
                (session_day_id,)
            ).fetchone()

    if row is None:
        return None

    return FoodContext.model_validate(row[0])

