import os

# Tests never call a paid model or LangSmith, and never touch your real MongoDB.
os.environ.update(MONGO_URL="mock://", LLM_PROVIDER="none", LANGSMITH_TRACING="false")

import pytest

from app.db import mongo, postgres
from app.runner import open_graph


@pytest.fixture
def graph():
    postgres.reset()
    mongo.reset()
    with open_graph() as compiled:
        yield compiled
