"""Reading replies, RAG and training data. No database needed."""
import json
from pathlib import Path

import pytest
from langchain_core.runnables import RunnableLambda

from app import llm, rag
from app.rules import find_time, parse_reply
from app.schemas import CustomerReply


@pytest.mark.parametrize("text, slot, possible", [
    ("9 to 11", "09-11", []),
    ("11-1", "11-13", []),
    ("2 pm", "14-16", []),
    ("दोपहर 2 से 4", "14-16", []),
    ("kal 4 baje", "16-18", []),
    ("do baje", "14-16", []),
    ("after lunch", None, ["14-16", "16-18"]),
    ("maybe 2 pm", None, ["14-16"]),
    ("8 pm", None, []),
    ("flat 402, 3rd floor", None, []),
])
def test_find_time(text, slot, possible):
    assert find_time(text) == (slot, possible)


@pytest.mark.parametrize("text", ["कूलर से जलने की बदबू आ रही है", "Smoke is coming out", "bijli ka jhatka, current lag raha hai"])
def test_danger_is_found(text):
    assert parse_reply(text).urgent


@pytest.mark.parametrize("text", ["Don’t call me again", "Mujhe call mat karo", "मुझे कॉल मत करना"])
def test_do_not_call_is_found(text):
    assert parse_reply(text).intent == "do_not_call"


def test_danger_is_caught_even_if_the_llm_misses_it(monkeypatch):
    monkeypatch.setattr(llm, "get_model", lambda: StubModel(CustomerReply(urgent=False)))
    reply, parser = llm.read_reply("I see smoke", "What is the problem?")
    assert parser == "llm" and reply.urgent


def test_rules_take_over_when_the_llm_fails(monkeypatch):
    monkeypatch.setattr(llm, "get_model", lambda: StubModel(TimeoutError("model is down")))
    reply, parser = llm.read_reply("Fridge not cooling", "What is the problem?")
    assert parser == "rules" and reply.problem == "not cooling"


class StubModel:
    """Stands in for a chat model: returns a fixed result or raises a fixed error."""

    def __init__(self, result):
        self.result = result

    def with_structured_output(self, _schema):
        def respond(_prompt):
            if isinstance(self.result, Exception):
                raise self.result
            return self.result
        return RunnableLambda(respond)


@pytest.mark.parametrize("question, expected", [
    ("What is the visit charge?", "299"),
    ("विज़िट चार्ज कितना है?", "299"),
    ("Do you give a warranty?", "30"),
    ("How much is AC service?", "599"),
])
def test_rag_answers_what_it_knows(question, expected):
    assert expected in rag.answer(question).answer


@pytest.mark.parametrize("question", ["How much will the repair cost?", "Do you sell new fridges?", "Can I get a discount?"])
def test_rag_refuses_what_it_does_not_know(question):
    assert not rag.answer(question).answerable


def test_training_samples_match_the_schema():
    path = Path(__file__).resolve().parents[1] / "data" / "training_samples.jsonl"
    rows = [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines()]
    assert len(rows) == 10
    for row in rows:
        assert [m["role"] for m in row["messages"]] == ["system", "user", "assistant"]
        CustomerReply.model_validate_json(row["messages"][2]["content"], strict=True)
