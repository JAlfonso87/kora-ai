#!/bin/sh
set -e

python -m app.mcp_module.planner_server.server_init &
python -m app.mcp_module.knowledge_server.server_init &

exec uvicorn app.main:app \
    --host 0.0.0.0 \
    --port 8000