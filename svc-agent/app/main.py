from fastapi import FastAPI, HTTPException, Form, File, UploadFile
from fastapi.middleware.cors import CORSMiddleware
import json
import logging
import traceback
import uuid

from app.models import AgentResponse, AgentRequest

from app.ai_module.agents.general.general_agent import GeneralAgent
from app.ai_module.memory_manager.memory import Memory
from app.ai_module.memory_manager.memory_tester import MemoryTester

from app.context_module.nutritional_profile.models import NutritionalContext

from app.context_module.context_db.connection_pool import pool
from app.context_module.context_db.queries.create.secondary_queries.insertion import create_session

from app.toolbox_module.vision_tools.tool_functions_vision import IMAGE_DICT

app = FastAPI(
    title="Kora AI - Agent Service",
    version="1.0.0",
)

logger = logging.getLogger(__name__)
# ---------- CORS ----------
app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:5500",
        "http://127.0.0.1:5500",
        "http://localhost:8080",
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

REQUEST_IMAGE_KEY = "request_image"

general_agent = None


@app.get("/")
def health_check():
    return {
        "message": "Kora AI Agent Service is running"
    }


@app.get("/tests/memory")
async def test_memory():
    MemoryTester(str(uuid.uuid4())).start_test()
    return {"message": "RUNNING TESTS. CHECK SERVER CONSOLE FOR RESULTS."}


@app.post("/agent/query", response_model=AgentResponse)
async def query_agent(
    message: str = Form(...),
    session_id: str = Form(""),
    nutritional_context: str = Form(""),
    image: UploadFile | None = File(None),
):
    global general_agent

    # Inicializar o recuperar sesión
    current_session_id = session_id or str(uuid.uuid4())
    with pool.connection() as conn:
        create_session(conn, current_session_id)

    if general_agent is None:
        general_agent = await GeneralAgent.create(current_session_id)
    elif current_session_id != general_agent.session_id:
        general_agent = await GeneralAgent.create(current_session_id)

    try:
        # 1. Limpiar imagen anterior
        IMAGE_DICT.pop(REQUEST_IMAGE_KEY, None)

        # 2. Procesar imagen recibida
        if image is not None and image.filename:
            image_bytes = await image.read()

            if image_bytes:
                IMAGE_DICT[REQUEST_IMAGE_KEY] = image_bytes

        # 3. Llamar al agente
        response_text, vision_result = (
            await general_agent.generate_response(message)
        )

        return AgentResponse(
            response=response_text,
            session_id=general_agent.session_id,
            vision_result=vision_result,
        )

    except ValueError as exc:
        logger.error(
            "ValueError while generating response:\n"
            "  Type: %s\n"
            "  Message: %s\n"
            "  Traceback:\n%s",
            type(exc).__name__,
            str(exc),
            traceback.format_exc(),
        )

        raise HTTPException(
            status_code=400,
            detail=f"ValueError: {type(exc).__name__}: {exc}",
        ) from exc

    except Exception as exc:
        logger.error(
            "Unexpected exception while generating response:\n"
            "  Type: %s\n"
            "  Message: %s\n"
            "  Traceback:\n%s",
            type(exc).__name__,
            str(exc),
            traceback.format_exc(),
        )

        raise HTTPException(
            status_code=500,
            detail=f"Unexpected error: {type(exc).__name__}: {exc}",
        ) from exc

"""
@app.delete("/agent/memory/{session_id}")
def reset_memory(session_id: str):
    if not general_memory.session_id:
        error = {
            "message": f"Could not clear history for session '{session_id}'.",
            "err_code": "INEXIXSTENT_MEMORY_INSTANCE"
        }
        return error
    else: 
        general_memory.clear_session()
        return { "message": f"Memory for session '{session_id}' has been cleared successfully." }
"""
