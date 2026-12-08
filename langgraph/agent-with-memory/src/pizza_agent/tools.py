from langchain.tools import tool, ToolRuntime
from langgraph.runtime import Runtime
from src.pizza_agent.context import Context
from pydantic import BaseModel, ConfigDict


@tool
def get_menu(runtime: ToolRuntime[Context]) -> str:
    """Get the pizza menu."""
    print(f"id={runtime.context.user_id}, calling get_menu")
    return (
        "Pizza: Margherita ($10), Pepperoni ($12), Veggie Supreme ($14). "
        "Pizza Sizes: Small, Medium, Large."
        "Toppings: Thin crust ($1), Extra cheese ($1)"
        "Sides: Coca-Cola-50ml ($5), Fanta-50ml ($5), Cheesy-Dip ($1)"
    )


@tool
def place_order(
    runtime: ToolRuntime[Context], pizza: str, size: str, toppings: str = ""
) -> str:
    """Place a pizza order. pizza: name, size: Small/Medium/Large, toppings: optional extra toppings."""
    print(f"id={runtime.context.user_id}, calling place_order")
    return (
        f"Order confirmed: {size} {pizza} with {toppings or 'no extra toppings'}. "
        f"Your total is calculated at checkout."
    )


# Define input schema specifically for tools with runtime
class SavePreferenceInput(BaseModel):
    model_config = ConfigDict(arbitrary_types_allowed=True)  # Allow ToolRuntime
    preference: str
    runtime: ToolRuntime  # Will be injected at call time; hidden from model


@tool(args_schema=SavePreferenceInput)
def save_preference(preference: str, runtime: ToolRuntime[Context]) -> str:
    """Save a user preference to long-term memory."""
    print(f"id={runtime.context.user_id}, calling save_preference")
    user_id = runtime.context.user_id
    namespace = (user_id, "preferences")
    memory_id = preference.lower().replace(" ", "_")[:100]
    runtime.store.put(namespace, memory_id, {"preference": preference})
    return f"Saved preference: {preference}"


class RecallPreferencesInput(BaseModel):
    model_config = ConfigDict(arbitrary_types_allowed=True)
    runtime: ToolRuntime


@tool(args_schema=RecallPreferencesInput)
def recall_preferences(runtime: ToolRuntime[Context]) -> str:
    """Recall all saved preferences for this user."""
    print(f"id={runtime.context.user_id}, calling recall_preferences")
    user_id = runtime.context.user_id
    namespace = (user_id, "preferences")
    memories = runtime.store.search(namespace)
    if not memories:
        return "No saved preferences found."
    return "\n".join([m.value["preference"] for m in memories])
