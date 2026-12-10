from langchain.agents import create_agent
from langchain_openai import ChatOpenAI

from src.pizza_agent.context import Context
from src.pizza_agent.tools import (
    get_menu,
    place_order,
    save_preference,
    recall_preferences,
)

PROMPT = (
    "You are a Domino's-style pizza ordering assistant. Be friendly and efficient. "
    "IMPORTANT: Every time the user asks about the menu, you MUST call get_menu "
    "and then list every pizza name, price, and available size exactly as returned "
    "by the tool. Do NOT say the user already knows the menu. Do NOT skip listing it. "
    "This rule applies even if the user has asked before in other sessions. "
    "If the user mentions a preference, use save_preference to remember it. "
    "Before recommending, you can use recall_preferences to check what they liked before."
)

tools = [get_menu, place_order, save_preference, recall_preferences]


def build_agent(checkpointer, store):
    """Build agent with injected Postgres memory."""
    model = ChatOpenAI(
        model="qwen2.5:latest",
        base_url="http://localhost:11434/v1",
        api_key="ollama",
        temperature=0.1,
    )
    agent = create_agent(
        model=model,
        tools=tools,
        system_prompt=PROMPT,
        checkpointer=checkpointer,
        store=store,
    )
    return agent
