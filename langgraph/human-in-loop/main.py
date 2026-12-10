from contextlib import asynccontextmanager
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
from typing import Optional
import uuid

from psycopg_pool import AsyncConnectionPool
from langgraph.checkpoint.postgres.aio import AsyncPostgresSaver
from langgraph.types import Command
from langchain_core.messages import HumanMessage, AIMessage, ToolMessage
from src.qa_agent import build_graph

DATABASE_URL = "postgresql://localhost:5432/pizza_agent"


@asynccontextmanager
async def lifespan(app: FastAPI):
    pool = AsyncConnectionPool(
        conninfo=DATABASE_URL,
        max_size=10,
        kwargs={"autocommit": True, "prepare_threshold": 0},
        open=False,
    )
    await pool.open()

    checkpointer = AsyncPostgresSaver(pool)
    await checkpointer.setup()
    app.state.checkpointer = checkpointer

    app.state.agent = build_graph(checkpointer)
    app.state.pool = pool

    yield

    await pool.close()


app = FastAPI(lifespan=lifespan)


class ChatRequest(BaseModel):
    message: Optional[str] = None
    thread_id: Optional[str] = None
    resume: Optional[str] = None


class ChatResponse(BaseModel):
    thread_id: str
    status: str
    answer: Optional[str] = None
    interrupt_data: Optional[dict] = None


@app.post("/chat", response_model=ChatResponse)
async def chat(request: ChatRequest):
    print(f"request {request}")
    agent = app.state.agent
    thread_id = request.thread_id or str(uuid.uuid4())
    config = {"configurable": {"thread_id": thread_id}}

    try:
        if request.resume:
            result = await agent.ainvoke(Command(resume=request.resume), config=config)
            usage(result=result)
        else:
            if not request.message:
                raise HTTPException(status_code=400, detail="message is required")
            result = await agent.ainvoke(
                {"messages": [HumanMessage(content=request.message)]},
                config=config,
            )
            usage(result=result)

        state = await agent.aget_state(config)
        if state.tasks and state.tasks[0].interrupts:
            return ChatResponse(
                thread_id=thread_id,
                status="interrupted",
                interrupt_data=state.tasks[0].interrupts[0].value,
            )

        return ChatResponse(
            thread_id=thread_id,
            status="completed",
            answer=state.values.get("pending_answer", ""),
            # answer=result["messages"][-1].content,
        )

    except HTTPException:
        raise
    except Exception as e:
        import traceback

        traceback.print_exc()
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/history")
async def history(request: ChatRequest):
    thread_id = request.thread_id
    config = {"configurable": {"thread_id": thread_id}}

    state = await app.state.agent.aget_state(config)

    if not state or not state.values.get("messages"):
        return {"thread_id": thread_id, "messages": []}

    # Extract messages and convert to a readable format
    history_messages = []
    for msg in state.values["messages"]:
        if isinstance(msg, HumanMessage):
            role = "user"
        elif isinstance(msg, AIMessage):
            role = "assistant"
        elif isinstance(msg, ToolMessage):
            role = "tool"
        else:
            role = "unknown"

        history_messages.append(
            {
                "role": role,
                "content": msg.content,
                "name": getattr(msg, "name", None),  # tool name (ToolMessage only)
            }
        )

    return {"thread_id": thread_id, "messages": history_messages}


def usage(result):
    total_input = 0
    total_output = 0
    total_tokens = 0
    for message in result["messages"]:
        if hasattr(message, "usage_metadata") and message.usage_metadata:
            total_input += message.usage_metadata.get("input_tokens", 0)
            total_output += message.usage_metadata.get("output_tokens", 0)
            total_tokens += message.usage_metadata.get("total_tokens", 0)
    print(
        f"LLM token usages: Input={total_input}, Output={total_output}, Total={total_tokens}"
    )
