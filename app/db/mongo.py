"""MongoDB: call transcripts, extracted JSON and agent decision logs."""
from datetime import datetime, timezone
from functools import lru_cache

from app import config

# The query the assignment asks for: every case sent to a human and still open.
HUMAN_CASES_QUERY = {"sent_to_human": True, "human_status": "open"}


@lru_cache
def db():
    if config.MONGO_URL.startswith("mock"):
        import mongomock

        return mongomock.MongoClient()["repair"]
    from pymongo import MongoClient

    return MongoClient(config.MONGO_URL, serverSelectionTimeoutMS=5000)["repair"]


def reset() -> None:
    for name in ("transcripts", "extractions", "decision_logs"):
        db()[name].drop()
    db()["decision_logs"].create_index([("sent_to_human", 1), ("human_status", 1)])


def _insert(collection: str, document: dict) -> None:
    db()[collection].insert_one({**document, "created_at": datetime.now(timezone.utc)})


def save_transcript(thread_id: str, visit_id: int, turns: list[dict]) -> None:
    _insert("transcripts", {"thread_id": thread_id, "visit_id": visit_id, "turns": turns})


def save_extraction(thread_id: str, visit_id: int, text: str, extracted: dict, parser: str) -> None:
    _insert("extractions", {"thread_id": thread_id, "visit_id": visit_id, "customer_said": text,
                            "extracted": extracted, "parser": parser})


def save_decision(document: dict) -> None:
    status = "open" if document.get("sent_to_human") else None
    _insert("decision_logs", {**document, "human_status": status})


def human_cases() -> list[dict]:
    return list(db()["decision_logs"].find(HUMAN_CASES_QUERY, {"_id": 0}).sort("visit_id", 1))


def close_human_case(thread_id: str, outcome: dict) -> None:
    db()["decision_logs"].update_many(
        {"thread_id": thread_id, "human_status": "open"},
        {"$set": {"human_status": "closed", "human_outcome": outcome}},
    )
