from langsmith.schemas import Run, Example
from langchain_openai import ChatOpenAI
from pydantic import BaseModel

# LLM model
judge_model = ChatOpenAI(
    model="qwen2.5:latest",
    base_url="http://localhost:11434/v1",
    api_key="ollama",
    temperature=0,
)


class JudgeScore(BaseModel):
    score: float  # 0.0 to 1.0
    reasoning: str  # brief explanation


def llm_judge_evaluator(run: Run, example: Example) -> dict:
    """
    Uses an LLM to judge whether the agent's response correctly
    addresses the user's request, with context from the trace.
    """
    user_message = example.inputs.get("message", "")
    agent_response = (run.outputs or {}).get("response", "")
    expected_tools = example.outputs.get("expected_tools", [])

    tools_context = (
        f"Expected tools: {expected_tools}"
        if expected_tools
        else "No tool expectation."
    )

    prompt = f"""You are evaluating a pizza ordering agent.

    User message: {user_message}
    Agent response: {agent_response}
    {tools_context}

    Rate the agent's response on a scale from 0.0 to 1.0:
    - 1.0: Fully correct and helpful. Lists the menu if asked, confirms orders, or recalls preferences appropriately.
    - 0.5: Partially correct but missing key details (e.g., omits a pizza, misstates a size).
    - 0.0: Incorrect, hallucinated, or ignores the user's request.

    Return a JSON object with "score" (float) and "reasoning" (string).
    """

    response = judge_model.with_structured_output(JudgeScore).invoke(prompt)
    return {
        "key": "llm_judge",
        "score": response.score,
        "comment": response.reasoning,
    }
