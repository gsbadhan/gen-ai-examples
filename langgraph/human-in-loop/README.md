# Build agent with human-in-loop + short-term using Postgres database.

## How to setup
- uv venv
- source .venv/bin/activate
- uv sync

## How to run/up agent server
uvicorn main:app --reload --host 0.0.0.0 --port 8001

## Conversaion samples in curl format
curl -X POST http://127.0.0.1:8001/chat \
  -H "Content-Type: application/json" \
  -d '{"thread_id": "th1001", "message": "What pizzas do you have?"}'


curl -X POST http://127.0.0.1:8001/chat \
  -H "Content-Type: application/json" \
  -d '{"thread_id": "th1001", "resume": "not ok"}'


curl -X POST http://127.0.0.1:8001/chat \
  -H "Content-Type: application/json" \
  -d '{"thread_id": "th1001", "resume": "ok"}'


curl -X POST http://127.0.0.1:8001/history \
  -H "Content-Type: application/json" \
  -d '{"thread_id": "th1001"}'