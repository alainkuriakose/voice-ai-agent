"""Runs calls through the graph. A reply source can be a script, the keyboard, or later a phone webhook."""
import uuid
from contextlib import contextmanager
from typing import Callable

from langgraph.checkpoint.postgres import PostgresSaver
from langgraph.types import Command
from langsmith import traceable

from app import config
from app.db import mongo, postgres
from app.graph import build_graph


@contextmanager
def open_graph():
    """The checkpointer keeps every paused call in PostgreSQL."""
    with PostgresSaver.from_conn_string(config.POSTGRES_URL) as checkpointer:
        checkpointer.setup()
        yield build_graph(checkpointer)


def scripted(replies: list[str]) -> Callable[[str], str]:
    queue = iter(replies)
    return lambda agent_said: next(queue, "")


@traceable(name="customer_call", process_inputs=lambda x: {"visit_id": x["visit_id"], "thread_id": x["thread_id"]})
def _run_call(graph, visit_id: int, thread_id: str, get_reply, simulate_failure: bool) -> dict:
    visit = postgres.get_visit(visit_id)
    if visit["do_not_call"]:
        raise ValueError(f"Visit {visit_id}: customer is on the do-not-call list")
    thread = {"configurable": {"thread_id": thread_id}, "recursion_limit": 60}
    result = graph.invoke({
        "thread_id": thread_id, "visit_id": visit_id, "customer_id": visit["customer_id"],
        "customer": visit["name"], "language": visit["language"], "booked_slot": visit["slot"],
        "details": {}, "turns": [], "unanswered": [], "simulate_failure": simulate_failure,
    }, thread)
    # The graph pauses each time it needs a person. Answer the customer pauses; leave the human ones open.
    while result.get("__interrupt__"):
        request = result["__interrupt__"][0].value
        if request["type"] == "human":
            break
        result = graph.invoke(Command(resume=get_reply(request["say"])), thread)
    return {"thread_id": thread_id, "decision": result["decision"], "turns": result["turns"]}


def run_call(graph, visit_id: int, get_reply, simulate_failure: bool = False) -> dict:
    """Run one call. If anything breaks, the visit is held and a human is told; no call is lost."""
    thread_id = f"visit-{visit_id}-{uuid.uuid4().hex[:8]}"
    try:
        return _run_call(graph, visit_id, thread_id, get_reply, simulate_failure)
    except Exception as error:
        reason = f"Call failed ({type(error).__name__}): human must call back"
        postgres.set_status(visit_id, "on_hold", reason)
        state = graph.get_state({"configurable": {"thread_id": thread_id}}).values
        turns = state.get("turns", [])
        mongo.save_transcript(thread_id, visit_id, turns)
        decision = {"action": "hold", "reason": reason, "send_to_human": True, "priority": "high"}
        mongo.save_decision({"thread_id": thread_id, "visit_id": visit_id, "customer": state.get("customer"),
                             "agent": "runner", "action": "hold", "reason": reason, "sent_to_human": True,
                             "priority": "high", "error": str(error)})
        return {"thread_id": thread_id, "decision": decision, "turns": turns}


def resolve(graph, visit_id: int, action: str, note: str) -> bool:
    """A human closes a case. A paused graph is resumed exactly where it stopped."""
    cases = [case for case in mongo.human_cases() if case["visit_id"] == visit_id]
    if not cases:
        return False
    for case in cases:
        thread = {"configurable": {"thread_id": case["thread_id"]}}
        outcome = {"action": action, "note": note}
        if graph.get_state(thread).next == ("human_handoff",):
            graph.invoke(Command(resume=outcome), thread)
        else:  # the call crashed, so there is no paused graph: apply the choice directly
            if action != "note":
                status = {"confirm": "confirmed", "release": "released"}[action]
                postgres.set_status(visit_id, status, f"Human: {note or action}")
            mongo.close_human_case(case["thread_id"], outcome)
    return True
