# Build agent with short-term and long-term memory using Postgres database.

## How to setup
- uv venv
- source .venv/bin/activate
- uv sync

## How to run/up agent server
uvicorn main:app --reload --host 0.0.0.0 --port 8001

## Evaluation using Golden dataset + Langsmith
python -m tests.agent_evals.run_golden_eval

## Evaluation using LLM-as-Judge + Golden dataset + Langsmith
python -m tests.agent_evals.run_llm_as_judge_eval

## Conversaion samples in curl format
curl -X POST http://127.0.0.1:8001/chat \
  -H "Content-Type: application/json" \
  -d '{
    "message": "What pizzas do you have?",
    "session_id": "pizza-session-005",
    "user_id": "user_123"
  }'

  curl -X POST http://127.0.0.1:8001/chat \
  -H "Content-Type: application/json" \
  -d '{"message": "I will take a large Veggie Supreme.", "session_id": "pizza-session-005", "user_id": "user_123"}'


  curl -X POST http://127.0.0.1:8001/chat \
  -H "Content-Type: application/json" \
  -d '{"message": "Yes, save that I love thin crust.", "session_id": "pizza-session-005", "user_id": "user_123"}'

  curl -X POST http://127.0.0.1:8001/chat \
  -H "Content-Type: application/json" \
  -d '{"message": "No", "session_id": "pizza-session-005", "user_id": "user_123"}'