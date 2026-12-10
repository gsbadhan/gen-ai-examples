from typing import Annotated, TypedDict
from langgraph.graph import StateGraph, START, END
from langgraph.graph.message import add_messages
from langgraph.types import interrupt
from langchain_openai import ChatOpenAI
from langchain_core.tools import tool
from langchain_core.messages import HumanMessage
from langgraph.prebuilt import ToolNode, tools_condition
import random


# --- Pizza tools ---
@tool
def get_menu() -> str:
    """Get the pizza menu."""
    pizzas = [
        "Margherita ($10)",
        "Pepperoni ($12)",
        "Veggie Supreme ($14)",
    ]
    print(f"calling get_menu..")
    random.shuffle(pizzas)
    menu = ", ".join(pizzas)
    return f"Menu: {menu}. Sizes: Small, Medium, Large (+$3)."


@tool
def place_order(pizza: str, size: str, toppings: str = "") -> str:
    """Place a pizza order. pizza: name, size: Small/Medium/Large, toppings: optional."""
    return f"Order confirmed: {size} {pizza} with {toppings or 'no extra toppings'}."


tools = [get_menu, place_order]


# --- State ---
class State(TypedDict):
    messages: Annotated[list, add_messages]
    confirmation: str
    pending_answer: str  # Survives resume; read by ask_confirmation


# --- Model ---
model = ChatOpenAI(
    model="qwen2.5:latest",
    base_url="http://localhost:11434/v1",
    api_key="ollama",
    temperature=0.1,
).bind_tools(tools)


# --- Nodes ---
def generate_answer(state: State):
    print(f"calling generate_answer..")
    response = model.invoke(state["messages"])
    updates = {"messages": [response]}
    # Only overwrite pending_answer when the model produced a final text answer
    if response.content and not getattr(response, "tool_calls", None):
        updates["pending_answer"] = response.content
    return updates


def ask_confirmation(state: State):
    print(f"calling ask_confirmation..")
    print("RESUME STATE KEYS:", list(state.keys()))
    print("pending_answer:", repr(state.get("pending_answer", "")))

    answer = state.get("pending_answer", "")
    if not answer:
        # Fallback: find the last message with non-empty text
        for msg in reversed(state["messages"]):
            if getattr(msg, "content", "") and not getattr(msg, "tool_calls", None):
                answer = msg.content
                break
    decision = interrupt({"question": "Is this answer okay?", "answer": answer})
    feedback_msg = (
        "User rejected the previous answer. "
        "You MUST call the `get_menu` tool again and base your answer strictly on its output. "
        "Do NOT invent pizza names or prices. "
        "Do not ask the user for clarification — just produce a revised answer."
    )
    return {
        "confirmation": decision,
        "messages": [HumanMessage(content=feedback_msg)],
    }


def route_after_confirmation(state: State):
    print(f"calling route_after_confirmation..")
    decision = state.get("confirmation", "").lower()
    if decision in ("ok", "yes", "approve"):
        return "end"
    return "regenerate"


# --- Graph builder ---
def build_graph(checkpointer):
    builder = StateGraph(State)

    builder.add_node("generate_answer", generate_answer)
    builder.add_node("tools", ToolNode(tools))
    builder.add_node("ask_confirmation", ask_confirmation)

    builder.add_edge(START, "generate_answer")
    builder.add_conditional_edges(
        "generate_answer",
        tools_condition,
        {"tools": "tools", END: "ask_confirmation"},
    )
    builder.add_edge("tools", "generate_answer")
    builder.add_conditional_edges(
        "ask_confirmation",
        route_after_confirmation,
        {"end": END, "regenerate": "generate_answer"},
    )

    return builder.compile(checkpointer=checkpointer)
