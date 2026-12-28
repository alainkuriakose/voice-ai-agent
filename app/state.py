"""The state that travels through the graph for one customer call."""
from operator import add
from typing import Annotated, TypedDict


class CallState(TypedDict, total=False):
    # Set once at the start
    thread_id: str
    visit_id: int
    customer_id: int
    customer: str
    language: str
    booked_slot: str
    simulate_failure: bool      # only for the failed LangSmith trace

    # Calling agent
    dials: int
    key_attempts: int
    last_input: str | None
    call_result: str            # confirm, cancel, reschedule, no_answer, wrong_key, spoke

    # Detail agent
    details: dict               # appliance, problem, landmark, preferred_day, preferred_slot, possible_slots
    not_home: bool
    urgent: bool
    do_not_call: bool
    unclear_times: int
    asked_missing: bool
    question: str | None        # waiting for the FAQ node
    unanswered: Annotated[list[str], add]
    offers: list[dict]
    offer_rounds: int
    prefix: str                 # said before the next question, e.g. an FAQ answer

    # Shared
    turns: Annotated[list[dict], add]
    next_step: str
    decision: dict
    human_outcome: dict
