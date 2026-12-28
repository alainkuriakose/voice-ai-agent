"""Agent 3: decides what happens to the visit, books it, and hands hard cases to a human.

The choice is made by plain rules, not by the LLM. Rules are repeatable, testable and
easy to explain, and a wrong guess here would send a technician to the wrong place.
"""
from langgraph.types import interrupt
from langsmith import traceable

from app import config
from app.agents.detail import needs_new_time
from app.db import mongo, postgres
from app.messages import say, when
from app.schemas import Decision
from app.state import CallState


@traceable(name="choose_action")
def choose_action(state: CallState, slot_is_free) -> Decision:
    """Check the rules from most to least serious. The first match wins."""
    details, result = state.get("details", {}), state["call_result"]
    slot, day = details.get("preferred_slot"), details.get("preferred_day") or "tomorrow"

    if state.get("urgent"):
        problem = details.get("problem") or "safety risk"
        return Decision(action="hold", send_to_human=True, priority="high",
                        reason=f"Safety risk reported ({problem}): a human must call before any visit")
    if state.get("do_not_call"):
        return Decision(action="hold", send_to_human=True,
                        reason="Customer asked for no more calls: number blocked, human decides without calling")
    if result == "no_answer":
        return Decision(action="hold", send_to_human=True,
                        reason=f"No answer after {config.MAX_DIALS} calls: visit not confirmed")
    if result == "wrong_key":
        return Decision(action="hold", send_to_human=True,
                        reason=f"No valid key after {config.MAX_KEY_ATTEMPTS} tries: choice is unknown")
    if result == "cancel":
        return Decision(action="release", reason="Customer cancelled: slot is free for the waiting list")

    if slot and (needs_new_time(state) or (day, slot) != ("tomorrow", state["booked_slot"])):
        same_place = (day, slot) == ("tomorrow", state["booked_slot"])
        if same_place or slot_is_free(day, slot):
            why = "will not be home at the old time" if state.get("not_home") else "asked for a new time"
            return Decision(action="move", reason=f"Customer {why}: {day.replace('_', ' ')} {slot} is free")
        if state.get("offer_rounds", 0) < config.MAX_OFFER_ROUNDS:
            return Decision(action="offer_other_slots", reason=f"{day.replace('_', ' ')} {slot} is full")
        return Decision(action="hold", send_to_human=True,
                        reason=f"Still wants a full slot after {config.MAX_OFFER_ROUNDS} offers")
    if state.get("not_home"):
        return Decision(action="release", send_to_human=True,
                        reason="Customer will not be home and gave no new time: slot freed, human to rebook")
    if needs_new_time(state) or details.get("possible_slots") or (
            details.get("preferred_day") == "day_after_tomorrow" and not slot):
        options = " or ".join(details.get("possible_slots") or []) or "no time given"
        return Decision(action="hold", send_to_human=True, reason=f"New time is unclear ({options})")
    if result == "spoke" and not slot:
        return Decision(action="hold", send_to_human=True, reason="Customer spoke but never confirmed the visit")
    return Decision(action="confirm", reason="Customer confirmed the booked time")


def _slot_is_free(day: str, slot: str) -> bool:
    return slot in postgres.free_slots(config.resolve_day(day))


def _other_slots(day: str, slot: str) -> list[dict]:
    """Two free slots tomorrow, plus the wanted time on the next day if it is free."""
    offers = [{"day": "tomorrow", "slot": s} for s in postgres.free_slots(config.tomorrow())][:2]
    if day == "tomorrow" and _slot_is_free("day_after_tomorrow", slot):
        offers.append({"day": "day_after_tomorrow", "slot": slot})
    return offers


def decide(state: CallState) -> dict:
    details = state.get("details", {})
    slot, day = details.get("preferred_slot"), details.get("preferred_day") or "tomorrow"
    decision = choose_action(state, _slot_is_free)

    if decision.action == "move" and (day, slot) != ("tomorrow", state["booked_slot"]):
        if not postgres.move_visit(state["visit_id"], config.resolve_day(day), slot):
            # Someone else took the slot between the check and the booking: choose again.
            decision = choose_action(state, lambda *_: False)

    if decision.action == "offer_other_slots":
        offers = _other_slots(day, slot)
        if offers:
            return {"offers": offers, "offer_rounds": state.get("offer_rounds", 0) + 1,
                    "details": {**details, "preferred_slot": None, "preferred_day": None},
                    "next_step": "ask_details"}
        decision = Decision(action="hold", send_to_human=True, reason="Wanted slot is full and nothing else is free")

    if state.get("do_not_call"):
        postgres.set_do_not_call(state["customer_id"])
    if state.get("unanswered"):
        decision.send_to_human = True
        decision.reason += f"; human to answer: \"{'; '.join(state['unanswered'])}\""

    status = {"confirm": "confirmed", "move": "confirmed", "release": "released", "hold": "on_hold"}[decision.action]
    postgres.set_status(state["visit_id"], status, decision.reason, details)

    goodbye = _goodbye(state, decision, day, slot)
    turns = [{"agent": goodbye, "customer": None}] if goodbye else []
    mongo.save_transcript(state["thread_id"], state["visit_id"], state["turns"] + turns)
    mongo.save_decision({
        "thread_id": state["thread_id"], "visit_id": state["visit_id"], "customer": state["customer"],
        "agent": "decision", "action": decision.action, "reason": decision.reason,
        "sent_to_human": decision.send_to_human, "priority": decision.priority,
        "details": {k: v for k, v in details.items() if k != "heard"},
    })
    return {"decision": decision.model_dump(), "turns": turns, "prefix": "",
            "next_step": "human_handoff" if decision.send_to_human else "end"}


def _goodbye(state: CallState, decision: Decision, day: str, slot: str | None) -> str:
    language, result = state["language"], state["call_result"]
    if state.get("urgent"):
        text = say("bye_urgent", language)
    elif state.get("do_not_call"):
        return say("bye_dnc", language)
    elif result == "no_answer":
        return ""  # nobody is on the line
    elif result == "wrong_key":
        text = say("bye_wrong_key", language)
    elif decision.action == "confirm":
        text = say("bye_confirm", language, when=when("tomorrow", state["booked_slot"], language))
    elif decision.action == "move":
        text = say("bye_move", language, when=when(day, slot, language))
    elif decision.action == "release":
        text = say("bye_release" if decision.send_to_human else "bye_cancel", language)
    else:
        text = say("bye_human", language)
    return " ".join(filter(None, [state.get("prefix"), text]))


def human_handoff(state: CallState) -> dict:
    """Pause until a person decides. The paused state is stored in PostgreSQL, so it survives a restart."""
    outcome = interrupt({"type": "human", "visit_id": state["visit_id"], "reason": state["decision"]["reason"]})
    return {"human_outcome": outcome}


def apply_human_decision(state: CallState) -> dict:
    """outcome = {"action": "confirm" | "release" | "note", "note": "..."}"""
    outcome = state["human_outcome"]
    status = {"confirm": "confirmed", "release": "released"}.get(outcome["action"])
    if status:
        postgres.set_status(state["visit_id"], status, f"Human: {outcome.get('note') or outcome['action']}")
    mongo.close_human_case(state["thread_id"], outcome)
    return {}


@traceable(name="build_schedule")
def build_schedule() -> list[dict]:
    """After all calls: give the free slots to the waiting list and log one reason per customer."""
    results = postgres.fill_from_waiting_list(config.tomorrow())
    for result in results:
        mongo.save_decision({**result, "agent": "decision", "sent_to_human": False,
                             "action": "fill_slot" if result["visit_id"] else "keep_waiting"})
    return results
