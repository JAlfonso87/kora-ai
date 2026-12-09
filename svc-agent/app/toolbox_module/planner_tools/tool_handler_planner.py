
import json

from app.toolbox_module.general_tools.models.output_models_general import (
    SubAgentToolResponse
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
    ) -> list[SubAgentToolResponse]:

        tool_name = tool_call.get("name")
        tool_args = tool_call.get("args", {})

        print(
            f"(PLANNER TOOL HANDLER): EXECUTING "
            f"'{tool_name}' WITH ARGUMENTS: {tool_args}"
        )

        if tool_name not in self.tools:
            raise ValueError(
                f"Planner tool no encontrada: {tool_name}"
            )

        arguments = {
            "session_id": self.session_id,
            "args": tool_args
        }

        tool = self.tools[tool_name]

        result = await tool.ainvoke(arguments)

        # 1. Extraer el contenido de la respuesta MCP
        if isinstance(result, str):
            response = json.loads(result)

        elif isinstance(result, dict):
            if "text" in result:
                response = json.loads(result["text"])
            else:
                response = result

        elif isinstance(result, list):

            # Respuesta MCP con bloques de contenido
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
            raise TypeError(
                f"Respuesta MCP no soportada: {type(result)}"
            )

        # 2. Normalizar respuestas individuales
        if isinstance(response, dict):
            response = [response]

        if not isinstance(response, list):
            raise TypeError(
                f"La tool '{tool_name}' devolvió "
                f"un formato no soportado: {type(response)}"
            )

        # 3. Validar y estructurar todas las respuestas
        payload = [
            SubAgentToolResponse.model_validate(item)
            for item in response
        ]

        print("\nfunction: 'planner_handler'")
        print(f"returning: {payload}")

        return payload
