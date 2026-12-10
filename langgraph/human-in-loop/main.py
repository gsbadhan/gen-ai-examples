# main.py
from contextlib import asynccontextmanager
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
from typing import Optional
import uuid

from psycopg_pool import AsyncConnectionPool
from langgraph.checkpoint.postgres.aio import AsyncPostgresSaver
from langgraph.types import Command
from langchain_core.messages import HumanMessage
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
        else:
            if not request.message:
                raise HTTPException(status_code=400, detail="message is required")
            result = await agent.ainvoke(
                {"messages": [HumanMessage(content=request.message)]},
                config=config,
            )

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
            answer=result["messages"][-1].content,
        )

    except HTTPException:
        raise
    except Exception as e:
        import traceback

        traceback.print_exc()
        raise HTTPException(status_code=500, detail=str(e))
