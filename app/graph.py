"""Connects the three agents as one LangGraph graph."""
from langgraph.graph import END, START, StateGraph

from app.agents import calling, decision, detail
from app.state import CallState


def _next_step(state: CallState) -> str:
    return state["next_step"]


def build_graph(checkpointer):
    graph = StateGraph(CallState)
    # Agent 1
    graph.add_node("dial", calling.dial)
    graph.add_node("handle_key", calling.handle_key)
    # Agent 2
    graph.add_node("ask_details", detail.ask_details)
    graph.add_node("read_details", detail.read_details)
    graph.add_node("answer_question", detail.answer_question)
    # Agent 3
    graph.add_node("decide", decision.decide)
    graph.add_node("human_handoff", decision.human_handoff)
    graph.add_node("apply_human_decision", decision.apply_human_decision)

    graph.add_edge(START, "dial")
    graph.add_edge("dial", "handle_key")
    graph.add_conditional_edges("handle_key", _next_step, ["dial", "ask_details", "read_details", "decide"])
    graph.add_edge("ask_details", "read_details")
    graph.add_conditional_edges("read_details", _next_step, ["dial", "ask_details", "answer_question", "decide"])
    graph.add_conditional_edges("answer_question", _next_step, ["dial", "ask_details", "decide"])
    graph.add_conditional_edges("decide", _next_step,
                                {"ask_details": "ask_details", "human_handoff": "human_handoff", "end": END})
    graph.add_edge("human_handoff", "apply_human_decision")
    graph.add_edge("apply_human_decision", END)
    return graph.compile(checkpointer=checkpointer)
