
-- =====================================================
-- SESSIONS
-- =====================================================

CREATE TABLE sessions (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),

    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE session_days (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),

    session_id UUID NOT NULL
        REFERENCES sessions(id)
        ON DELETE CASCADE,

    session_date DATE NOT NULL,

    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),

    UNIQUE (session_id, session_date),
    UNIQUE (id, session_id)
);


-- =====================================================
-- NUTRITIONAL CONTEXTS
-- =====================================================

CREATE TABLE nutritional_contexts (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),

    session_day_id UUID NOT NULL UNIQUE
        REFERENCES session_days(id)
        ON DELETE CASCADE
);

CREATE TABLE user_profiles (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),

    nutritional_context_id UUID NOT NULL UNIQUE
        REFERENCES nutritional_contexts(id)
        ON DELETE CASCADE,

    age INTEGER CHECK (age > 0),

    sex VARCHAR(10)
        CHECK (sex IN ('male', 'female')),

    weight_kg NUMERIC(7,2)
        CHECK (weight_kg > 0),

    height_cm NUMERIC(7,2)
        CHECK (height_cm > 0),

    activity_level VARCHAR(20)
        CHECK (
            activity_level IN (
                'sedentary',
                'low',
                'moderate',
                'active'
            )
        )
);

CREATE TABLE nutritional_goals (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),

    nutritional_context_id UUID NOT NULL UNIQUE
        REFERENCES nutritional_contexts(id)
        ON DELETE CASCADE,

    primary_goal VARCHAR(20)
        CHECK (
            primary_goal IN (
                'weight_loss',
                'muscle_gain',
                'maintenance'
            )
        ),

    calorie_target_kcal NUMERIC(10,2)
        CHECK (calorie_target_kcal > 0),

    protein_target_g NUMERIC(10,2)
        CHECK (protein_target_g > 0),

    fats_target_g NUMERIC(10,2)
        CHECK (fats_target_g > 0),

    carbohydrates_target_g NUMERIC(10,2)
        CHECK (carbohydrates_target_g > 0)
);

CREATE TABLE current_consumptions (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),

    nutritional_context_id UUID NOT NULL UNIQUE
        REFERENCES nutritional_contexts(id)
        ON DELETE CASCADE,

    calories_kcal NUMERIC(10,2)
        CHECK (calories_kcal >= 0),

    protein_g NUMERIC(10,2)
        CHECK (protein_g >= 0),

    fats_g NUMERIC(10,2)
        CHECK (fats_g >= 0),

    carbohydrates_g NUMERIC(10,2)
        CHECK (carbohydrates_g >= 0)
);

CREATE TABLE remaining_nutrients (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),

    nutritional_context_id UUID NOT NULL UNIQUE
        REFERENCES nutritional_contexts(id)
        ON DELETE CASCADE,

    calories_kcal NUMERIC(10,2)
        CHECK (calories_kcal >= 0),

    protein_g NUMERIC(10,2)
        CHECK (protein_g >= 0),

    fats_g NUMERIC(10,2)
        CHECK (fats_g >= 0),

    carbohydrates_g NUMERIC(10,2)
        CHECK (carbohydrates_g >= 0)
);

CREATE TABLE food_preference_sets (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),

    nutritional_context_id UUID NOT NULL UNIQUE
        REFERENCES nutritional_contexts(id)
        ON DELETE CASCADE
);

CREATE TABLE food_preferences (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),

    preference_set_id UUID NOT NULL
        REFERENCES food_preference_sets(id)
        ON DELETE CASCADE,

    food_name TEXT NOT NULL
);

CREATE TABLE food_restrictions (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),

    nutritional_context_id UUID NOT NULL UNIQUE
        REFERENCES nutritional_contexts(id)
        ON DELETE CASCADE
);

CREATE TABLE avoided_foods (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),

    restriction_id UUID NOT NULL
        REFERENCES food_restrictions(id)
        ON DELETE CASCADE,

    food_name TEXT NOT NULL
);

CREATE TABLE unavailable_foods (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),

    restriction_id UUID NOT NULL
        REFERENCES food_restrictions(id)
        ON DELETE CASCADE,

    food_name TEXT NOT NULL
);

CREATE TABLE allergies (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),

    restriction_id UUID NOT NULL
        REFERENCES food_restrictions(id)
        ON DELETE CASCADE,

    food_name TEXT NOT NULL
);


-- =====================================================
-- FOOD CONTEXT
-- =====================================================

CREATE TABLE food_contexts (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),

    session_day_id UUID NOT NULL UNIQUE
        REFERENCES session_days(id)
        ON DELETE CASCADE
);

CREATE TABLE meals (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),

    food_context_id UUID NOT NULL
        REFERENCES food_contexts(id)
        ON DELETE CASCADE,

    name TEXT NOT NULL,

    UNIQUE (id, food_context_id)
);

CREATE TABLE foods (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),

    food_context_id UUID NOT NULL
        REFERENCES food_contexts(id)
        ON DELETE CASCADE,

    name TEXT NOT NULL,

    classification VARCHAR(20) NOT NULL
        CHECK (
            classification IN ('regular', 'processed')
        ),

    brand TEXT,

    UNIQUE (id, food_context_id)
);

CREATE TABLE meal_foods (
    meal_id UUID NOT NULL,

    food_id UUID NOT NULL,

    food_context_id UUID NOT NULL,

    PRIMARY KEY (meal_id, food_id),

    FOREIGN KEY (meal_id, food_context_id)
        REFERENCES meals(id, food_context_id)
        ON DELETE CASCADE,

    FOREIGN KEY (food_id, food_context_id)
        REFERENCES foods(id, food_context_id)
        ON DELETE CASCADE
);

CREATE TABLE ingredients (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),

    food_id UUID NOT NULL
        REFERENCES foods(id)
        ON DELETE CASCADE,

    name TEXT NOT NULL,

    quantity_g NUMERIC(10,2) NOT NULL
        CHECK (quantity_g > 0),

    calories_kcal NUMERIC(10,2) NOT NULL
        CHECK (calories_kcal >= 0),

    protein_g NUMERIC(10,2) NOT NULL
        CHECK (protein_g >= 0),

    carbohydrates_g NUMERIC(10,2) NOT NULL
        CHECK (carbohydrates_g >= 0),

    fats_g NUMERIC(10,2) NOT NULL
        CHECK (fats_g >= 0)
);
