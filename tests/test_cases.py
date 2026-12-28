"""The 8 cases from the assignment, plus the promises the README makes. Needs PostgreSQL running."""
from concurrent.futures import ThreadPoolExecutor
from threading import Barrier

import psycopg
import pytest

from app import config
from app.agents.decision import build_schedule
from app.db import mongo, postgres
from app.runner import open_graph, resolve, run_call, scripted
from app.scenarios import ALL, CASES


def run(graph, visit_id):
    result = run_call(graph, visit_id, scripted(ALL[visit_id][1]))
    return result["decision"], postgres.get_visit(visit_id)


@pytest.mark.parametrize("case, action, to_human, status", [
    (1, "confirm", False, "confirmed"),
    (2, "hold", True, "on_hold"),
    (3, "move", False, "confirmed"),
    (4, "hold", True, "on_hold"),
    (5, "move", False, "confirmed"),
    (6, "hold", True, "on_hold"),
    (7, "confirm", True, "confirmed"),
    (8, "hold", True, "on_hold"),
])
def test_assignment_case(graph, case, action, to_human, status):
    assert case in CASES
    decision, visit = run(graph, case)
    assert (decision["action"], decision["send_to_human"], visit["status"]) == (action, to_human, status)
    assert decision["reason"] and "\n" not in decision["reason"]


def test_every_response_is_saved(graph):
    run(graph, 1)
    run(graph, 2)
    rows = postgres.fetch("SELECT visit_id, raw_input, outcome FROM call_responses ORDER BY id")
    assert [(r["visit_id"], r["raw_input"], r["outcome"]) for r in rows] == [
        (1, "7", "wrong_key"), (1, "1", "confirm"), (2, None, "no_answer"), (2, None, "no_answer")]


def test_three_wrong_keys_go_to_human(graph):
    decision = run_call(graph, 1, scripted(["7", "9", "0"]))["decision"]
    assert decision["send_to_human"] and "No valid key" in decision["reason"]


def test_not_home_without_new_time_frees_the_slot(graph):
    decision = run_call(graph, 3, scripted(["1", "I will not be home", "not sure", "not sure"]))["decision"]
    assert decision["action"] == "release" and decision["send_to_human"]


def test_confirm_then_full_slot_never_keeps_old_time_silently(graph):
    script = ["1", "TV has no picture, near Bus Stand, but come 9 to 11", "hmm", "hmm"]
    decision = run_call(graph, 8, scripted(script))["decision"]
    assert decision["action"] == "hold" and decision["send_to_human"]


def test_burning_smell_is_high_priority(graph):
    assert run(graph, 6)[0]["priority"] == "high"


def test_do_not_call_blocks_future_calls(graph):
    run(graph, 8)
    postgres.set_status(8, "booked", "pretend it is open again")
    assert 8 not in postgres.visits_to_call()
    result = run_call(graph, 8, lambda _said: pytest.fail("the customer was called"))
    assert "Call failed" in result["decision"]["reason"]


def test_unique_index_blocks_double_booking(graph):
    with pytest.raises(psycopg.errors.UniqueViolation):
        with postgres.connect() as conn:
            conn.execute("""INSERT INTO visits (customer_id, technician_id, visit_date, slot, appliance)
                            VALUES (11, 1, %s, '09-11', 'geyser')""", (config.tomorrow(),))


def test_race_for_the_last_slot_has_one_winner(graph, monkeypatch):
    """Five calls ask for 14-16 at once, and only one technician is free.

    The barrier makes all five see the technician as free before any of them books,
    so only the unique index can stop a double booking.
    """
    barrier = Barrier(5)
    real_check = postgres.free_technicians

    def check_then_wait(*args):
        free = real_check(*args)
        barrier.wait(timeout=10)
        return free

    monkeypatch.setattr(postgres, "free_technicians", check_then_wait)
    with ThreadPoolExecutor(5) as pool:
        moved = list(pool.map(lambda v: postgres.move_visit(v, config.tomorrow(), "14-16"), [1, 2, 4, 6, 7]))
    assert moved.count(True) == 1


def test_waiting_list_fills_freed_slots(graph):
    before = {r["customer"]: r["visit_id"] for r in _fill_after([])}
    assert before["Lalit Mehta"] is None  # only one 14-16 place, and priority 1 gets it
    after = {r["customer"]: r["visit_id"] for r in _fill_after([9])}
    assert after["Lalit Mehta"]  # visit 9 cancelled, so its place is used


def _fill_after(calls):
    postgres.reset()
    with open_graph() as graph:
        for visit_id in calls:
            run(graph, visit_id)
    return build_schedule()


def test_human_can_resume_after_restart(graph):
    run(graph, 4)
    with open_graph() as new_graph:  # a new graph object, as after a restart
        assert resolve(new_graph, 4, "confirm", "Customer agreed to keep 9 to 11")
    assert postgres.get_visit(4)["status"] == "confirmed"
    assert mongo.human_cases() == []


def test_crash_holds_visit_and_tells_a_human(graph):
    result = run_call(graph, 1, scripted(ALL[1][1]), simulate_failure=True)
    assert postgres.get_visit(1)["status"] == "on_hold"
    assert mongo.human_cases()[0]["thread_id"] == result["thread_id"]
    assert resolve(graph, 1, "confirm", "Called back")
    assert postgres.get_visit(1)["status"] == "confirmed"
