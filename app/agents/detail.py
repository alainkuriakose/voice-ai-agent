"""Agent 2: collects problem, landmark and time, and answers questions from the FAQ."""
from langgraph.types import interrupt

from app import config, llm, rag
from app.db import mongo
from app.messages import SLOT_WORDS, join_options, say, when
from app.schemas import CustomerReply
from app.state import CallState


class SpeechServiceError(RuntimeError):
    """Raised on purpose to show a failed run in LangSmith."""


def needs_new_time(state: CallState) -> bool:
    """True when the booked time cannot be kept as it is."""
    return state["call_result"] == "reschedule" or bool(state.get("not_home") or state.get("offers"))


def _time_is_missing(state: CallState) -> bool:
    details = state.get("details", {})
    if details.get("preferred_slot"):
        return False
    return needs_new_time(state) or bool(
        details.get("possible_slots") or details.get("preferred_day") == "day_after_tomorrow")


def next_question(state: CallState) -> str | None:
    """Pick the one thing to ask next. None means we have enough for a decision."""
    language, details = state["language"], state.get("details", {})
    if not state.get("details"):  # first question
        if state["call_result"] == "reschedule":
            return say("reschedule_details", language)
        if state["call_result"] == "confirm":
            return say("confirm_details", language, slot=SLOT_WORDS[language][state["booked_slot"]])
    if _time_is_missing(state):
        if state.get("unclear_times", 0) >= config.MAX_UNCLEAR_TIMES:
            return None  # asked enough, a human takes over
        if state.get("offers"):
            options = [when(o["day"], o["slot"], language) for o in state["offers"]]
            return say("slot_full", language, options=join_options(options, language))
        if state.get("not_home") and not details.get("possible_slots") and not state.get("unclear_times"):
            return say("ask_new_time", language)
        if details.get("possible_slots"):
            options = [SLOT_WORDS[language][slot] for slot in details["possible_slots"]]
            return say("ask_exact", language, options=join_options(options, language))
        return say("ask_time", language)
    if not state.get("asked_missing"):
        missing = [name for name in ("problem", "landmark") if not details.get(name)]
        if len(missing) == 2:
            return say("ask_both", language)
        if missing:
            return say(f"ask_{missing[0]}", language)
    return None


def ask_details(state: CallState) -> dict:
    """Ask the next question and wait for the reply."""
    text = " ".join(filter(None, [state.get("prefix"), next_question(state)]))
    reply = interrupt({"type": "customer", "say": text})
    asked_missing = state.get("asked_missing", False) or bool(state.get("details")) and not _time_is_missing(state)
    return {"last_input": reply, "prefix": "", "asked_missing": asked_missing,
            "turns": [{"agent": text, "customer": reply}]}


def _merge(state: CallState, reply) -> dict:
    """Add the new facts to the old ones. The latest time always wins."""
    details = dict(state.get("details", {}))
    for name in ("appliance", "problem", "landmark"):
        if getattr(reply, name):
            details[name] = getattr(reply, name)
    if reply.intent == "not_home":
        details.update(preferred_day=None, preferred_slot=None, possible_slots=[])
    if reply.preferred_slot or reply.possible_slots or reply.preferred_day:
        day = reply.preferred_day
        if not day and reply.preferred_slot:  # "2 to 4 is fine" after we offered 2 to 4 on some day
            day = next((o["day"] for o in state.get("offers") or [] if o["slot"] == reply.preferred_slot), None)
        details["preferred_day"] = day or details.get("preferred_day") or "tomorrow"
        details["preferred_slot"] = reply.preferred_slot
        details["possible_slots"] = [] if reply.preferred_slot else list(reply.possible_slots)
    return details


def read_details(state: CallState) -> dict:
    """Turn the reply into JSON, save it, and choose the next step."""
    if state.get("simulate_failure"):
        raise SpeechServiceError("Speech-to-text service timed out (simulated)")

    said = (state["last_input"] or "").strip()
    agent_said = state["turns"][-1]["agent"]
    reply, parser = llm.read_reply(said, agent_said) if said else (CustomerReply(), "silence")
    mongo.save_extraction(state["thread_id"], state["visit_id"], said, reply.model_dump(), parser)

    update = {
        "details": {"heard": True, **_merge(state, reply)},
        "language": reply.language if len(said.split()) > 2 else state["language"],
        "not_home": state.get("not_home", False) or reply.intent == "not_home",
        "urgent": reply.urgent,
        "do_not_call": reply.intent == "do_not_call",
        "question": reply.question,
    }
    if reply.intent == "cancel":
        update["call_result"] = "cancel"
    merged = {**state, **update}
    if _time_is_missing(merged) and reply.intent != "not_home":
        merged["unclear_times"] = update["unclear_times"] = state.get("unclear_times", 0) + 1

    if reply.urgent or reply.intent in ("do_not_call", "cancel"):
        update["next_step"] = "decide"
    elif reply.question:
        update["next_step"] = "answer_question"
    else:
        update["next_step"] = after_reply(merged)
    return update


def after_reply(state: CallState) -> str:
    if state["call_result"] == "spoke" and not needs_new_time(state) and not state["details"].get("preferred_slot"):
        # Spoke at the menu without choosing 1, 2 or 3: play the menu again, a few times at most.
        return "dial" if state["key_attempts"] < config.MAX_KEY_ATTEMPTS else "decide"
    return "ask_details" if next_question(state) else "decide"


def answer_question(state: CallState) -> dict:
    """RAG step. If the FAQ has no answer, say so and note it for a human."""
    result = rag.answer(state["question"], state["language"])
    update = {"question": None, "next_step": after_reply(state)}
    if result.answerable:
        update["prefix"] = result.answer
    else:
        update["prefix"] = say("not_in_faq", state["language"])
        update["unanswered"] = [state["question"]]
    return update
