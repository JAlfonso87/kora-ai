
import json

from app.toolbox_module.general_tools.models.output_models_general import (
    SubAgentToolResponse,
    PlannerExecutionResponse
)


class ToolHandlerPlanner:

    def __init__(
        self,
        tools,
        session_id: str
    ):

        self.tools = {
            tool.name: tool
            for tool in tools
        }

        self.session_id = session_id

    async def handle(
        self,
        tool_call: dict
    ) -> PlannerExecutionResponse:

        tool_name = tool_call.get("name")
        tool_args = tool_call.get("args", {})

        print(f"\nHANDLING PLANNER TOOL '{tool_name}' WITH ARGUMENTS: {tool_args}")

        if tool_name not in self.tools:
            raise ValueError(f"Planner tool no encontrada: {tool_name}")

        arguments = {
            "session_id": self.session_id,
            "args": tool_args
        }

        tool = self.tools[tool_name]
        result = await tool.ainvoke(arguments)

        if isinstance(result, str):
            response = json.loads(result)

        elif isinstance(result, dict):
            response = json.loads(result["text"]) if "text" in result else result

        elif isinstance(result, list):

            if all(
                isinstance(item, dict) and "text" in item
                for item in result
            ):

                decoded = [
                    json.loads(item["text"])
                    for item in result
                ]

                response = []

                for item in decoded:
                    if isinstance(item, list):
                        response.extend(item)
                    else:
                        response.append(item)

            else:
                response = result

        else:
            raise TypeError(f"Respuesta MCP no soportada: {type(result)}")

        if isinstance(response, list):

            if (
                len(response) == 1
                and isinstance(response[0], dict)
                and "results" in response[0]
            ):
                response = response[0]

        if isinstance(response, dict) and "results" in response:

            results = response.get("results", [])

            if not isinstance(results, list):
                raise TypeError(
                    f"El campo 'results' de la tool '{tool_name}' "
                    f"debe ser una lista."
                )

            return PlannerExecutionResponse(
                results=[
                    SubAgentToolResponse.model_validate(item)
                    for item in results
                ],
                nutritional_context=response.get(
                    "nutritional_context"
                ),
                food_context=response.get(
                    "food_context"
                )
            )

        if isinstance(response, dict):
            response = [response]

        if not isinstance(response, list):
            raise TypeError(
                f"La tool '{tool_name}' devolvió "
                f"un formato no soportado: {type(response)}"
            )

        result = PlannerExecutionResponse(
            results=[
                SubAgentToolResponse.model_validate(item)
                for item in response
            ]
        )
        
        print(f"\nFINISHED HANDLING OF PLANNER TOOL '{tool_name}'")
        print(f"RETURNING: {result}")

        return result
