
from fastmcp import FastMCP

from app.toolbox_module.planner_tools.tool_functions_planner import PlannerTools
from app.toolbox_module.planner_tools.tool_adapter_planner import PlannerToolsAdapter

mcp = FastMCP("Planner Tools Server")

planner_service = PlannerTools()

planner_tools = PlannerToolsAdapter(planner_service)

mcp.tool(planner_tools.calculate_current_consumption)
mcp.tool(planner_tools.calculate_nutritional_requirements)
mcp.tool(planner_tools.calculate_remaining_nutrients)
mcp.tool(planner_tools.register_new_meal)

if __name__ == "__main__":
    mcp.run(
        transport="http",
        host="0.0.0.0",
        port=8011
    )
