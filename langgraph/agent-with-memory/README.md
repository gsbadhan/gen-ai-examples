
# How to setup
uv venv
source .venv/bin/activate
uv sync

# How to Run
uvicorn main:app --reload --host 0.0.0.0 --port 8001

curl -X POST http://127.0.0.1:8001/chat \
  -H "Content-Type: application/json" \
  -d '{
    "message": "What pizzas do you have?",
    "session_id": "pizza-session-003",
    "user_id": "user_123"
  }'

  curl -X POST http://127.0.0.1:8001/chat \
  -H "Content-Type: application/json" \
  -d '{"message": "I will take a large Pepperoni.", "session_id": "pizza-session-002", "user_id": "user_123"}'


  curl -X POST http://127.0.0.1:8001/chat \
  -H "Content-Type: application/json" \
  -d '{"message": "Yes, save that I love thin crust.", "session_id": "pizza-session-002", "user_id": "user_123"}'

  curl -X POST http://127.0.0.1:8001/chat \
  -H "Content-Type: application/json" \
  -d '{"message": "No", "session_id": "pizza-session-002", "user_id": "user_123"}'