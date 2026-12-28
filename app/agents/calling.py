"""Agent 1: calls the customer, plays the menu and records every response."""
from langgraph.types import interrupt

from app import config
from app.db import postgres
from app.messages import say
from app.state import CallState

KEYS = {"1": "confirm", "2": "cancel", "3": "reschedule"}


def dial(state: CallState) -> dict:
    """Play the menu and wait. interrupt() pauses the graph until the customer reacts.

    A paused node runs again from its first line, so nothing is saved here.
    """
    text = " ".join(filter(None, [state.get("prefix"), say("menu", state["language"])]))
    reply = interrupt({"type": "customer", "say": text})
    return {"last_input": reply, "prefix": "", "turns": [{"agent": text, "customer": reply}]}


def handle_key(state: CallState) -> dict:
    """Classify the input, save it, and choose the next step."""
    raw = (state["last_input"] or "").strip()
    dials, attempts = state.get("dials", 0), state.get("key_attempts", 0)

    if not raw:
        result, dials = "no_answer", dials + 1
        again = dials < config.MAX_DIALS
    else:
        attempts += 1
        if raw in KEYS:
            result = KEYS[raw]
        elif any(ch.isalpha() for ch in raw):
            result = "spoke"  # talked instead of pressing a key: let the detail agent read it
        else:
            result = "wrong_key"
        again = result == "wrong_key" and attempts < config.MAX_KEY_ATTEMPTS

    postgres.save_response(state["visit_id"], dials + attempts, raw or None, result)

    if again:
        next_step = "dial"
    elif result in ("confirm", "reschedule"):
        next_step = "ask_details"
    elif result == "spoke":
        next_step = "read_details"
    else:
        next_step = "decide"
    prefix = say("wrong_key", state["language"]) if result == "wrong_key" and again else ""
    return {"call_result": result, "dials": dials, "key_attempts": attempts,
            "prefix": prefix, "next_step": next_step}
