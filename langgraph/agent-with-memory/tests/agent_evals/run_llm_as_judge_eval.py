from langsmith import evaluate
from psycopg_pool import ConnectionPool

from tests.agent_evals.golden_dataset import DATASET_NAME
from src.pizza_agent.agent import build_agent
from src.pizza_agent.memory import create_memory
from src.pizza_agent.context import Context
from tests.agent_evals.evaluators_llm_as_judge import llm_judge_evaluator

DATABASE_URL = "postgresql://localhost:5432/pizza_agent"

# DB pool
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
        evaluators=[llm_judge_evaluator],
        experiment_prefix="pizza-llm-judge-v1",
        max_concurrency=1,
        metadata={"version": "0.1.0", "model": "qwen2.5", "evaluator": "llm_judge"},
    )
    print("LLM-as-Judge evaluation complete. Check LangSmith for details.")
