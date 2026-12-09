from fastapi import FastAPI, Request
from contextlib import asynccontextmanager
from psycopg_pool import ConnectionPool
from src.pizza_agent.memory import create_memory
from src.pizza_agent.agent import build_agent
from src.pizza_agent.context import Context
import warnings
from langgraph_ephemeral_checkpointer import TTLPolicy, Sweeper
import asyncio

warnings.filterwarnings(
    "ignore", category=UserWarning, message=".*Pydantic serializer warnings.*"
)


DATABASE_URL = "postgresql://localhost:5432/pizza_agent"


@asynccontextmanager
async def lifespan(app: FastAPI):
    pool = ConnectionPool(
        conninfo=DATABASE_URL, max_size=10, kwargs={"autocommit": True}
    )
    checkpointer, store = create_memory(pool=pool)
    checkpointer.setup()
    # Checkpointer TTL: delete if idle > 1 hour OR older than 1 days
    policy = TTLPolicy(
        idle_ttl_seconds=3600,  # 1 hour of inactivity
        hard_age_ttl_seconds=86400,  # 1-day absolute cap
    )
    sweeper = Sweeper(checkpointer, policy)
    app.state.sweeper = sweeper
    cleanup_task = asyncio.create_task(checkpoint_cleanup_loop(sweeper))

    store.setup()
    store.start_ttl_sweeper()

    app.state.pool = pool
    app.state.agent = build_agent(checkpointer=checkpointer, store=store)

    yield
    pool.close()
    cleanup_task.cancel()


async def checkpoint_cleanup_loop(sweeper, interval_seconds=1800):
    while True:
        await asyncio.sleep(interval_seconds)
        try:
            await sweeper.asweep()
        except Exception:
            pass  # log it


app = FastAPI(lifespan=lifespan)


@app.post("/chat")
async def chat(request: Request):
    body = await request.json()
    print(f"request body={body}")
    agent = request.app.state.agent

    config = {"configurable": {"thread_id": body["session_id"]}}
    context = Context(user_id=body["user_id"])

    result = agent.invoke(
        {"messages": [{"role": "user", "content": body["message"]}]},
        config=config,
        context=context,
    )
    response = result["messages"][-1].content

    print(f"response body={response}")

    return response
