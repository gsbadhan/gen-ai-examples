import os
from langsmith import evaluate
from psycopg_pool import ConnectionPool

from tests.agent_evals.golden_dataset import DATASET_NAME
from tests.agent_evals.evaluators_langsmith import contains_evaluator
from src.pizza_agent.agent import build_agent
from src.pizza_agent.memory import create_memory
from src.pizza_agent.context import Context

DATABASE_URL = "postgresql://localhost:5432/pizza_agent"

# --- Setup memory and agent ---
pool = ConnectionPool(
    conninfo=DATABASE_URL,
    max_size=5,
    kwargs={"autocommit": True},
)
checkpointer, store = create_memory(pool)
checkpointer.setup()
store.setup()
agent = build_agent(checkpointer, store)


def target_function(inputs: dict) -> dict:
    """Run the agent for one example."""
    result = agent.invoke(
        {"messages": [{"role": "user", "content": inputs["message"]}]},
        config={"configurable": {"thread_id": inputs["session_id"]}},
        context=Context(user_id=inputs["user_id"]),
    )
    return {"response": result["messages"][-1].content}


if __name__ == "__main__":
    results = evaluate(
        target_function,
        data=DATASET_NAME,
        evaluators=[contains_evaluator],
        experiment_prefix="pizza-golden-v1",
        max_concurrency=1,
        metadata={"version": "0.1.0", "model": "qwen2.5"},
    )
    print("Evaluation complete. Check LangSmith for details.")
