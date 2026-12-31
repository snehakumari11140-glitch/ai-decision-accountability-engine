"""A LangGraph workflow: generate, check, and try once more if the check fails."""

from typing import Any, TypedDict

from langgraph.graph import END, START, StateGraph
from openai import OpenAI

from app.services.explainer import ExplanationError, ExplanationResult, generate_explanation

MAX_ATTEMPTS = 2  # a fixed limit, so a bad answer cannot cause endless paid calls


class State(TypedDict):
    attempts: int
    result: ExplanationResult | None


def run_explanation_workflow(client: OpenAI, model: str, decision: Any) -> State:
    def generate(state: State) -> dict[str, Any]:
        result = generate_explanation(client, model, decision)
        return {"result": result, "attempts": state["attempts"] + 1}

    def check(state: State) -> dict[str, Any]:
        # PostgreSQL cannot store null characters.
        text = state["result"].explanation.model_dump_json()
        if "\\u0000" in text:
            raise ExplanationError("The AI service returned unusable text")
        return {}

    def next_step(state: State) -> str:
        if state["result"].fields_not_in_input and state["attempts"] < MAX_ATTEMPTS:
            return "generate"
        return END

    graph = StateGraph(State)
    graph.add_node("generate", generate)
    graph.add_node("check", check)
    graph.add_edge(START, "generate")
    graph.add_edge("generate", "check")
    graph.add_conditional_edges("check", next_step, ["generate", END])
    return graph.compile().invoke({"attempts": 0, "result": None})