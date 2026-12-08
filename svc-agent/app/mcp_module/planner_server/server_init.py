from fastmcp import FastMCP

from app.toolbox_module.planner_tools.tool_adapter_planner import *

mcp = FastMCP("Planner Tools Server")

mcp.tool(calculate_current_consumption)
mcp.tool(calculate_nutritional_requirements)
mcp.tool(calculate_remaining_nutrients)
mcp.tool(register_new_meal)

if __name__ == "__main__":
    mcp.run(
        transport = "http",
        host = "0.0.0.0",
        port = 8011
    )