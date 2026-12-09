from langsmith.schemas import Run, Example


def contains_evaluator(run: Run, example: Example) -> dict:
    """
    Checks that the agent's final response contains the expected keywords.
    Reads expected keywords from example.outputs["contains"].
    """
    expected = example.outputs.get("contains", [])
    if not expected:
        return {"key": "contains", "score": 1.0, "comment": "No keywords expected."}

    response = (run.outputs or {}).get("response", "")
    hits = [kw for kw in expected if kw.lower() in response.lower()]
    score = len(hits) / len(expected)
    return {
        "key": "contains",
        "score": score,
        "comment": f"Matched {len(hits)}/{len(expected)}: {hits}",
    }
