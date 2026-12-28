"""Command line entry point. Run: python -m app.main --help"""
import argparse
import json
from pathlib import Path

import psycopg
from langchain_core.tracers.langchain import wait_for_all_tracers
from pymongo.errors import ServerSelectionTimeoutError

from app import config, scenarios
from app.agents.decision import build_schedule
from app.db import mongo, postgres
from app.runner import open_graph, resolve, run_call, scripted

RESULTS = Path(__file__).resolve().parents[1] / "results"


def reset() -> None:
    postgres.reset()
    mongo.reset()


def table(rows: list[dict], columns: list[str]) -> str:
    """A Markdown table, readable in the terminal and in the README."""
    lines = ["| " + " | ".join(columns) + " |", "|" + " --- |" * len(columns)]
    lines += ["| " + " | ".join(str(row.get(c) if row.get(c) is not None else "") for c in columns) + " |" for row in rows]
    return "\n".join(lines)


def schedule_table() -> str:
    return table(postgres.tomorrow_schedule(),
                 ["technician", "slot", "customer", "appliance", "problem", "landmark", "source", "dispatch", "reason"])


def mongo_report() -> str:
    """One saved document, and the query that finds cases sent to a human."""
    document = mongo.db()["decision_logs"].find_one(mongo.HUMAN_CASES_QUERY, {"_id": 0})
    return "\n".join([
        "## Cases sent to a human (MongoDB)", "",
        "One document from `decision_logs`:", "",
        "```json", json.dumps(document, default=str, ensure_ascii=False, indent=2), "```", "",
        f"Query: `db.decision_logs.find({json.dumps(mongo.HUMAN_CASES_QUERY)})`", "",
        table(mongo.human_cases(), ["visit_id", "customer", "priority", "action", "reason"]),
    ])


def save(name: str, text: str) -> None:
    RESULTS.mkdir(exist_ok=True)
    (RESULTS / name).write_text(text + "\n", encoding="utf-8")
    print(text)


def show_call(title: str, result: dict) -> str:
    lines = [f"### {title}", ""]
    for turn in result["turns"]:
        lines.append(f"- **Agent:** {turn['agent']}")
        if turn["customer"] is not None:
            lines.append(f"- **Customer:** {turn['customer'] or '(no answer)'}")
    decision = result["decision"]
    to_human = f" → sent to human ({decision['priority']} priority)" if decision["send_to_human"] else ""
    return "\n".join(lines + ["", f"**Decision:** `{decision['action']}`{to_human}. {decision['reason']}", ""])


def cmd_campaign(_args) -> None:
    """Call every booked customer, build tomorrow's schedule, and save it all."""
    reset()
    parts = ["# Full run: 10 calls, then the schedule", ""]
    with open_graph() as graph:
        for visit_id in postgres.visits_to_call():
            title, replies = scenarios.ALL[visit_id]
            parts.append(show_call(f"Visit {visit_id}: {title}", run_call(graph, visit_id, scripted(replies))))
    parts += ["## Waiting list", ""] + [f"- {row['customer']}: {row['reason']}" for row in build_schedule()]
    parts += ["", "## Tomorrow's schedule by technician (PostgreSQL)", "", schedule_table(), "", mongo_report()]
    save("full_run.md", "\n".join(parts))


def cmd_cases(_args) -> None:
    """Run each of the 8 test cases on fresh data and save the results."""
    parts = ["# Results for the 8 test cases", "",
             f"Made by `python -m app.main cases`. Reply parser: `{config.LLM_PROVIDER}` "
             "(`none` means the built-in rules). Each case starts from fresh mock data.", ""]
    with open_graph() as graph:
        for number, (title, replies) in scenarios.CASES.items():
            reset()
            result = run_call(graph, number, scripted(replies))
            visit = postgres.get_visit(number)
            saved = postgres.fetch("SELECT raw_input, outcome FROM call_responses WHERE visit_id = %s ORDER BY id", (number,))
            responses = ", ".join(f"`{r['raw_input'] or 'null'}` → {r['outcome']}" for r in saved)
            parts += [show_call(f"Case {number}: {title}", result),
                      f"**Saved responses:** {responses}  ",
                      f"**Visit now:** {visit['status']}, {visit['visit_date']} {visit['slot']}", ""]
    save("test_cases.md", "\n".join(parts))


def cmd_call(args) -> None:
    """Play the customer yourself. Press Enter with no text for 'no answer'."""
    with open_graph() as graph:
        def ask(agent_said: str) -> str:
            print(f"\nAgent: {agent_said}")
            return input("You:   ").strip()

        result = run_call(graph, args.visit_id, ask)
    last = result["turns"][-1] if result["turns"] else None
    if last and last["customer"] is None:
        print(f"\nAgent: {last['agent']}")
    print(f"\nDecision: {json.dumps(result['decision'], ensure_ascii=False, indent=2)}")


def cmd_traces(_args) -> None:
    """Make one successful and one failed run for LangSmith."""
    reset()
    with open_graph() as graph:
        good = run_call(graph, 10, scripted(scenarios.ALL[10][1]))
        bad = run_call(graph, 1, scripted(scenarios.ALL[1][1]), simulate_failure=True)
    print(show_call("Successful run", good))
    print(show_call("Failed run (speech service timeout, on purpose)", bad))
    print(f"In LangSmith, search for these thread ids: {good['thread_id']} and {bad['thread_id']}")


def cmd_resolve(args) -> None:
    with open_graph() as graph:
        done = resolve(graph, args.visit_id, args.action, args.note)
    print("Case closed." if done else "No open case for that visit.")


def main() -> None:
    parser = argparse.ArgumentParser(description="Voice AI agent for repair visits")
    commands = parser.add_subparsers(dest="command", required=True)
    for name, function, text in [
        ("reset", lambda _a: reset(), "create the tables and load mock data"),
        ("campaign", cmd_campaign, "call all 10 customers and build the schedule"),
        ("cases", cmd_cases, "run the 8 test cases and save results/test_cases.md"),
        ("traces", cmd_traces, "make one good and one failed run for LangSmith"),
        ("schedule", lambda _a: print(schedule_table()), "show tomorrow's schedule by technician"),
        ("human", lambda _a: print(mongo_report()), "show the MongoDB document and the human cases"),
        ("call", cmd_call, "talk to the agent yourself"),
        ("resolve", cmd_resolve, "close a human case"),
    ]:
        command = commands.add_parser(name, help=text)
        command.set_defaults(function=function)
        if name in ("call", "resolve"):
            command.add_argument("visit_id", type=int)
        if name == "resolve":
            command.add_argument("action", choices=["confirm", "release", "note"])
            command.add_argument("--note", default="")
    args = parser.parse_args()
    try:
        args.function(args)
    except (psycopg.OperationalError, ServerSelectionTimeoutError) as error:
        raise SystemExit(f"Cannot reach a database. Is `docker compose up -d` running?\n{str(error)[:200]}")
    except psycopg.errors.UndefinedTable:
        raise SystemExit("The tables do not exist yet. Run: python -m app.main reset")
    wait_for_all_tracers()  # send the last LangSmith data before exit


if __name__ == "__main__":
    main()
