from langchain_core.messages import SystemMessage, HumanMessage

from app.ai_module.agents.structurer.structurer_agent import StructurerAgent

from app.context_module.nutritional_profile.models import NutritionalContext, Goals
from app.context_module.food_profile.models import FoodContext, Meal
from app.context_module.food_profile.manager import FoodContextManager
from app.context_module.nutritional_profile.manager import NutritionalContextManager
from app.context_module.nutritional_profile.enforcer import context_enforcer
from app.context_module.food_profile.enforcer import food_context_enforcer

from app.toolbox_module.planner_tools.models.input_models_planner import MealRegistrationInput, GoalArchtypeInput
from app.toolbox_module.general_tools.models.output_models_general import SubAgentToolResponse



class PlannerTools:

    def __init__(
        self,
        nutritional_context_manager: NutritionalContextManager | None = None,
        food_context_manager: FoodContextManager | None = None
    ):
        self.nutritional_context_manager = nutritional_context_manager or NutritionalContextManager()
        self.food_context_manager = food_context_manager or FoodContextManager()

    def register_new_meal(self, session_id: str, args: MealRegistrationInput) -> dict:
        print(f"\nCALLING FUNCTION 'register_new_meal' WITH ARGUMENTS 'session_id': {session_id}, 'args': {args}")
        
        nutritional_context = self.nutritional_context_manager.get_context(session_id)
        meal_translator = StructurerAgent(Meal)

        structured_meal = meal_translator.invoke([
            SystemMessage(content="""
                Toma la descripción de los alimentos del usuario y
                tradúcelo al esquema designado. Realiza las estimaciones
                necesarias para adaptar correctamente las cantidades
                a los esquemas de valores nutricionales.
            """),
            HumanMessage(content=f"""
                Descripción del alimento:
                {args.meal_description}
            """)
        ])

        new_meal = {
            "action": "REGISTERED_NEW_MEAL",
            "content": structured_meal.model_dump()
        }

        food_context = food_context_enforcer(
            manager=self.food_context_manager,
            session_id=session_id,
            messages=[new_meal]
        )

        current_consumption = self.calculate_current_consumption(food_context)

        nutritional_context = context_enforcer(
            nutritional_context,
            manager=self.nutritional_context_manager,
            session_id=session_id,
            messages=[
                current_consumption,
            ],
            consumption_update=True
        )

        remaining_nutrients = self.calculate_remaining_nutrients(nutritional_context, current_consumption["content"])

        nutritional_context = context_enforcer(
            nutritional_context,
            manager=self.nutritional_context_manager,
            session_id=session_id,
            messages=[
                remaining_nutrients
            ],
            consumption_update=True
        )

        payload = [
            SubAgentToolResponse(**new_meal),
            SubAgentToolResponse(**current_consumption),
            SubAgentToolResponse(**remaining_nutrients)
        ]

        result = {
            "results": [
                response.model_dump()
                for response in payload
            ],
            "nutritional_context": (
                nutritional_context.model_dump()
                if nutritional_context is not None
                else None
            ),
            "food_context": (
                food_context.model_dump()
                if food_context is not None
                else None
            )
        }

        print(f"\nFINISHED EXECUTION OF FUNCTION 'register_new_meal'")
        print(f"RETURNING: {result}")

        return result

    def calculate_current_consumption(self, food_context: FoodContext) -> dict:
        print(f"\nCALLING FUNCTION 'calculate_current_consumption' WITH ARGUMENTS 'food_context': {food_context}")

        calories_kcal = 0.0
        fats_g = 0.0
        protein_g = 0.0
        carbohydrates_g = 0.0

        for meal in food_context.meals:
            for food in meal.involved_foods:
                for ingredient in food.ingredients:

                    proportion = ingredient.quantity_g / 100

                    nutrients = ingredient.nutrients_per_100g

                    calories_kcal += (
                        nutrients.calories_kcal * proportion
                    )

                    fats_g += nutrients.fats_g * proportion

                    protein_g += nutrients.protein_g * proportion

                    carbohydrates_g += (
                        nutrients.carbohydrates_g * proportion
                    )

        result = {
            "action": "CALCULATED_CURRENT_CONSUMPTION",
            "content": {
                "calories_kcal": calories_kcal,
                "fats_g": fats_g,
                "protein_g": protein_g,
                "carbohydrates_g": carbohydrates_g
            }
        }

        print(f"\nFINISHED EXECUTION OF FUNCTION 'calculate_current_consumption'")
        print(f"RETURNING: {result}")

        return result

    def calculate_nutritional_requirements(self, args: GoalArchtypeInput) -> list[dict]:
        print(f"\nCALLING FUNCTION 'calculate_nutritional_requirements' WITH ARGUMENTS 'args': {args}")

        goal_setter = StructurerAgent(Goals)

        goals = goal_setter.invoke([
            SystemMessage(content="""
                Toma el objetivo principal del plan, y asigna valores
                de objetivo diario de calorías, carbohidratos,
                proteínas y grasas.
            """),
            HumanMessage(content=f"""
                Objetivo principal del plan:
                {args.primary_goal}
            """)
        ])

        response = SubAgentToolResponse(
            action="REGISTERED_NUTRITIONAL_GOALS",
            content=goals.model_dump()
        )

        result = [response.model_dump()]

        print(f"\nFINISHED EXECUTION OF FUNCTION 'calculate_nutritional_requirements'")
        print(f"RETURNING: {result}")
    
        return result

    def calculate_remaining_nutrients(self, nutritional_context: NutritionalContext, current_consumption: dict | None = None) -> dict:
        print(f"\nCALLING FUNCTION 'calculate_remaining_nutrients' WITH ARGUMENTS 'nutritional_context': {nutritional_context}, 'current_consumption': {current_consumption}")

        if nutritional_context is None:
            raise ValueError(
                "No existe un contexto nutricional para esta sesión."
            )

        if nutritional_context.goals is None:
            raise ValueError("No existen objetivos nutricionales registrados.")

        if current_consumption is None:
            if nutritional_context.current_consumption is None:
                raise ValueError("No existe información de consumo nutricional.")
            current_consumption = (nutritional_context.current_consumption.model_dump())

        targets = {
            "calories_kcal": (
                nutritional_context.goals.calorie_target_kcal
            ),
            "protein_g": (
                nutritional_context.goals.protein_target_g
            ),
            "fats_g": (
                nutritional_context.goals.fats_target_g
            ),
            "carbohydrates_g": (
                nutritional_context.goals.carbohydrates_target_g
            )
        }

        remaining = {
            key: targets[key] - current_consumption[key]
            for key in targets
        }

        result = {
            "action": "CALCULATED_REMAINING_NUTRIENTS",
            "content": remaining
        }

        print(f"\nFINISHED EXECUTION OF FUNCTION 'calculate_remaining_nutrients'")
        print(f"RETURNING: {result}")

        return result
